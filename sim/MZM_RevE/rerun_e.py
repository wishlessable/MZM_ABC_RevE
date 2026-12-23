# -*- coding: utf-8 -*-
"""E 版“读码失败自动重读”的复跑入口。沿用 sim\\MZM_UVLO\\rerun_d.py 的流程：
在 CandidateD\\reruns\\<时间> 下复制工程、Qucs-S 导出、ngspice 求解、出图，判据通过才把数据集装回工作区。

  python -X utf8 -B rerun_e.py BootRetryE        读码模块，约 3.2 ms
  python -X utf8 -B rerun_e.py BiasIC_RetryE     整机闭环，220 ms
  python -X utf8 -B rerun_e.py BiasIC_DWideRC    核心电源 RC，整机闭环，136 ms
  python -X utf8 -B rerun_e.py --read [图名]      只复核工作区中已保存的数据集
  python -X utf8 -B rerun_e.py --linear-mim 图名  固定电容模式（见 linear_mim.py），E 版各图和 D 版整机图均可

固定电容模式只在送进 ngspice 的网表里把 TSMC18 MIM 换成同值固定电容，正式图和工艺库不变。
按 README 8.2 第 3 条的条件可作正式结论。复跑目录里另存 run_linear_mim.cir 和“固定电容模式.txt”，工作区数据集保持运行前的版本。

D 版的整机图已改用 IcBootE，原有回归仍用 rerun_d.py（例如 rerun_d.py BiasIC_Drive）。
"""
from pathlib import Path
import shutil
import sys
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'MZM_UVLO'))
sys.path.insert(0, str(HERE))
import rerun_d as rd
from readback_u import parsed
import check_e
from linear_mim import make_linear_mim

E = {'BootRetryE': '读码模块 3.2 ms：首帧读错、保持中翻位、连续两次重读失败',
     'BiasIC_RetryE': '整机 220 ms：首帧读错、100 ms 翻位后关断并重新锁定',
     'BiasIC_DWideRC': '整机 136 ms：芯片 VDD 前加 RC，回落 108 mV 不误复位，135 ms 上游短路'}
_read_current = rd.read_current


def read_current(n, root=rd.PRD, show=True):
    if n not in E:
        return _read_current(n, root, show)
    d, h = parsed(root / (n + '.dat.ngspice'))
    ok, msg = check_e.check(n, d)
    if show:
        print('\n'.join(msg), flush=True)
    return ok, msg, h, False


rd.read_current = read_current          # rd.execute 在求解后调用此函数做判定
rd.names.update(E)
_ConsoleRun = rd.ConsoleRun
LINEAR_NOTE = ('固定电容模式：送进 ngspice 的网表中，TSMC18 MIM 已换成同值固定电容。保留 PDK 的面积/周长公式、'
               '温度系数和角点系数，去掉电压系数（0–1.8 V 内不到 0.03%）和失配项。正式图和工艺库未改。'
               '这样做是为了避开 ngspice 改写 MIM 后的辅助支路在陡边沿处步长过小；按 README 8.2 第 3 条的条件可作正式结论。')


class LinearMimRun(_ConsoleRun):
    """ngspice 启动前，把临时目录中的 run.cir 换成固定电容版本，并在复跑目录留一份副本。"""
    folder_used = None

    def __init__(self, n, folder):
        super().__init__(n, folder)
        LinearMimRun.folder_used = folder

    def run(self, argv, *args, **kw):
        if argv[0] == str(rd.NG):
            deck = Path(kw['cwd']) / 'run.cir'
            s = make_linear_mim(deck.read_text(encoding='ascii').replace('\r', ''), rd.MODEL)
            deck.write_text(s, encoding='ascii')
            (self.folder / 'run_linear_mim.cir').write_text(s, encoding='ascii')
            print('固定电容模式：网表中的 MIM 已换成同值固定电容。', flush=True)
        return super().run(argv, *args, **kw)


def run_linear(n):
    if n not in rd.names or n == 'IcPinD':
        raise ValueError(f'{n} 不能用固定电容模式。')
    file = n + '.dat.ngspice'
    LinearMimRun.folder_used = None
    rd.ConsoleRun = LinearMimRun
    try:
        ok = rd.execute(n)
    finally:
        rd.ConsoleRun = _ConsoleRun
        out = LinearMimRun.folder_used
        if out is not None:
            (out / '固定电容模式.txt').write_text(LINEAR_NOTE + '\n', encoding='utf-8-sig')
            rep = out / '读数与复核.txt'
            if rep.is_file():
                rep.write_text(LINEAR_NOTE + '\n\n' + rep.read_text(encoding='utf-8-sig'),
                               encoding='utf-8-sig')
    if ok:
        # rd.execute 判据通过后会把数据集装回工作区；固定电容结果不进工作区，恢复为运行前的版本。
        target, backup = rd.PRD / file, out / 'previous.dat.ngspice'
        assert (out / file).is_file()
        if backup.is_file():
            shutil.copyfile(backup, target)
        else:
            target.unlink()
        print('固定电容模式：工作区数据集已恢复为运行前的版本。本次数据集和 .dpl 在', out, flush=True)
    return ok


def main():
    if not __debug__:
        raise RuntimeError('请勿使用 -O 选项。')
    args = sys.argv[1:]
    linear = '--linear-mim' in args
    args = [a for a in args if a != '--linear-mim']
    if linear:
        if len(args) != 1:
            raise ValueError('用法：rerun_e.py --linear-mim 图名')
        if not run_linear(args[0]):
            raise SystemExit(2)
        return
    if not args:
        print('MZM 自动偏置控制    /    E 版读码失败自动重读')
        for i, (n, s) in enumerate(E.items(), 1):
            print(f'{i:>2}    {n:<14}  {s}')
        print(' 0    退出')
        q = input('请选择序号或输入图名  ').strip()
        if q in ('', '0'):
            return
        args = [list(E)[int(q) - 1] if q.isdigit() else q]
    if args[0] in ('--read', '6'):
        items = args[1:] or list(E)
        result = []
        for n in items:
            if n not in E:
                raise ValueError(n)
            try:
                result.append(read_current(n)[0])
            except (OSError, ValueError, KeyError) as e:
                print('无法读取', n, str(e)[:180]); result.append(False)
        if not all(result):
            raise SystemExit(2)
        return
    if args[0] not in E:
        raise ValueError(f'{args[0]} 不是 E 版用例。D 版回归请用 rerun_d.py。')
    if not rd.execute(args[0]):
        raise SystemExit(2)


if __name__ == '__main__':
    main()
