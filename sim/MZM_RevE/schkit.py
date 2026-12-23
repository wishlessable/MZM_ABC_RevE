# -*- coding: utf-8 -*-
"""E 版原理图的生成与离线连线核对。

只用 Python 标准库。生成格式沿用 D 版图纸：每个引脚一段带标号的短线，标号相同即同一网络。
netlist() 按 Qucs-S 的坐标规则从 .sch 提取连接关系，用于在没有 Qucs-S 的环境里检查图纸，
结果不替代 Qucs-S 导出的网表。
"""
from pathlib import Path
import re

ink = '#15354c'; teal = '#00776d'; blue = '#275790'; purple = '#674394'; orange = '#ae4916'; pale = '#b2c8d3'

# 库元件引脚，顺序与 user_lib 中 .SUBCKT 的端口一致（ref 除外）
LIBPINS = {
    'NMOS18': [(0, -30), (-30, 0), (0, 30), (20, 0)],
    'PMOS18': [(0, -30), (-30, 0), (0, 30), (20, 0)],
    'NMOS33': [(0, -30), (-30, 0), (0, 30), (20, 0)],
    'PMOS33': [(0, -30), (-30, 0), (0, 30), (20, 0)],
    'Rpoly': [(-30, 0), (30, 0)],
    'Cmim': [(-30, 0), (30, 0)],
    'MimArray': [(-30, 0), (30, 0)],
    'PNP5': [(0, -30), (-30, 0), (0, 30)],
}
# Qucs-S 内置两端元件的引脚（未旋转时）
TWOPIN = {'R': [(-30, 0), (30, 0)], 'C': [(-30, 0), (30, 0)],
          'S4Q_V': [(30, 0), (-30, 0)], 'S4Q_Ieqndef': [(30, 0), (-30, 0)],
          'src_eqndef': [(30, 0), (-30, 0)]}
NOPIN = {'SpiceModel', 'SPICEINIT', '.CUSTOMSIM'}
GENERATED = {}          # 尚未写盘的新子图：名称 -> 图纸文本，供上层取符号引脚


def symbol_pins(path):
    """读子图 <Symbol> 中的 .PortSym，按端口号排序，返回 [(x, y)] 与端口名。"""
    path = Path(path)
    s = GENERATED[path.stem] if path.stem in GENERATED else path.read_text(encoding='utf-8')
    s = s.replace('\r', '')
    sym = s.split('<Symbol>')[1].split('</Symbol>')[0]
    ports = sorted((int(n), int(x), int(y)) for x, y, n in re.findall(r'<\.PortSym (-?\d+) (-?\d+) (\d+) \d+>', sym))
    texts = re.findall(r'<Text (-?\d+) (-?\d+) 10 #15354c 0 "([^"]+)">', sym)
    names = []
    for n, x, y in ports:
        best = min(texts, key=lambda t: abs(int(t[1]) - (y - 12)) + abs((int(t[0]) - x) * (1 if x < 0 else 0.01)) + (0 if (int(t[0]) < 0) == (x < 0) else 1e6))
        names.append(best[2])
    return [(x, y) for n, x, y in ports], names


def xform(p, mirror, rot):
    x, y = p
    if mirror:
        y = -y
    for _ in range(rot % 4):
        x, y = y, -x
    return x, y


