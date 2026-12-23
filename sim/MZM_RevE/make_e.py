# -*- coding: utf-8 -*-
"""生成 E 版“读码失败自动重读”的图纸，并把整机图的读码模块换成 IcBootE。

  python -X utf8 -B make_e.py           只列出将要写入的文件
  python -X utf8 -B make_e.py --write   写入 workspace\\MZM_ABC_UVLO_D_prj

D 版来源取自 sim\\MZM_UVLO\\CandidateD\\Qucs 快照。保护规则：目标文件已存在、且既不是 D 版原样、也不是本脚本上次写出的内容（generated\\ 下有副本）时，
视为有人手工改过，脚本停止，不覆盖。sim\\MZM_UVLO\\CandidateD\\Qucs 中的 D 版快照不改动。
"""
from pathlib import Path
import sys, re
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from schkit import Sheet, write_crlf, GENERATED, teal, blue, purple, orange, ink

HERE = Path(__file__).resolve().parent
PRJ = HERE.parents[1] / 'workspace' / 'MZM_ABC_UVLO_D_prj'
GEN = HERE / 'generated'
SNAP = HERE.parent / 'MZM_UVLO' / 'CandidateD' / 'Qucs'      # D 版归档快照，E 版图纸由它派生，可重复生成
LIB18 = re.findall(r'"([^"]*/user_lib/TSMC18)"', (PRJ / 'BtInv.sch').read_text(encoding='utf-8'))[0]
TOPS = ['BiasIC_Drive', 'BiasIC_DLow', 'BiasIC_DRamp', 'BiasIC_DSpan', 'BiasIC_DWide', 'BiasIC_WWide', 'BiasIC_EN']

# D 版 BiasIC_Drive（TT、70 ℃）：pgd 99.39 µs 上升，go 与片选 502.55 µs，done 546.00 µs；
# 162 ms 掉电恢复后 pgd 到 go 同为 403.2 µs。重读按“故障后约 403 µs 开始，43.5 µs 读完”布置。
D3 = 'xboot.xstore.xm2.d3'                                 # 高温字节 d3 的存储节点（D 版 upset 用例同一节点）
BENCH_STOP = '3.2m'
BENCH_KILL = 'PWL(0 1 560u 1 560.01u 0 1400u 0 1400.01u 1 2400u 1 2400.01u 0)'
BENCH_FLIP = 'PWL(0 0 1400u 0 1400.002u 1 1400.010u 1 1400.012u 0)'
LOOP_STOP = '220m'
LOOP_KILL = 'PWL(0 1 560u 1 560.01u 0)'
LOOP_FLIP = 'PWL(0 0 100000u 0 100000.002u 1 100000.010u 1 100000.012u 0)'
# (起 µs, 止 µs, 步长 ns)。前两段与 D 版 Drive 相同；重读窗口按上述推算并留余量。
LOOP_MESH = [(480, 502, 100), (502, 547, 5), (925, 935, 100), (935, 1000, 5),
             (99999, 100002, 5), (100380, 100395, 100), (100395, 100455, 5)]
# 核心电源 RC 图（BiasIC_DWideRC）。vsup 为板级 1.8 V，经 Rf 到芯片 vdd；EEPROM 与片选上拉接 vsup。
# 98 ms 升到 1.890 V，110 ms 用 100 ns 回落 108 mV，135 ms 用 100 ns 短路到地。取值依据见 README 8.7。
RC_R, RC_C, RC_STOP = '2.2 Ohm', '10 uF', '136m'
RC_VDD = 'PWL(0 0 100u 1.782 98000u 1.782 98100u 1.89 110000u 1.89 110000.1u 1.782 135000u 1.782 135000.1u 0)'
# (起 ns, 止 ns, 步长 ns)。芯片 VDD 经 RC 变慢，读码在约 567 至 611 µs，比 DWide 晚约 62 µs。
# 第一段不能省：VDD 末段爬升很慢，不加密时求解器一步跨 3 µs，pgd 过阈时刻会差 0.4 至 2.5 µs；80 µs 起用 100 ns 后收敛到 4 ns 以内。
RC_MESH = [(80000, 166000, 100), (545000, 564000, 100), (564000, 624000, 5), (624000, 642000, 100),
           (109999980, 110001180, 1), (110001200, 110100000, 100),
           (134999980, 135000200, 1), (135000205, 135006000, 5)]
