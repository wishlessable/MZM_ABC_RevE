"""Fully integrated release timer. The off-chip 470 pF path remains an independent reference."""
from gridu import *
from threading import Lock
BUILDLOCK=Lock()
from cells import Cell,cells,Part,net as _basic_net
def net(names,mc=False):
    s=_basic_net(names,mc)
    if 'IcWait' in s:
        a=next(q for q in cells['IcWait'].parts if q.name=='Timer')
        src=f'XTimer waitn 0 mimcap_2p0_sin_3ds lt={a.l:g}U wt={a.w:g}U'
        assert s.count(src)==1
        s=s.replace(src,'XTimer waitn 0 '+mim_u.component('Timer',a.w,a.l))
    return s
@dataclass(frozen=True)
class Timer:
    refw:float=80
    refl:float=6
    outw:float=1.2
    outl:float=6
    rb:float=2100
    side:float=27.87
    dr:float=5
    dl:float=.6
    fb:float=.8
    fl:float=2.4
    biasgate:bool=False
    restore:float=0
T0=Timer()
def addtimer(t=T0):
    # Fresh copies avoid modifying the archived BtStart, BtMaster and BtBoot.
    a=Cell('IcWait','pgd waitn','go','片上计时与快速复位')
    a.x('BtInv','ip','pgd pdown')
    a.add('RP','Rset',['bias','gated' if t.biasgate else '0'],2.5,t.rb)
    a.m('P','B','bias','bias','vp',t.refw,t.refl)
    a.m('P','Out','waitn','bias','vp',t.outw,t.outl)
    if t.biasgate:
        a.m('N','En','gated','pgd','foot',2,.6)
        a.m('N','Stop','foot','gob','0',2,.6)
    a.add('CM','Timer',['waitn','0'],t.side,t.side)
    a.m('N','dr','waitn','pdown','0',t.dr,t.dl)
    a.x('BtInv','st','waitn waitb')
    a.x('BtInv','in','waitb late')
    if t.fb:
        a.m('P','FP','waitb','late','vp',2*t.fb,t.fl)
        a.m('N','FN','waitb','late','0',t.fb,t.fl)
    if t.restore:a.m('P','Hold','waitn','gob' if t.biasgate else 'waitb','vp',t.restore,2)
    a.x('BtNd2','rn','late pgd gob')
    a.x('BtInv4','go','gob go')
    for old,new,aa,bb in [('BtMaster','IcMaster','BtStart','IcWait'),('BtBoot','IcBoot','BtMaster','IcMaster')]:
        b=cells[old]
        y=Cell(new,' '.join(b.ins),' '.join(b.outs),b.title)
        y.parts=[replace(p,kind=bb) if p.kind==aa else p for p in b.parts]
    return a
def timing(c=T0,co='tt',temp=27,v=1.8,r=100,seed=None,step='1u',extra='',stop=None,cap=0,pulse=False,mode='both',offset=0,**kw):
    with BUILDLOCK:
        a=addtimer(c)
        s='Fully integrated MIM timer\n'+PDK.format(co=co,temp=temp)
        s+=net(['IcWait'],bool(seed and mode!='guard'))+assembly(S,mc=bool(seed and mode!='timer'),lm=False)
    s+='Vtim vdd vt 0\nXStart vt pgd waitn go IcWait\nCload go 0 180f\n'
    if cap:s+=f'Cp waitn 0 {cap}f\n'
    s+='.options trtol=1 reltol=1e-4 abstol=1e-10\n'+extra
    if pulse:s+='Vdd vdd 0 PWL(0 0 100u 1.8 1000u 1.8 1020u 1.71 1200u 1.71 1220u 1.8)\nVhh vh 0 PWL(0 0 100u 3.3 2100u 3.3 2125u 2.8 2300u 2.8 2325u 3.3)\n'
    else:s+=ramps(v=v,r=r,delay=offset)
    vec=PROBE+['xstart.bias','xstart.waitb','xstart.late']
    e=' '.join('v('+k+')' for k in vec)+' i(vtim) i(vuvc) i(vuvh)'
    if not stop:stop='3.4m' if pulse else u(r+1050+offset)
    s+=ctrl(stop,step,e,seed)
    q=simulate(s,'icd',['t']+vec+['itm','ic','ih'])
    assert abs(q['t'][-1]-secs(stop))<1e-10
    return q
def check_t(q):
    t=q['t']*1e6;v=q['vdd'][-1]
    up=lambda k:edge(t,q[k],v/2)
    p=up('pgd');g=up('go');eg=up('xstart.late')
    return dict(pg_count=len(p),go_count=len(g),go_us=g[0] if len(g) else None,delay_us=(g[0]-p[0] if len(g)*len(p) else None),trigger_V=np.interp(g[0],t,q['waitn']) if len(g) else None,
        cap_end_V=q['waitn'][-1],bias_end_V=q['xstart.bias'][-1],timer_idle_uW=v*q['itm'][-1]*1e6,go_internal=len(eg),
        timer_peak_uA=np.max(q['itm'][t>=110])*1e6)
def start_trial(k):
    i,tc,co,temp,v=k
    q=timing(tc,co,temp,v,r=1000)
    r=check_t(q)
    print(' '.join(map(str,[i,co,temp,v,*[round(x,4) if x is not None else '-' for x in r.values()]])),flush=True)
    return dict(tag=i,co=co,temp=temp,VDD=v,**r)
if __name__=='__main__':
    cb=[T0,replace(T0,restore=.8),replace(T0,fb=0),replace(T0,refw=64,outw=1.6,side=76),replace(T0,refw=72,outw=2.4,side=87)]
    cases=[(i,t,co,tmp,v)for co,tmp,v in [('tt',27,1.8),('ff',70,1.89),('ss',-20,1.8),('fs',70,1.89),('sf',-20,1.8)]for i,t in enumerate(cb)]
    write('timer_trial.csv',pool(start_trial,cases,1))