class Sheet:
    def __init__(self, name, w, h, scale=0.5, sub=False, lib18=''):
        self.n = name; self.w = w; self.h = h; self.s = scale; self.is_sub = sub
        self.sym = []; self.comps = []; self.wires = []; self.paint = []
        self.lib18 = lib18

    # ---------- 图面 ----------
    def text(self, x, y, v, size=12, cl=ink):
        assert '"' not in v
        self.paint.append(f'<Text {x} {y} {size} {cl} 0 "{v}">')

    def box(self, x, y, w, h, title='', cl=teal):
        self.paint.append(f'<Rectangle {x} {y} {w} {h} {pale} 2 1 #ffffff 1 0>')
        if title:
            self.text(x + 19, y + 10, title, 15, cl)

    def rule(self, x, y, w):
        self.paint.append(f'<Line {x} {y} {w} 0 {pale} 2 1>')

    # ---------- 连线 ----------
    def wire(self, x1, y1, x2, y2, net=''):
        assert (x1 == x2) ^ (y1 == y2), (x1, y1, x2, y2)
        if x2 < x1 or y2 < y1:
            x1, y1, x2, y2 = x2, y2, x1, y1
        if net:
            mark = (x2 - x1 + y2 - y1) // 2
            self.wires.append(f'<{x1} {y1} {x2} {y2} "{net}" {x1 + 4} {y1 - 29} {mark} "">')
        else:
            self.wires.append(f'<{x1} {y1} {x2} {y2} "" 0 0 0 "">')

    def stub(self, x, y, net, side, length=90):
        if net == '0':
            self.wire(x, y, x, y + 40)
            self.gnd(x, y + 40)
            return
        self.wire(x - length, y, x, y, net) if side == 'L' else self.wire(x, y, x + length, y, net)

    def gnd(self, x, y):
        self.comps.append(f'<GND * 1 {x} {y} 0 0 0 0>')

    def port(self, i, x, y, net):
        self.comps.append(f'<Port P{i} 1 {x} {y} -59 -14 0 0 "{i}" 1 "analog" 0 "v" 0 "" 0>')
        self.wire(x, y, x + 90, y, net)

    def sub(self, name, cell, x, y, nets, celldir, txt=(-110, 0)):
        pins, _ = symbol_pins(Path(celldir) / (cell + '.sch'))
        assert len(pins) == len(nets), (cell, len(pins), len(nets))
        self.comps.append(f'<Sub {name} 1 {x} {y} {txt[0]} {txt[1]} 0 0 "{cell}.sch" 0>')
        for (dx, dy), net in zip(pins, nets):
            self.stub(x + dx, y + dy, net, 'L' if dx < 0 else 'R')

    def inverter(self, x0, y0, names, wp, lp, wn, ln, a, y, vp='vp'):
        """逐线复制 BtInv.sch 的反相器画法（PMOS 在 (x0, y0)，NMOS 在其下 190），只平移并改尺寸和网络名。
        a 可以是 (PMOS 栅网络, NMOS 栅网络)，两管栅极分开接。"""
        ap, an = (a, a) if isinstance(a, str) else a
        dx, dy = x0 - 290, y0 - 280
        P = lambda x, yy: (x + dx, yy + dy)
        (xp, yp), (xn, yn), (xg, yg) = P(290, 280), P(290, 470), P(290, 538)
        self.comps.append(f'<Lib {names[0]} 1 {xp} {yp} 65 -22 1 0 "{self.lib18}" 0 "PMOS18" 0 "{wp:g}u" 0 "{lp:g}u" 0>')
        self.comps.append(f'<Lib {names[1]} 1 {xn} {yn} 65 -22 0 0 "{self.lib18}" 0 "NMOS18" 0 "{wn:g}u" 0 "{ln:g}u" 0>')
        self.gnd(xg, yg)
        for x1, y1, x2, y2, net in [(180, 280, 260, 280, ap), (310, 280, 328, 280, ''), (328, 232, 328, 280, ''),
                                    (290, 232, 328, 232, ''), (290, 232, 290, 250, ''), (215, 232, 290, 232, vp),
                                    (180, 470, 260, 470, an), (310, 470, 328, 470, ''), (328, 470, 328, 518, ''),
                                    (290, 518, 328, 518, ''), (290, 500, 290, 518, ''), (290, 518, 290, 538, ''),
                                    (290, 310, 290, 375, ''), (290, 375, 290, 440, ''), (290, 375, 420, 375, y)]:
            (a1, b1), (a2, b2) = P(x1, y1), P(x2, y2)
            self.wire(a1, b1, a2, b2, net)
        self.text(xp + 65, yp + 4, f'{wp:g} / {lp:g}', 10, teal)
        self.text(xn + 65, yn + 4, f'{wn:g} / {ln:g}', 10, blue)

    # ---------- 输出 ----------
    def dump(self):
        head = f'''<Qucs Schematic 26.2.0>
<Properties>
  <View=0,0,{self.w},{self.h},{self.s},0,0>
  <Grid=10,10,1>
  <DataSet={self.n}.dat>
  <DataDisplay={self.n}.dpl>
  <OpenDisplay={0 if self.is_sub else 1}>
  <Script={self.n}.m>
  <RunScript=0>
  <showFrame=0>
  <FrameText0=RoF>
  <FrameText1=MZM>
  <FrameText2=TSMC 180 nm>
  <FrameText3=Thermal>
</Properties>
'''
        out = head
        for tag, items in (('Symbol', self.sym), ('Components', self.comps), ('Wires', self.wires), ('Diagrams', []), ('Paintings', self.paint)):
            out += f'<{tag}>\n' + ''.join('  ' + z + '\n' for z in items) + f'</{tag}>\n'
        return out

    def symbol(self, left, right, width=240, cl=teal):
        """left/right: 端口名列表。端口号按先左后右编号。"""
        n = max(len(left), len(right))
        height = 40 * n + 60
        a, b = width // 2, height // 2
        self.sym += [f'<.ID {-a + 10} {b + 6} X>', f'<Rectangle {-a} {-b} {width} {height} {cl} 3 1 #ffffff 1 0>',
                     f'<Text {-a + 13} {-b + 7} 12 {cl} 0 "{self.n}">']
        k = 1
        for side, names in ((-1, left), (1, right)):
            for i, nm in enumerate(names):
                y = -b + 50 + 40 * i
                y -= y % 10
                x = side * (a + 30)
                self.sym.append(f'<.PortSym {x} {y} {k} {0 if side < 0 else 180}>')
                self.sym.append(f'<Line {x} {y} {-side * 30} 0 {cl} 2 1>')
                tx = -a + 9 if side < 0 else a - 10 - 10 * len(nm)
                self.sym.append(f'<Text {tx} {y - 12} 10 {ink} 0 "{nm}">')
                k += 1