EXTRA = f'v(xboot.pgde) v(xboot.rtry) v(xboot.xretry.disc) v(kill) v(flip) v({D3})'


def place(line, x, y):
    """把元件行的坐标换成 (x, y)。"""
    m = re.match(r'(\s*<\S+ \S+ \d )(-?\d+) (-?\d+) (.*)$', line)
    assert m, line
    return f'{m[1]}{x} {y} {m[4]}'.strip()


def retry_cell():
    z = Sheet('IcRetryE', 2560, 1180, 0.45, sub=True, lib18=LIB18)
    z.symbol(['vp', 'pgd', 'fault', 'waitn', 'go'], ['pgde', 'rtry'])
    for i, net in enumerate(['vp', 'pgd', 'fault', 'waitn', 'go', 'pgde', 'rtry'], 1):
        z.port(i, 88 + 210 * (i - 1), 1010, net)
    # 放电检测：PMOS 栅接 go，NMOS 栅接 waitn。go 为低且 waitn 放到约 0.6 V 以下时 disc 才变高。
    # 计时节点只多出一只 0.4/0.36 NMOS 的栅电容，约 1.5 fF。保持态 go 为高，PMOS 截止，无静态电流。
    # 释放延迟：弱 PMOS 给约 0.2 pF 充电约 40 ns，期间 Mdr 继续放电，计时从接近 0 V 重新开始。
    # 延迟电容用 NMOS 栅电容（D/S/B 接地），不用 Cmim：TSMC18 的 Cmim 模型内部有电流测量支路，
    # 第一版用 10 x 10 Cmim 时 BiasIC_Drive 在 320.019 ms 掉电瞬间报步长过小，出错节点正是它。
    # 6 / 6 栅电容在 0 至 0.85 V 间的电荷与 10 x 10 Cmim 相近（通用 BSIM3 估算 182 对 174 fC）。
    z.inverter(250, 280, ('MDp', 'MDn'), 0.4, 4, 0.4, 0.36, ('go', 'waitn'), 'disc')
    z.comps.append(f'<Lib MCdl 1 430 470 -34 82 0 3 "{LIB18}" 0 "NMOS18" 0 "6u" 0 "6u" 0>')
    z.wire(430, 400, 430, 440, 'disc')
    for x1, y1, x2, y2 in [(400, 470, 400, 510), (460, 470, 460, 510), (400, 510, 430, 510),
                           (430, 510, 460, 510), (430, 490, 430, 510), (430, 510, 430, 530)]:
        z.wire(x1, y1, x2, y2)
    z.gnd(430, 530)
    z.text(446, 556, '6 / 6', 10, blue)
    cells = [('Xchg', 'BtInv', 720, 300, ['vp', 'disc', 'chg']),
             ('Xfb', 'BtInv', 720, 560, ['vp', 'fault', 'fb']),
             ('Xn1', 'BtNd2', 1220, 300, ['vp', 'chg', 'rtry', 'n1']),
             ('Xq', 'BtNd2', 1220, 560, ['vp', 'fb', 'n1', 'rtry']),
             ('Xrb', 'BtInv', 1720, 300, ['vp', 'rtry', 'rb']),
             ('Xpa', 'BtNd2', 1720, 560, ['vp', 'pgd', 'rb', 'pgn']),
             ('Xpe', 'BtInv4', 2220, 560, ['vp', 'pgn', 'pgde'])]
    for name, cell, x, y, nets in cells:
        z.sub(name, cell, x, y, nets, PRJ, (-90, 96 if cell == 'BtNd2' else 76))
    z.text(24, 9, 'MZM    /    读码失败自动重读     ·     IcRetryE', 20)
    z.text(2180, 17, 'TSMC18    /    1.8 V', 13, teal)
    z.rule(20, 55, 2520)
    z.text(25, 74, 'fault 为高时拉低 pgde，IcWaitD 随即撤销 go 并给计时电容放电。放完电后释放，重新计时约 400 µs 后再读一帧。', 13, blue)
    z.box(20, 131, 470, 760, '01    放电检测', teal)
    z.text(40, 640, 'go 为低且 waitn 低于约 0.6 V 时 disc 变高。', 12)
    z.text(40, 690, '计时节点只多一只小 NMOS 的栅电容。', 12)
    z.text(40, 740, 'MCdl 为 NMOS 栅电容，disc 上升约 40 ns，释放时 waitn 约 1 mV。', 12)
    z.text(40, 790, '保持态 go 为高，PMOS 截止，无静态电流。', 12)
    z.text(40, 840, '不用 MIM：Cmim 内部支路在掉电瞬间易使步长过小。', 12)
    z.box(510, 131, 1530, 760, '02    置位优先的锁存与供电许可门控', blue)
    z.text(540, 700, 'rtry = fault 或 ( rtry 且未放完电 )。fault 有效时始终保持置位。', 12)
    z.text(540, 750, 'pgde = pgd 且非 rtry。上电时 go 和 waitn 都为 0，锁存器确定复位。', 12)
    z.text(540, 800, 'fault 只在 go、done 同时为高且任一温区未通过时出现，读码过程中不会触发。', 12)
    z.box(2060, 131, 480, 760, '03    输出', purple)
    z.text(2080, 700, 'pgde 接 IcMasterD 的 pgd。', 12)
    z.text(2080, 750, 'rtry 仅供观察。', 12)
    z.rule(20, 930, 2520)
    z.text(22, 940, '端口    /    标号与上层符号一致，vp 为数字电源，衬底接相应电源轨', 12, blue)
    return z.dump()


