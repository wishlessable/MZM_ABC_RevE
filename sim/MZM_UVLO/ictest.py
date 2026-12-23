"""On-chip timer regression. Only the new monitor and delay components are enabled for local mismatch."""
from timeru import *
IC=Timer(refw=80,refl=8,outw=1.6,outl=8,rb=2350,side=27.87,dr=5,dl=.6,fb=.8,fl=2.4,biasgate=True,restore=1.2)
addtimer(IC)
def examine(z):
    co,t,v,r,offset,k,seed,pulse,step=z
    geom=replace(IC,side=round(IC.side*math.sqrt(k),3)) if k!=1 else IC
    q=timing(geom,co,t,v,r=r,seed=seed,offset=offset,step=step,pulse=pulse)
    a=check_t(q)
    tm=q['t']*1e6
    ev=lambda y,rise:edge(tm,q[y],.5*v,rise)
    pg=ev('pgd',True);off=ev('pgd',False);go=ev('go',True);disable=ev('go',False)
    mat=[100,1220,2325] if pulse else [r+offset]
    passed=len(go)==len(pg)==len(mat)==a['go_internal'] and len(off)==len(disable)==(len(mat)-1)
    earliest=min(go-mat) if passed else None
    latest=max(go-pg) if passed else None
    er=max((disable-off)*1000) if pulse and passed else None
    r0=max(np.interp(1180,tm,q['waitn']),np.interp(2280,tm,q['waitn'])) if pulse else 0
    passed=passed and earliest>100 and latest<975 and r0<.05 and q['go'][-1]>.9*v
    return dict(co=co,temp_C=t,VDD=v,ramp_us=r,heater_late_us=offset,mim_area_ratio=k,seed=seed or 0,two_dips=pulse,maxstep=step,
                **a,earliest_from_settled_us=earliest,latest_pg_go_us=latest,max_disable_ns=er,reset_cap_V=r0,passed=bool(passed))
def runs(kind):
    if kind=='pvt':
        return [(co,t,v,r,0,1,None,False,'1u') for co,t,v,r in itertools.product(CO,TC,(1.8,1.89),(25,100,1000))]+[(co,t,1.8,100,300,1,None,False,'1u') for co,t in itertools.product(CO,TC)]
    if kind=='dips':return [(co,t,1.8,100,0,1,None,True,'1u') for co,t in itertools.product(CO,TC)]
    if kind=='mim':return [(co,t,v,1000,0,k,None,False,'1u') for co,t,v,k in itertools.product(CO,TC,(1.8,1.89),(.9,1.1))]
    if kind=='mc':return [(co,t,v,1000,0,k,seed,False,'1u') for co,t,v,k in [('ff',70,1.89,.9),('ss',-20,1.8,1.1),('tt',27,1.8,1)] for seed in range(73601,73665)]
    if kind=='check':return [(co,t,v,r,0,1,None,False,step) for co,t,v,r in [('tt',70,1.8,100),('tt',27,1.8,100),('ff',70,1.89,1000),('ss',-20,1.8,1000)] for step in ['1.2u','0.3u','0.08u']]
    raise KeyError(kind)
def cmim():
    rows=[]
    for co,t in itertools.product(('tt','ff','ss'),TC):
        s='MIM nominal capacitance\n'+PDK.format(co=co,temp=t)
        s+=f'Vp p 0 DC 0.9 AC 1\nXtimer p 0 mimcap_2p0_sin_3ds lt={IC.side:g}u wt={IC.side:g}u mf=9\n'
        s+=dc('ac lin 1 1k 1k','imag(i(vp))')
        f,i=run(s)[0,[0,-1]]
        C=-i/(2*math.pi*f)*1e12
        assert 5<C<30
        rows.append(dict(corner=co,temp_C=t,side_um=IC.side,n_parallel=9,bias_V=.9,frequency_Hz=f,C_pF=C))
    print('Capacitance',min(r['C_pF'] for r in rows),max(r['C_pF'] for r in rows));write('ic_cap.csv',rows)
if __name__=='__main__':
    for kind in sys.argv[1:]:
        if kind=='cap':cmim();continue
        rows=execute(examine,runs(kind),'ic_'+kind,1,10)
        y=[x for x in rows if x['passed']]
        for k in ('earliest_from_settled_us','latest_pg_go_us','timer_idle_uW'):
            print(k,min(x[k] for x in y),max(x[k] for x in y),flush=True)