def write_crlf(path, text):
    """D 版迁移副本使用 CRLF 行尾，新文件保持一致。"""
    Path(path).write_bytes(text.replace('\r\n', '\n').replace('\n', '\r\n').encode('utf-8'))


# ====================== 离线连线提取 ======================
class UF:
    def __init__(self):
        self.p = {}

    def f(self, a):
        self.p.setdefault(a, a)
        while self.p[a] != a:
            self.p[a] = self.p[self.p[a]]
            a = self.p[a]
        return a

    def u(self, a, b):
        self.p[self.f(a)] = self.f(b)


def netlist(path, celldir=None, libpins=LIBPINS):
    """返回 (元件列表, 端口网络, 问题列表)。元件为 (类型, 名称, [网络], 参数)。"""
    path = Path(path)
    celldir = Path(celldir or path.parent)
    s = path.read_text(encoding='utf-8').replace('\r', '')
    comp = s.split('<Components>')[1].split('</Components>')[0]
    wires = s.split('<Wires>')[1].split('</Wires>')[0]
    uf = UF(); labels = {}; problems = []
    segs = []
    for m in re.finditer(r'<(-?\d+) (-?\d+) (-?\d+) (-?\d+) "([^"]*)"', wires):
        x1, y1, x2, y2 = map(int, m.groups()[:4])
        a, b = ('p', x1, y1), ('p', x2, y2)
        uf.u(a, b)
        segs.append((x1, y1, x2, y2))
        if m[5]:
            labels.setdefault(m[5], []).append(a)
    for name, pts in labels.items():
        uf.u(('label', name), pts[0])
        for q in pts[1:]:
            uf.u(pts[0], q)
    endpoints = {(x, y) for x1, y1, x2, y2 in segs for x, y in ((x1, y1), (x2, y2))}
    # 端点落在另一段导线中间：Qucs-S 会视为相连，这里同样合并并记录
    for x, y in endpoints:
        for x1, y1, x2, y2 in segs:
            if (x, y) in ((x1, y1), (x2, y2)):
                continue
            if (x1 == x2 == x and min(y1, y2) < y < max(y1, y2)) or (y1 == y2 == y and min(x1, x2) < x < max(x1, x2)):
                uf.u(('p', x, y), ('p', x1, y1))
                problems.append(f'T 形连接 {x},{y}')
    items = []; ports = {}
    gnd = ('label', '0')
    for line in comp.splitlines():
        line = line.strip()
        m = re.match(r'<(\S+) (\S+) (\d) (-?\d+) (-?\d+) (-?\d+) (-?\d+) (\d) (\d) ?(.*)>$', line)
        if not m:
            continue
        typ, name = m[1], m[2]
        x, y, mir, rot = int(m[4]), int(m[5]), int(m[8]), int(m[9])
        rest = m[10]
        if typ in NOPIN:
            items.append((typ, name, [], rest)); continue
        if typ == 'GND':
            uf.u(('p', x, y), gnd); continue
        if typ == 'Port':
            num = int(re.match(r'"(\d+)"', rest)[1])
            ports[num] = ('p', x, y); continue
        if typ == 'Lib':
            q = re.findall(r'"([^"]*)"', rest)
            cell = q[1]
            pins = libpins[cell]
            params = [q[0].rsplit('/', 1)[-1]] + q[2:]      # 库名，其后为尺寸
            typ = 'Lib:' + cell
        elif typ == 'Sub':
            cell = re.match(r'"([^"]+)\.sch"', rest)[1]
            pins, _ = symbol_pins(celldir / (cell + '.sch'))
            params = []
            typ = 'Sub:' + cell
        elif typ in TWOPIN:
            pins = TWOPIN[typ]; params = re.findall(r'"([^"]*)"', rest)[:1]
        else:
            problems.append(f'未识别的元件 {typ} {name}'); continue
        pts = []
        for p in pins:
            dx, dy = xform(p, mir, rot)
            pts.append(('p', x + dx, y + dy))
        items.append((typ, name, pts, params))
    # 命名网络
    names = {}
    for lab in labels:
        r = uf.f(('label', lab))
        names.setdefault(r, lab)
    names[uf.f(gnd)] = '0'
    roots = {}
    for lab in labels:
        roots.setdefault(uf.f(('label', lab)), []).append(lab)
    for r, labs in roots.items():
        if len(labs) > 1 or r == uf.f(gnd):
            problems.append(f'不同标号或地被连成同一网络：{labs}')
    used = {}
    for typ, name, pts, _ in items:
        for p in pts:
            used.setdefault(uf.f(p), []).append(name)
    for num, p in ports.items():
        used.setdefault(uf.f(p), []).append(f'P{num}')
    auto = 0
    def nm(p):
        nonlocal auto
        r = uf.f(p)
        if r not in names:
            auto += 1
            names[r] = f'_n{auto}'
        return names[r]
    out = []
    for typ, name, pts, params in items:
        nets = [nm(p) for p in pts]
        for p, n in zip(pts, nets):
            if len(used[uf.f(p)]) < 2 and n.startswith('_n'):
                problems.append(f'{name} 的引脚悬空：{p[1]},{p[2]}')
        out.append((typ, name, nets, params))
    portnets = {k: nm(p) for k, p in sorted(ports.items())}
    for k, p in ports.items():
        if len(used[uf.f(p)]) < 2:
            problems.append(f'端口 {k} 未连接')
    return out, portnets, problems