def boot_cell():
    s = (SNAP / 'IcBootD.sch').read_text(encoding='utf-8').replace('\r', '')
    old_text = '从 SPI 读出三组带校验的修调码。valid 表示数据有效，safe 为高时禁止加热。"'
    for a, b in [('<View=0,0,1924,1380,0.496,0,0>', '<View=0,0,1924,1900,0.45,0,0>'),
                 ('IcBootD.dat', 'IcBootE.dat'), ('IcBootD.dpl', 'IcBootE.dpl'), ('IcBootD.m', 'IcBootE.m'),
                 ('0 "IcBootD">', '0 "IcBootE">'), ('静态修调码     ·     IcBootD">', '静态修调码     ·     IcBootE">'),
                 (old_text, old_text[:-1] + 'E 版：校验失败后自动重读。"'),
                 # 主控的 pgd 引脚改接 pgde；端口 P2 的 pgd 标号不变，改由 Xretry 使用
                 ('  <85 480 191 480 "pgd" 89 451 53 "">\n', '  <85 480 191 480 "pgde" 89 451 53 "">\n')]:
        assert s.count(a) == 1, a
        s = s.replace(a, b)
    z = Sheet('IcBootE', 1, 1, lib18=LIB18)
    z.sub('Xretry', 'IcRetryE', 420, 1660, ['vp', 'pgd', 'fault', 'waitn', 'go', 'pgde', 'rtry'], PRJ, (-110, 136))
    z.box(20, 1420, 1883, 440, '03    读码失败自动重读    /    E 版新增', orange)
    z.text(780, 1500, 'fault 为高时，IcRetryE 拉低送往主控的 pgde。', 14, ink)
    z.text(780, 1560, 'go 撤销后计数器、寄存器与 load 全部复位，加热保持钳位。', 14, ink)
    z.text(780, 1620, '计时电容放完电即释放，重新计时约 400 µs 后再读一帧。', 14, ink)
    z.text(780, 1680, '数据始终错误时按此间隔反复重读，加热始终保持关断。', 14, ink)
    z.text(780, 1740, '供电欠压仍由 pgd 直接控制，与 D 版相同。', 14, ink)
    for tag, items in (('Components', z.comps), ('Wires', z.wires), ('Paintings', z.paint)):
        s = s.replace(f'</{tag}>', ''.join('  ' + c + '\n' for c in items) + f'</{tag}>', 1)
    return s


def mesh_line(segments, unit=1000):
    """segments: [(起, 止, 步长 ns)]，起止以 unit ns 为单位，默认 µs。"""
    pts = set()
    for a, b, step in segments:
        pts.update(range(a * unit, b * unit + 1, step))       # 单位 ns
    terms = []
    for j, t in enumerate(sorted(pts)):
        us = f'{t // 1000}.{t % 1000:03d}'.rstrip('0').rstrip('.')
        terms.append(f'{us}u {1 - j % 2}')
    return 'Vlocalmesh isolated_grid 0 PWL(0 0 ' + ' '.join(terms) + ')'


