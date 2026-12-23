"""Local TSMC18 simulation helpers. No files outside this result directory are written by the sweeps."""
from pathlib import Path
import sys, re, time, os, csv, math, subprocess as sp, tempfile
from concurrent.futures import ThreadPoolExecutor
import numpy as np
sys.dont_write_bytecode=True
D=Path(__file__).resolve().parent
CAL=D.parent/'MZM_Cal'
sys.path.insert(0,str(CAL))
import benchcal as prev
from choose_code import fit,select
a=prev.a;b=a.b
a.D=D
PR=a.PR
NG=a.NG
Q=a.Q
MODEL=a.MODEL
one=a.one;read=a.read;write=a.write
RATIOS=prev.RATIOS
CORNERS=['tt','ss','ff','fs','sf']
ANCHORS=[-20,27,70]
KEYS=['nom','plus','minus','light075','light115']
CONDITIONS=a.POINTS
RF={'Rf0':(120.47,2.5),'Rf1':(128.43,2.5),'Rf2':(128.43,2.5)}
FIX={.475:3,.5:8,.525:12}
SEEDS=list(range(41100,41228))
def jobs(func,items,n=4):
    with ThreadPoolExecutor(max_workers=n) as worker:return list(worker.map(func,items))
def run(s,files,timeout=120):
    return a.run(s,files,timeout)
def geometry(s):
    for key,(l,w) in RF.items():
        old=next(q for q in s.splitlines() if q.startswith('X'+key+' '))
        new,n=re.subn(r'L=[0-9.]+[Uu] W=1[Uu]',f'L={l:g}U W={w:g}U',old)
        assert n==1,old
        s=one(s,old,new)
    return s
def loop(group='primitive',ratio=.5,co='tt',temp=27,cp=3,tau=.5,step=50,k=None):
    deck=geometry(prev.design('S20R',group,ratio,co,temp,cp,tau,step))
    return one(deck,'.param ktrim='+str(b.TRIMS[ratio]),'.param ktrim='+str(FIX[ratio] if k is None else k))
def deckcal(group='wide',temp=27,co='tt'):
    s=prev.equipment(loop(group,.5,co,temp))
    s=one(s,'v(flux)*v(factor)*ratio','v(flux)*v(factor)*v(kr)').replace('.control','Vratio kr 0 .5\n.control')
    return s
def batch(deck,commands,seeds,timeout=150):
    ctrl=[];ff=[]
    for j,seed in enumerate(seeds):
        ctrl.extend(['setseed '+str(int(seed)),'reset'])
        for cmd,vec in commands:
            name=f'r{len(ff)}.dat'
            ctrl.extend([cmd,f'wrdata {name} {vec}','destroy all'])
            ff.append(name)
    arr,msg=run(deck+'\n'.join(ctrl)+'\nquit\n.endc\n.end\n',ff,timeout)
    return [arr[j:j+len(commands)] for j in range(0,len(ff),len(commands))],msg
def pdk(co='tt',temp=27):
    return f""".lib 'cmn018_assp_v1d3_usage.l' {co}_lib
.temp {temp}
.options method=gear maxord=2 reltol=1e-6 abstol=1e-14 vntol=1e-8
"""
def savecsv(name,a,fields):
    np.savetxt(D/name,a,delimiter=',',header=fields,comments='',fmt='%.12g')
def ranges(seq,size):
    return [seq[i:i+size] for i in range(0,len(seq),size)]
def setcommon():
    print('Models present',all((MODEL/q).exists() for q in ['cmn018_assp_v1d3_usage.l','cmn018_assp_v1d3.l']))
    print('Resistors',RF)
if __name__=='__main__':setcommon()
