# -*- coding: utf-8 -*-
"""整机 DWide/WWide 加核心电源 RC 后的核对：检查项取自 span_verify.inspect_span，按“不误复位”判断。

原判据要求芯片 VDD 与理想源相差不到 2 µV，加 RC 后必然不满足，所以去掉这几条和按理想上电定的读码时刻窗口，
其余（读帧、数据沿、引脚时序电平、fault、GO/valid 保持、锁定、kact）逐条列出。不改 span_verify.py。
用法：python3 rc_judge.py 运行目录名（在 ng47_local.RUNS 下） 说明
"""
import subprocess
import sys
from pathlib import Path

import numpy as np

if not hasattr(subprocess,'CREATE_NO_WINDOW'): subprocess.CREATE_NO_WINDOW=0
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'MZM_UVLO'))
from ng47_local import RUNS, load_raw, as_dataset
from span_verify import *
def go(n,label):
    d=as_dataset(load_raw(RUNS/n/'custom#run#.plot')); t=d['time_s']; v=d['vdd']; h=d['heatmw']; end=.225
    out=[]; ck=lambda s,ok,x='':out.append(f"  {'通过' if ok else '不符'}  {s} {x}")
    E=lambda k,up,ref=R/2:edge(t,d[k],ref,up)
    ck('数据完整',abs(t[-1]-end)<1e-10 and all(np.isfinite(q).all() for q in d.values()))
    tx=list(frames(d,R)); rail=float(np.interp((tx[0][0]+tx[0][1])/2,t,v)); ck('读码时芯片 VDD',True,f'{rail*1e3:.3f} mV，帧内变化 {np.ptp(v[(t>=tx[0][0])&(t<=tx[0][1])])*1e3:.3f} mV')
    ck('读帧',len(tx)==1 and all(len(x[2])==len(x[3])==40 and x[4]==0x300 and x[5]==0x036324 for x in tx),f'{len(tx)} 帧 {[hex(x[5]) for x in tx]} {tx[0][0]*1e6:.2f}–{tx[0][1]*1e6:.2f} µs')
    for nm,f in (('计数器',lambda r:probe('BiasIC_WWide','span',FOLDER,False,data=d,rail=r)),('数据沿',lambda r:sum(map(list,check_edges('BiasIC_WWide',FOLDER,probe('BiasIC_WWide','span',FOLDER,False,data=d,rail=r),'W',data=d,rail=r)),[])),
                 ('引脚时序电平',lambda r:[pin(d,'BiasIC_WWide',j+1,*x,rail=r) for j,x in enumerate(tx)])):
        for r in (R,rail):
            try:
                a=f(r); bad=[z for z in a if not z.get('passed',True)]; ck(f'{nm}（rail={r:.5f}）',not bad,f'{len(a)-len(bad)}/{len(a)}'+(f' {bad[0]}' if bad else ''))
            except Exception as e: ck(f'{nm}（rail={r:.5f}）',False,f'{type(e).__name__} {e}'[:200])
    vu,vf=E('valid',True),E('valid',False)
    ck('valid 与片选释放一致',len(vu)==len(tx) and all(abs(vu[j]-tx[j][1])<70e-9 for j in range(min(len(vu),len(tx)))))
    ck('fault 从未置位',max(d['fault'])<.1); ck('读码前加热关断',max(h[t<vu[0]-1e-9])<.01)
    print('  次数',{k:(len(E(k,True)),len(E(k,False))) for k in('pgd','go','valid','load','sck')},'pgd→go %.2f µs'%((E('go',True)[0]-E('pgd',True)[0])*1e6))
    m=t>=.097
    for k in('go','valid'): ck(f'{k} 回落前后保持',min(d[k][m]/v[m])>.7 and not len(E(k,False)),f'最低 {min(d[k][m]/v[m]):.4f} VDD')
    lk=stay(t,d['errdeg'],0,.097); ck('首次锁定 <92 ms',lk is not None and lk<92,f'{lk:.3f} ms')
    a=t>=.110; ck('回落后相位',True,f"最大 {max(abs(d['errdeg'][a])):.3f}°，回落前最大 {max(abs(d['errdeg'][(t>=.092)&(t<.110)])):.3f}°，末段 {mean(t,d['errdeg'],end-.005,end):.3f}°")
    ck('kact',abs(mean(t,d['kact'],end-.005,end)-4)<.08,f"{mean(t,d['kact'],end-.005,end):.4f}"); ck('加热功率',True,f'{min(h[m]):.3f}~{max(h[m]):.3f} mW')
    print('==',label); print('\n'.join(out))
go(sys.argv[1],sys.argv[2])