def two_pin(z, line, x, y, top, bottom):
    z.comps.append(place(line, x, y))
    z.wire(x, y - 90, x, y - 30, top)
    if bottom == '0':
        z.wire(x, y + 30, x, y + 50); z.gnd(x, y + 50)
    else:
        z.wire(x, y + 30, x, y + 90, bottom)


def dpl(name, title, note, panels):
    """panels: [(标题, (x 起, 步, 止), (y 起, 步, 止), y 标签, [向量])]，2 行 3 列。"""
    rects = []; texts = []
    for i, (cap, xr, yr, ylab, vecs) in enumerate(panels):
        col, row = i % 3, i // 3
        x = 113 + 566 * col; y = 342 + 362 * row
        rects.append(f'  <Rect {x} {y} 412 204 3 #d6e1e8 1 00 0 {xr[0]} {xr[1]} {xr[2]} 0 {yr[0]} {yr[1]} {yr[2]} 1 -1 1 1 315 0 225 1 0 0 "Time (s)" "{ylab}" "">\n')
        for k, v in enumerate(vecs):
            colr, thick, style = [('#00776d', 3, 0), ('#ae4916', 2, 1), ('#275790', 2, 0)][k]
            rects.append(f'    <"ngspice/run.tran.{v}" {colr} {thick} 3 0 {style} 0>\n')
        rects.append('  </Rect>\n')
        texts.append(f'  <Text {28 + 566 * col} {80 + 362 * row} 14 {"#00776d" if col == 0 else "#275790"} 0 "{cap}">\n')
    return f'''<Qucs Schematic 26.2.0>
<Properties>
  <View=0,0,1730,852,0.61,0,0>
  <Grid=10,10,0>
  <DataSet={name}.dat>
  <DataDisplay={name}.sch>
  <OpenDisplay=0>
  <Script={name}.m>
  <RunScript=0>
  <showFrame=0>
  <FrameText0=RoF>
  <FrameText1=MZM>
  <FrameText2=TSMC 180 nm>
  <FrameText3=Thermal>
</Properties>
<Symbol>
</Symbol>
<Components>
</Components>
<Wires>
</Wires>
<Diagrams>
{''.join(rects)}</Diagrams>
<Paintings>
  <Text 24 6 19 #15354c 0 "{title}">
  <Line 18 53 1680 0 #b2c8d3 2 1>
{''.join(texts)}  <Text 26 796 12 #15354c 0 "{note}">
</Paintings>
'''


def drive():
    s = (SNAP / 'BiasIC_Drive.sch').read_text(encoding='utf-8').replace('\r', '')
    get = lambda pre: next(l.strip() for l in s.splitlines() if l.strip().startswith(pre))
    return s, get


def inject(x, y, kill, flip):
    return (f'<SpiceModel INJECT 1 {x} {y} -34 21 0 0 "Vkill kill 0 {kill}" 0 "Bkill so 0 I=v(kill)*v(so)/20" 0 '
            f'"Vflip flip 0 {flip}" 0 "Bflip {D3} 0 I=v(flip)*(v({D3})-v(vdd))/200" 0 "" 0>')


