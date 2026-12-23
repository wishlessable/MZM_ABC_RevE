"""Evaluate a separate compensated core divider. Only three resistor lengths differ from specu.S.
Keep labels and subcircuits for A and B distinct in Qucs-S.
"""
from core_verify import *
from stressu import repet
import staticu,stressu,gridu,ic_edges
SB=replace(S,tc=1658.5,gc=5342.2,fc=440.7)
def paired(job):
    group,row=job;co=row['corner'];temp=int(row['temp_C']);seed=int(row['seed']) or None
    st=float(row['core_step_mV'])*.001
    b=probe(SB,co,temp,seed,st)
    a=dict(group=group,**b,a_rise_V=float(row['rise']),a_fall_V=float(row['fall']))
    a['rise_change_mV']=1e3*(a['rise']-a['a_rise_V'])
    a['fall_change_mV']=1e3*(a['fall']-a['a_fall_V'])
    return a
def warm():
    # Only the shot definitions are shared with A. Cache the independent B sweep
    # before joining to new A data. No archived measurements serve as inputs.
    assert candidate()==SB
    for kind in ('corners','local','tails'):
        q=[x for x in staticu.experiments(kind) if x[2]==1.8]
        for i,(co,t,_,seed,step) in enumerate(q,1):
            r=probe(SB,co,t,seed,step)
            if i%10==0 or i==len(q):print(kind,i,'of',len(q),flush=True)
def tests(which):
    inputs=[]
    for name in which:
        if name=='corners':
            r=[x for x in read('dc_corners.csv')if x['VDD_held']=='1.8']
            assert len(r)==25
        elif name in ('local','tails'):
            r=read('dc_'+name+'.csv')
            assert len(r)==256,(name,len(r))
        else:raise KeyError(name)
        inputs.extend((name,x)for x in r)
    return inputs
def stat(which):
    a=execute(paired,tests(which),'divider_'+which[0],1,10)
    print(which,'max rise',max(x['rise']for x in a),'min fall',min(x['fall']for x in a),'min hyst',min(x['hyst_mV']for x in a),flush=True)
def ripple():
    original=stressu.bench
    def tuned(*args,**kw):
        return original(*args,**kw,d=SB)
    stressu.bench=tuned
    try:execute(repet,list(itertools.product(CO,TC,['core','heat'])),'divider_ripple',1,5)
    finally:stressu.bench=original
def actual(x):
    co,t,r,v,h,seed,dt=x
    with BUILDLOCK:
        addtimer(IC)
        s='Two-rail qualification check, compensated divider\n'+PDK.format(co=co,temp=t)+net(['IcWait'],bool(seed))+assembly(SB,bool(seed),False)
    s+='XStart vdd pgd waitn go IcWait\nCload go 0 180f\n.options trtol=1 reltol=1e-4 abstol=1e-10\n'
    s+=ramps(v,h,r)
    d=observe(s,r+1100,dt,seed)
    y=lambda k:edge(d['t'],d[k],v/2)
    u=y('oc');p=y('pgd');g=y('go')
    ok=len(p)==len(g)==1 and g[0]-r>=100 and min(d['go'][-10:])>.8*v
    return dict(corner=co,temp_C=t,VDD=v,VH=h,seed=seed or 0,ramp_us=r,n_oc=len(u),n_pg=len(p),n_go=len(g),
                release_V=np.interp(u[-1],d['t'],d['vdd']) if len(u)else None,delay_us=g[0]-r if len(g)else None,passed=bool(ok))
def trial():
    assert candidate()==SB
    jobs=[(co,t,r,v,h,None,'1u')for co,t,r,(v,h) in itertools.product(CO,TC,(100,1000),[(1.782,3.3),(1.8,3.3),(1.89,3.2)])]
    jobs+=[('ff',-20,100,v,3.3,41802,'.4u')for v in (1.775,1.780,1.782,1.8)]
    a=execute(actual,jobs,'divider_start',1,10)
    print('cold seed',a[-4:],flush=True)
if __name__=='__main__':
    for k in sys.argv[1:]:
        if k=='warm':warm()
        elif k=='ripple':ripple()
        elif k=='startup':trial()
        else:stat([k])