PARAMS = {'NMOS18': ['W', 'L'], 'PMOS18': ['W', 'L'], 'NMOS33': ['W', 'L'], 'PMOS33': ['W', 'L'],
          'Cmim': ['Lt', 'Wt'], 'Rpoly': ['L', 'W'], 'MimArray': ['Lt', 'Wt', 'Npar']}


def spice(path, celldir=None):
    """把一张子图写成与 Qucs-S 导出相同写法的 .SUBCKT，用于对照和离线近似仿真。"""
    items, ports, problems = netlist(path, celldir)
    assert not problems, problems
    out = [f'.SUBCKT {Path(path).stem} ' + ' '.join(ports.values()) + ' ']
    for typ, name, nets, params in items:
        if typ.startswith('Lib:'):
            cell = typ[4:]
            vals = ' '.join(f'{k}={v.upper()}' for k, v in zip(PARAMS[cell], params[1:]))
            out.append(f'X{name} 0 ' + ' '.join(nets) + f' {params[0]}_{cell} {vals}')
        elif typ.startswith('Sub:'):
            out.append(f'{name} ' + ' '.join(nets) + ' ' + typ[4:])
        elif nets:
            raise ValueError(f'子图中不应有 {typ} {name}')
    out.append('.ENDS')
    return '\n'.join(out) + '\n'