def bench():
    _, get = drive()
    z = Sheet('BootRetryE', 2600, 1900, 0.4, lib18=LIB18)
    two_pin(z, '<S4Q_V VDD 1 0 0 19 -15 0 1 "PWL(0u 0 100u 1.8)" 0 "" 0 "" 0 "" 0 "" 0>', 160, 400, 'vdd', '0')
    two_pin(z, '<S4Q_V VHH 1 0 0 19 -15 0 1 "PWL(0u 0 100u 3.3)" 0 "" 0 "" 0 "" 0 "" 0>', 360, 400, 'vh', '0')
    z.sub('XGuard', 'UvGuardD', 850, 400, ['vdd', 'vh', 'oc', 'oh', 'pgd'], PRJ, (-110, 94))
    boot = ['vdd', 'pgd', 'waitn', 'so', 'csb', 'sck', 'si', 'go', 'rc', 'word', 'done', 'load', 'valid', 'safe', 'fault',
            'goodc', 'goodm', 'goodh', 'cold0', 'cold1', 'cold2', 'cold3', 'norm0', 'norm1', 'norm2', 'norm3',
            'high0', 'high1', 'high2', 'high3']
    z.sub('Xboot', 'IcBootE', 1600, 620, boot, PRJ, (-110, 334))
    for k, (n, net) in enumerate([('Ccs', 'csb'), ('Csi', 'si'), ('Csk', 'sck'), ('Cso', 'so')]):
        two_pin(z, get(f'<C {n} '), 200 + 170 * k, 1250, net, '0')
    two_pin(z, get('<R Rup '), 900, 1250, 'vdd', 'csb')
    two_pin(z, get('<R Rdn '), 1070, 1250, 'so', '0')
    z.comps.append(place(get('<SPICEINIT '), 100, 1600))
    z.comps.append(place(re.sub(r'"Vlocalmesh[^"]*"', '""', get('<SpiceModel MODEL ')), 560, 1600))
    z.comps.append(place(get('<SpiceModel EEPROM '), 1100, 1600))
    z.comps.append(place(get('<SpiceModel IMAGE '), 1100, 1720))
    z.comps.append(inject(1700, 1600, BENCH_KILL, BENCH_FLIP))
    vec = ('v(vdd) v(vh) v(pgd) v(waitn) v(go) v(csb) v(sck) v(si) v(so) v(word) v(done) v(load) v(valid) v(safe) v(fault) '
           'v(goodc) v(goodm) v(goodh) v(cold0) v(cold1) v(cold2) v(cold3) v(norm0) v(norm1) v(norm2) v(norm3) '
           'v(high0) v(high1) v(high2) v(high3) ' + EXTRA)
    cmd = f'save {vec}\\ntran 10n {BENCH_STOP} 0 50n uic\\nwrite custom#run#.plot {vec}\\ndestroy all'
    z.comps.append(f'<.CUSTOMSIM RUN 1 2200 1560 0 46 0 0 "{cmd}" 0 "" 0 "custom#run#.plot" 0>')
    z.text(24, 9, 'E 版读码重读    /    总线瞬断、保持中翻位与连续失败', 20)
    z.text(2180, 17, 'TSMC18    /    TT    /    70 ℃', 13, teal)
    z.rule(20, 55, 2560)
    z.text(25, 74, '0 至 560 µs 把 so 拉到地，首帧读到 00 00 00。1.4 ms 翻转高温字节 d3，同时再拉低 so 到 2.4 ms，期间的重读全部失败。之后应自动读对并恢复 valid。', 13, blue)
    z.box(20, 131, 1180, 960, '01    电源与片上监测', teal)
    z.box(1220, 131, 1360, 960, '02    E 版读码模块', blue)
    z.box(20, 1110, 1180, 380, '03    总线负载    /    与整机相同', purple)
    z.box(20, 1510, 2560, 360, '04    仿真设置、外部存储器模型与故障注入', orange)
    z.text(1500, 1770, 'INJECT    kill = 1 时 so 经 20 Ω 接地。flip 经 200 Ω 把 d3 拉向 vdd 约 10 ns。', 12)
    z.text(1500, 1810, '两者都是确定性的测试激励，不代表辐射环境下的翻转概率。', 12)
    return z.dump()


