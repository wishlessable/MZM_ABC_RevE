# -*- coding: utf-8 -*-
"""Linux 侧预跑：用本机编译的 ngspice-47 运行 Windows 上 Qucs-S 导出的网表。

只供 Claude 在 Linux 沙箱里提前排查，正式结论仍以 Windows 上的 rerun_d.py / rerun_e.py 为准。
运行方式仿照 sim_native.run_export：同样的 .spiceinit（hs 兼容、二进制输出、单线程），
同样的告警判据；网表第一行和 Qucs 数学函数文件的绝对路径换成本机路径。

用法：
  python3 ng47_local.py 导出网表.cir [--name 名称] [--sub 旧文本 新文本]... [--out 目录]
--sub 可重复，用于在导出网表上做逐字替换（每处旧文本必须恰好出现一次），例如把旧的子电路行换成新图对应的行。
"""
import argparse
import datetime
import re
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

OPT = Path.home() / 'opt'
NG = OPT / 'ngspice-47/bin/ngspice'
MODELS = OPT / 'tsmc18/hspice'          # 从 tsmc18.zip 解出的 models/hspice
MATHFUNC = OPT / 'qucs_inc/ngspice_mathfunc.inc'   # Qucs-S 26.2.0 自带的同名文件
HERE = Path(__file__).resolve().parent
PRJ = HERE.parent.parent / 'workspace' / 'MZM_ABC_UVLO_D_prj'
RUNS = OPT / 'runs'
ALERT = r'warning|error|invalid|unknown|aborted|failed|fatal|not found|singular matrix|timestep too small'


def load_raw(path):
    """读 ngspice 二进制 raw（实数），返回 {小写变量名: 数组}。"""
    with open(path, 'rb') as f:
        head = b''
        while True:
            line = f.readline()
            if not line:
                raise ValueError('raw 文件没有 Binary 段')
            head += line
            if line.strip() == b'Binary:':
                break
        txt = head.decode('latin1').splitlines()
        nv = int(next(l for l in txt if l.startswith('No. Variables')).split(':')[1])
        npnt = int(next(l for l in txt if l.startswith('No. Points')).split(':')[1])
        i = txt.index('Variables:')
        names = [txt[i + 1 + k].split('\t')[2] for k in range(nv)]
        data = np.fromfile(f, dtype='<f8', count=nv * npnt)
    npnt = len(data) // nv
    data = data[:npnt * nv].reshape(npnt, nv)
    return {n.lower(): data[:, k] for k, n in enumerate(names)}


# 仅供数值对照：--linear-mim 把 MIM 换成同值固定电容，实现与 Windows 上 rerun_e.py --linear-mim 共用 linear_mim.py。
sys.path.insert(0, str(Path(__file__).resolve().parent))
from linear_mim import make_linear_mim  # noqa: E402


# 本机预跑用：把归档的 D 版整机导出网表改成 E 版。Qucs-S 导出的两版网表只差三处：
# IcBootD 子电路换成 IcRetryE + IcBootE（Xmaster 的 pgd 改接 pgde，末尾加 Xretry），顶层实例名改 IcBootE。
# 下面 IcRetryE 的内容与当前 IcRetryE.sch（延迟电容为 MCdl 栅电容）一致；make_e.py 改了这个单元，这里要同步。
_BOOT_PINS = ('vp pgd waitn so csb sck si go rc word done load valid safe fault goodc goodm goodh '
              'cold0 cold1 cold2 cold3 norm0 norm1 norm2 norm3 high0 high1 high2 high3 ')
