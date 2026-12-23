# -*- coding: utf-8 -*-
"""固定电容模式：把网表里的 TSMC18 MIM 换成同值的固定电容，只用于数值上难以跑完的复跑。

为什么需要：PDK 的 mimcap_2p0_sin_3ds 电容值里同时含 v(top,bottom) 和 temper。ngspice 读到这类
电容时，会把它改写成 1 µF 辅助电容加电流测量支路（源码 inpcom.c 的 b_transformation_wanted）。
电路里任何事件一旦逼出亚皮秒步长，所有 MIM 的这条支路都难以收敛，报错的总是某只 MIM 的
vcurrmeascmim 支路，哪怕它本身没在动。E 版的 fault 置位和上电陡边沿正好落在这个边缘上。

替换后保留：PDK 的面积/周长公式、温度系数（按网表 .temp 先算成数值）、角点系数 cmimbb_2p0_mimfac。
去掉：电压系数（0–1.8 V 内不到 0.03%）和失配项。正式图和工艺库都不改，只改送进 ngspice 的网表。

公式里的系数属于工艺参数，不写在本文件里，运行时从本机工艺库的 mimcap_2p0_sin_3ds 读取。
直接运行本文件只做核对，不做仿真：用已有固定电容复跑的导出网表重新生成一遍，与当时 ngspice 读入的网表比较。
  python -X utf8 -B linear_mim.py [工艺库目录]
"""
from pathlib import Path
import re
import sys

MODEL_FILE = 'cmn018_assp_v1d3.l'
_D_SINGLE = 'Xcore p n mimcap_2p0_sin_3ds lt={Lt} wt={Wt}\n'
_D_ARRAY = 'Xcore p n mimcap_2p0_sin_3ds lt={Lt} wt={Wt} mf={Npar}\n'


def mim_coefficients(models):
    """从工艺库读面积项 ca、周长项 cf、线宽修正 dw（µm）和两个温度系数。写法与预期不同就停下，不猜。"""
    path = Path(models) / MODEL_FILE
    cell = re.findall(r'(?ims)^\.subckt[ \t]+mimcap_2p0_sin_3ds[ \t].*?^\.ends[ \t]+mimcap_2p0_sin_3ds[ \t]*$',
                      path.read_text(encoding='latin-1'))
    assert len(cell) == 1, ('工艺库中应恰好有一个 mimcap_2p0_sin_3ds', str(path), len(cell))
    got = re.findall(r'(?i)\b(ca|cf|dw|ptc1|ptc2)=([-+]?[0-9.]+(?:e[-+]?[0-9]+)?)(\S*)', cell[0])
    units = sorted((k.lower(), u.lower()) for k, _, u in got)
    assert units == [('ca', ''), ('cf', ''), ('dw', 'u'), ('ptc1', ''), ('ptc2', '')], ('工艺库 MIM 参数的写法与预期不同', units)
    return {k.lower(): float(v) for k, v, _ in got}


def mim_core(temp, models):
    """与工艺库标称公式相同：面积项加周长项，乘以 25 ℃ 为基准的温度系数和角点系数。"""
    q = mim_coefficients(models)
    tf = 1 + q['ptc1'] * (temp - 25) + q['ptc2'] * (temp - 25) ** 2
    ca, cf, dw = (f'{q[k]:.12g}' for k in ('ca', 'cf', 'dw'))
    return (f"((Wt+{dw}u)*(Lt+{dw}u)*1e12*{ca}+2*((Wt+{dw}u)+(Lt+{dw}u))*1e6*{cf})*1e-15"
            f"*{tf:.12g}*cmimbb_2p0_mimfac")


def make_linear_mim(s, models):
    """s 为网表文本（换行已统一为 \\n），models 为本次仿真所用的工艺库目录。
    TSMC18_Cmim 与 MZMUVLO_MimArray 两个外壳中的 Xcore 各换一次；图里没用到 MimArray 时网表中
    也没有这个外壳，只换 TSMC18_Cmim。"""
    temps = re.findall(r'(?mi)^\.temp\s+(\S+)', s)
    assert len(temps) == 1, ('网表应有且只有一条 .temp', temps)
    core = mim_core(float(temps[0]), models)
    done = 0
    for old, new in [(_D_SINGLE, f"Ccore p n {{{core}}}\n"),
                     (_D_ARRAY, f"Ccore p n {{Npar*{core}}}\n")]:
        assert s.count(old) <= 1, ('MIM 外壳子电路重复出现', old)
        done += s.count(old)
        s = s.replace(old, new)
    assert done, '网表中没有 TSMC18 MIM，不需要固定电容模式'
    assert 'mimcap_2p0_sin_3ds lt=' not in s, '还有未替换的 MIM 实例'
    assert not re.search(r'(?m)^Ccore .*(temper|v\(|i\(|hertz|time)', s)
    return s


def main():
    """核对用：前两行（标题、数学函数文件路径）由复跑流程另行改写，与电容无关，不参与比较。"""
    models = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.home() / 'QucsWorkspace' / 'models' / 'TSMC18'
    runs = Path(__file__).resolve().parents[1] / 'MZM_UVLO' / 'CandidateD' / 'reruns'
    done = bad = 0
    for used in sorted(runs.glob('*/run_linear_mim.cir')):
        src, = used.parent.glob('*_export.cir')
        new = make_linear_mim(src.read_text(encoding='utf-8'), models).split('\n')
        ok = new[2:] == used.read_text(encoding='ascii').split('\n')[2:]
        print(used.parent.name, src.name[:-len('_export.cir')], '一致' if ok else '不一致')
        done, bad = done + 1, bad + (not ok)
    print(f'共核对 {done} 次固定电容复跑，不一致 {bad} 次。' if done else '没有找到固定电容复跑，未核对。')
    if bad or not done:
        raise SystemExit(2)


if __name__ == '__main__':
    main()