def loop():
    out, _ = drive()
    rep = [('<DataSet=BiasIC_Drive.dat>', '<DataSet=BiasIC_RetryE.dat>'),
           ('<DataDisplay=BiasIC_Drive.dpl>', '<DataDisplay=BiasIC_RetryE.dpl>'),
           ('<Script=BiasIC_Drive.m>', '<Script=BiasIC_RetryE.m>'),
           ('"PWL(0u 0 100u 1.8 160000u 1.8 160020u 1.71 162000u 1.71 162020u 1.8)"', '"PWL(0u 0 100u 1.8)"'),
           ('"PWL(0u 0 100u 3.3 320000u 3.3 320025u 2.8 322000u 2.8 322025u 3.3)"', '"PWL(0u 0 100u 3.3)"'),
           ('"IcBootD.sch"', '"IcBootE.sch"'),
           ('tran 12u 480m 0 12u uic', f'tran 12u {LOOP_STOP} 0 12u uic'),
           ('save v(vdd) ', f'save {EXTRA} v(vdd) '),
           ('write custom#run#.plot v(vdd) ', f'write custom#run#.plot {EXTRA} v(vdd) ')]
    for a, b in rep:
        assert out.count(a) == 1, a
        out = out.replace(a, b)
    old_mesh = re.findall(r'"Vlocalmesh[^"]*"', out)
    assert len(old_mesh) == 1
    out = out.replace(old_mesh[0], '"' + mesh_line(LOOP_MESH) + '"')
    note = '  <Text 2300 1990 13 #ae4916 0 "E 版重读测试：0 至 560 µs 把 so 拉到地，首帧读错；100 ms 翻转高温字节 d3。电源不跌落，仿真到 220 ms。">\n'
    out = out.replace('</Components>', '  ' + inject(2300, 1840, LOOP_KILL, LOOP_FLIP) + '\n</Components>', 1)
    out = out.replace('</Paintings>', note + '</Paintings>', 1)
    return out


def rc_top():
    """D 版 DWide 换成 IcBootE，再在芯片 VDD 前加 RC。"""
    out = (SNAP / 'BiasIC_DWide.sch').read_text(encoding='utf-8').replace('\r', '')
    note = ('vsup 先升至 1.782 V，98 ms 升到 1.890 V。', '110 ms 用 100 ns 回落到 1.782 V，135 ms 用 100 ns 短路到地。')
    rep = [('<View=0,0,4460,2520,0.23,0,0>', '<View=0,0,4460,2900,0.23,0,0>'),
           ('<DataSet=BiasIC_DWide.dat>', '<DataSet=BiasIC_DWideRC.dat>'),
           ('<DataDisplay=BiasIC_DWide.dpl>', '<DataDisplay=BiasIC_DWideRC.dpl>'),
           ('<Script=BiasIC_DWide.m>', '<Script=BiasIC_DWideRC.m>'),
           ('"IcBootD.sch"', '"IcBootE.sch"'),
           ('"PWL(0 0 100u 1.782 98000u 1.782 98100u 1.89 110000u 1.89 110000.1u 1.782)"', f'"{RC_VDD}"'),
           ('<80 1100 80 1150 "vdd" ', '<80 1100 80 1150 "vsup" '),
           ('<4132 1348 4132 1416 "vdd" ', '<4132 1348 4132 1416 "vsup" '),
           ('"Xext vdd csb sck si so ack ', '"Xext vsup csb sck si so ack '),
           ('<Text 58 1272 12 #00776d 0 "VDD">', '<Text 58 1272 12 #00776d 0 "vsup">'),
           ('·    D 版核心电源回落  108 mV">', '·    E 版核心电源 RC 滤波">'),
           ('<Text 4034 17 14 #275790 0 "D 版核心电源回落  108 mV">', '<Text 4034 17 14 #275790 0 "E 版核心电源 RC">'),
           ('tran 12u 225m 0 12u uic', f'tran 12u {RC_STOP} 0 12u uic'),
           ('let coreuw=-1e6*i(vdd)*v(vdd)', 'let coreuw=-1e6*i(vdd)*v(vsup)'),
           ('let totalmw=-1e3*(v(vdd)*i(vdd)+', 'let totalmw=-1e3*(v(vsup)*i(vdd)+'),
           ('save v(vdd) ', 'save v(vsup) v(xboot.pgde) v(xboot.rtry) v(vdd) '),
           ('write custom#run#.plot v(vdd) ', 'write custom#run#.plot v(vsup) v(xboot.pgde) v(xboot.rtry) v(vdd) ')]
    for y, size, col, a, b in ((718, 12, '#15354c', 'VDD 先升至 1.782 V。98 ms 升到 1.890 V。', note[0]),
                               (770, 12, '#15354c', '110 ms 开始，100 ns 降回 1.782 V。', note[1])):
        rep.append((f'<Text 3965 {y} {size} {col} 0 "{a}">', f'<Text 3965 {y} {size} {col} 0 "{b}">'))
    for y, a, b in ((2306, 'VDD 先升至 1.782 V。98 ms 升到 1.890 V。', note[0]),
                    (2382, '110 ms 开始，100 ns 降回 1.782 V。', note[1])):
        rep.append((f'<Text 3607 {y} 14 #ae4916 0 "{a}">', f'<Text 3607 {y} 14 #ae4916 0 "{b}">'))
    for a, b in rep:
        assert out.count(a) == 1, (out.count(a), a)
        out = out.replace(a, b)
    old_mesh = re.findall(r'"Vlocalmesh[^"]*"', out)
    assert len(old_mesh) == 1
    out = out.replace(old_mesh[0], '"' + mesh_line(RC_MESH, 1) + '"')
    z = Sheet('BiasIC_DWideRC', 1, 1, lib18=LIB18)
    z.comps.append(f'<R Rfilt 1 300 2700 -26 14 0 0 "{RC_R}" 1 "26.85" 0 "0.0" 0 "0.0" 0 "26.85" 0 "european" 0>')
    z.comps.append(f'<C Cfilt 1 480 2770 18 -18 0 1 "{RC_C}" 1 "" 0 "neutral" 0>')
    z.wire(150, 2700, 270, 2700, 'vsup')
    z.wire(330, 2700, 480, 2700); z.wire(480, 2700, 600, 2700, 'vdd')
    z.wire(480, 2700, 480, 2740); z.wire(480, 2800, 480, 2840); z.gnd(480, 2840)
    z.box(20, 2546, 1210, 340, '20    芯片电源 RC 滤波    /    片外元件，E 版新增', orange)
    z.text(690, 2620, '标称 τ = 22 µs，计入容差后不低于 10 µs。', 13, ink)
    z.text(690, 2670, 'vsup 为板级 1.8 V，vdd 只供芯片。', 13, ink)
    z.text(690, 2720, 'EEPROM 与片选上拉接 vsup。', 13, ink)
    z.text(690, 2770, '回落时 GO 不应中断，全程只读一次码。', 13, ink)
    z.text(690, 2820, '短路后，GO 应在 vdd 降到 1.70 V 前撤销。', 13, ink)
    for tag, items in (('Components', z.comps), ('Wires', z.wires), ('Paintings', z.paint)):
        out = out.replace(f'</{tag}>', ''.join('  ' + c + '\n' for c in items) + f'</{tag}>', 1)
    return out