_D_HEAD = f'.SUBCKT IcBootD {_BOOT_PINS}\nXmaster vp pgd waitn go rc ck cb si sck csb word done IcMasterD\n'
_E_HEAD = ('.SUBCKT IcRetryE vp pgd fault waitn go pgde rtry \n'
           'XMDp 0 disc go vp vp TSMC18_PMOS18 W=0.4U L=4U\n'
           'XMDn 0 disc waitn 0 0 TSMC18_NMOS18 W=0.4U L=0.36U\n'
           'XMCdl 0 0 disc 0 0 TSMC18_NMOS18 W=6U L=6U\n'
           'Xchg vp disc chg BtInv\nXfb vp fault fb BtInv\nXn1 vp chg rtry n1 BtNd2\nXq vp fb n1 rtry BtNd2\n'
           'Xrb vp rtry rb BtInv\nXpa vp pgd rb pgn BtNd2\nXpe vp pgn pgde BtInv4\n.ENDS\n'
           f'.SUBCKT IcBootE {_BOOT_PINS}\nXmaster vp pgde waitn go rc ck cb si sck csb word done IcMasterD\n')
_D_TAIL = ('high0 high1 high2 high3 BtStore\n.ENDS\n')
_E_TAIL = ('high0 high1 high2 high3 BtStore\nXretry vp pgd fault waitn go pgde rtry IcRetryE\n.ENDS\n')


def make_e_from_d(s):
    assert s.count(_D_HEAD) == 1, '找不到 D 版 IcBootD 子电路'
    a = s.index(_D_HEAD)
    b = s.index('.ENDS\n', a)
    body = s[a:b + 6]
    assert body.count(_D_TAIL) == 1
    s = s[:a] + body.replace(_D_HEAD, _E_HEAD).replace(_D_TAIL, _E_TAIL) + s[b + 6:]
    assert len(re.findall(r'(?m) IcBootD$', s)) == 1, '顶层应只有一个 IcBootD 实例'
    s = re.sub(r'(?m) IcBootD$', ' IcBootE', s)
    assert 'IcBootD' not in s
    return s


def prepare(src, subs, linear_mim=False, e_from_d=False):
    s = src.replace('\r', '')
    if e_from_d:
        s = make_e_from_d(s)
    if linear_mim:
        s = make_linear_mim(s, MODELS)
    for old, new in subs:
        assert s.count(old) == 1, ('替换文本应恰好出现一次', old, s.count(old))
        s = s.replace(old, new)
    first, rest = s.split('\n', 1)
    name = Path(first.split()[-1].replace('\\', '/')).stem if first.startswith('* Qucs') else 'netlist'
    s = '* Qucs-S / ngspice / ' + name + '\n' + rest
    s = re.sub(r'(?m)^\.INCLUDE "([^"]+)"', lambda m: '.INCLUDE "' + str(MATHFUNC) + '"'
               if m[1].endswith('ngspice_mathfunc.inc') else m[0], s)
    return name, s


def run(cir, name=None, subs=(), out=None, linear_mim=False, e_from_d=False):
    src = Path(cir).read_text(encoding='utf-8', errors='strict')
    stem, net = prepare(src, subs, linear_mim, e_from_d)
    name = name or stem
    wd = Path(out) if out else RUNS / (name + '_' + datetime.datetime.now().strftime('%Y%m%d_%H%M%S'))
    wd.mkdir(parents=True, exist_ok=False)
    # ngspice 的 sourcepath 认不出含中文的工程路径，所以把网表 .include 的工程文件复制到运行目录；
    # 与 run_export 一样，先核对它和 D 版快照一致。
    for inc in sorted(set(re.findall(r"(?mi)^\.include '([^'/\\]+)'", net))):
        body = (PRJ / inc).read_bytes()
        snap = HERE.parent / 'MZM_UVLO' / 'CandidateD' / 'Qucs' / inc
        assert not snap.is_file() or snap.read_bytes() == body, ('工程中的文件与 D 版快照不同', inc)
        (wd / inc).write_bytes(body)
    (wd / '.spiceinit').write_text('set ngbehavior=hs\nset filetype=binary\nset num_threads=1\n'
                                   f'set sourcepath = ( . {MODELS} )\n', encoding='ascii')
    (wd / 'run.cir').write_text(net, encoding='utf-8')
    t0 = time.time()
    print('本机 ngspice-47 运行', name, '目录', wd, flush=True)
    with open(wd / 'stdout.txt', 'wb') as fo, open(wd / 'stderr.txt', 'wb') as fe:
        p = subprocess.run([str(NG), '-b', 'run.cir'], cwd=wd, stdout=fo, stderr=fe)
    msg = ((wd / 'stdout.txt').read_bytes() + (wd / 'stderr.txt').read_bytes()).decode('utf8', 'replace')
    msg = re.sub(r'\s*Reference value\s*:\s*\S+', '', msg)
    clean = '\n'.join(q for q in msg.splitlines() if q.strip())
    (wd / 'ngspice.log').write_text(clean, encoding='utf-8')
    alerts = [a for a in clean.splitlines() if re.search(ALERT, a, re.I)]
    raws = sorted(wd.glob('custom#*#.plot'))
    print(f'用时 {time.time() - t0:.0f} s，返回码 {p.returncode}，告警 {len(alerts)} 条，raw {len(raws)} 个', flush=True)
    for a in alerts[:6]:
        print('  ', a)
    ok = p.returncode == 0 and not alerts and 'modes selected: hs' in msg and raws
    return ok, wd, raws


D_CASES = ('BiasIC_Drive', 'BiasIC_DLow', 'BiasIC_DRamp', 'BiasIC_DSpan', 'BiasIC_DWide', 'BiasIC_WWide',
           'BiasIC_EN', 'IcRampD', 'IcPermitD', 'IcPinD', 'IcSizeD', 'IcWindowD', 'UvCompareD')


def as_dataset(raw):
    """raw 变量名换成数据集里的写法：time → time_s，v(x) → x，其余不变。"""
    d = {}
    for k, v in raw.items():
        d['time_s' if k == 'time' else k[2:-1] if k.startswith('v(') and k.endswith(')') else k] = v
    return d


def judge(raw_path, case):
    """用 Windows 复跑脚本的同一套判据检查本机波形：D 版各图用 rerun_d.brief，E 版测试图用 check_e。"""
    d = as_dataset(load_raw(raw_path))
    import subprocess as _sp
    if not hasattr(_sp, 'CREATE_NO_WINDOW'):
        _sp.CREATE_NO_WINDOW = 0              # D 版脚本按 Windows 写，Linux 上只缺这个常量
    sys.path[:0] = [str(HERE), str(HERE.parent / 'MZM_UVLO')]      # E 版 RC 图的判据也要用 D 版脚本
    if case in D_CASES:
        import rerun_d                       # 与 Windows 上 rerun_d.py 用同一个判据函数 brief
        ok, notes = rerun_d.brief(case, d)
    else:
        import check_e
        ok, notes = check_e.check(case, d)
    return ok, notes


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cir', help='导出网表；与 --judge-only 合用时为 raw 文件')
    ap.add_argument('--name')
    ap.add_argument('--out')
    ap.add_argument('--sub', nargs=2, action='append', default=[], metavar=('OLD', 'NEW'))
    ap.add_argument('--judge', help='跑完后按该图的判据检查，如 BiasIC_Drive、BootRetryE')
    ap.add_argument('--judge-only', action='store_true', help='不运行，只检查已有 raw')
    ap.add_argument('--linear-mim', action='store_true', help='数值对照：MIM 换成同值固定电容')
    ap.add_argument('--e-from-d', action='store_true', help='把 D 版整机导出网表改成 E 版（IcBootD 换 IcBootE）')
    a = ap.parse_args()
    if a.judge_only:
        ok, notes = judge(a.cir, a.judge)
        print('\n'.join(notes))
        sys.exit(0 if ok else 2)
    ok, wd, raws = run(a.cir, a.name, a.sub, a.out, a.linear_mim, a.e_from_d)
    print('完成' if ok else '未通过运行检查', wd)
    if ok and a.judge:
        main_raw = next((r for r in raws if r.name == 'custom#run#.plot'), raws[0])   # EN 另有 detail 图
        ok, notes = judge(main_raw, a.judge)
        print('\n'.join(notes))
    sys.exit(0 if ok else 2)


if __name__ == '__main__':
    main()