BENCH_PANELS = [('01    电源与供电有效', (0, 0.0005, 0.0032), (-0.4, 0.8, 3.6), 'VDD, VH, PGD (V)', ['v(vdd)', 'v(vh)', 'v(pgd)']),
                ('02    故障注入', (0, 0.0005, 0.0032), (-0.2, 0.4, 1.2), 'kill, flip', ['v(kill)', 'v(flip)']),
                ('03    片选与计时节点', (0, 0.0005, 0.0032), (-0.2, 0.4, 2.2), 'csb, waitn (V)', ['v(csb)', 'v(waitn)']),
                ('04    重读请求与读码许可', (0, 0.0005, 0.0032), (-0.2, 0.4, 2.2), 'rtry, go (V)', ['v(xboot.rtry)', 'v(go)']),
                ('05    校验结果', (0, 0.0005, 0.0032), (-0.2, 0.4, 2.2), 'valid, fault (V)', ['v(valid)', 'v(fault)']),
                ('06    翻位后约 60 ns', (0.0013999, 0.00000001, 0.00140006), (-0.2, 0.4, 2.2), 'fault, rtry, waitn (V)', ['v(fault)', 'v(xboot.rtry)', 'v(waitn)'])]
LOOP_PANELS = [('01    片选与读码许可', (0, 0.04, 0.22), (-0.2, 0.4, 2.2), 'csb, go (V)', ['v(csb)', 'v(go)']),
               ('02    校验结果', (0, 0.04, 0.22), (-0.2, 0.4, 2.2), 'valid, fault (V)', ['v(valid)', 'v(fault)']),
               ('03    加热功率', (0, 0.04, 0.22), (-5, 5, 45), 'Heater (mW)', ['heatmw']),
               ('04    相位误差', (0, 0.04, 0.22), (-100, 20, 20), 'Error (deg)', ['errdeg']),
               ('05    首帧读错后的重读', (0.0004, 0.0001, 0.0011), (-0.2, 0.4, 2.2), 'csb, rtry (V)', ['v(csb)', 'v(xboot.rtry)']),
               ('06    翻位后关断与重读', (0.0999, 0.0001, 0.1005), (-0.2, 0.4, 2.2), 'valid, rtry, csb (V)', ['v(valid)', 'v(xboot.rtry)', 'v(csb)'])]


RC_PANELS = [('01    上电：板级与芯片电源', (0, 0.0001, 0.0007), (-0.2, 0.4, 2.2), 'vsup, VDD, go (V)', ['v(vsup)', 'v(vdd)', 'v(go)']),
             ('02    首次读码与校验', (0.00055, 0.00002, 0.00063), (-0.2, 0.4, 2.2), 'csb, valid (V)', ['v(csb)', 'v(valid)']),
             ('03    110 ms 回落 108 mV', (0.10998, 0.00002, 0.1101), (1.76, 0.03, 1.91), 'vsup, VDD (V)', ['v(vsup)', 'v(vdd)']),
             ('04    读码许可与片选，全程', (0, 0.02, 0.14), (-0.2, 0.4, 2.2), 'go, csb (V)', ['v(go)', 'v(csb)']),
             ('05    相位误差，全程', (0, 0.02, 0.14), (-100, 20, 20), 'Error (deg)', ['errdeg']),
             ('06    135 ms 上游短路', (0.1349995, 0.0000005, 0.135002), (-0.2, 0.4, 2.2), 'vsup, VDD, go (V)', ['v(vsup)', 'v(vdd)', 'v(go)'])]


def plan():
    files = {}
    for name, make in (('IcRetryE', retry_cell), ('IcBootE', boot_cell)):
        files[name + '.sch'] = GENERATED[name] = make()
    files.update({
        'BootRetryE.sch': bench(),
        'BootRetryE.dpl': dpl('BootRetryE', 'E 版读码重读    /    总线瞬断、保持中翻位与连续失败',
                              '时间单位为秒。kill 为 1 时 so 被拉到地。每次 fault 之后 rtry 出现一个短脉冲，约 400 µs 后片选再次拉低。', BENCH_PANELS),
        'BiasIC_RetryE.sch': loop(),
        'BiasIC_RetryE.dpl': dpl('BiasIC_RetryE', 'E 版整机重读    /    首帧读错与 100 ms 翻位',
                                 '时间单位为秒。翻位后加热应很快关断，重读通过后从零开始重新锁定。', LOOP_PANELS),
    })
    files['BiasIC_DWideRC.sch'] = rc_top()
    files['BiasIC_DWideRC.dpl'] = dpl('BiasIC_DWideRC', 'E 版核心电源 RC    /    回落 108 mV 与上游短路',
                                      '时间单位为秒。回落时 go 保持为高，片选全程只拉低一次。短路后 go 应在 VDD 降到 1.70 V 之前撤销。', RC_PANELS)
    for n in TOPS:
        s = (PRJ / (n + '.sch')).read_text(encoding='utf-8').replace('\r', '')
        if '"IcBootE.sch"' in s:
            files[n + '.sch'] = s
            continue
        assert s.count('"IcBootD.sch"') == 1, n
        files[n + '.sch'] = s.replace('"IcBootD.sch"', '"IcBootE.sch"')
    return files


def main(write):
    files = plan()
    blocked = []; todo = []
    for name, body in files.items():
        live = PRJ / name; gen = GEN / name
        if live.is_file():
            cur = live.read_text(encoding='utf-8').replace('\r', '')
            if cur == body:
                continue
            original_top = name[:-4] in TOPS and cur.count('"IcBootD.sch"') == 1
            ours = gen.is_file() and gen.read_text(encoding='utf-8').replace('\r', '') == cur
            if not (original_top or ours):
                blocked.append(name); continue
        todo.append((name, body))
    if blocked:
        print('以下文件与 D 版和上次生成的内容都不同，可能有手工改动，未写入任何文件：', blocked)
        raise SystemExit(2)
    for name, body in todo:
        print('写入' if write else '待写入', name)
        if write:
            GEN.mkdir(exist_ok=True)
            write_crlf(PRJ / name, body); write_crlf(GEN / name, body)
    if not todo:
        print('工作区已是最新生成的 E 版图纸。')


if __name__ == '__main__':
    main('--write' in sys.argv)
