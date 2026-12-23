"""IC limit searches, explicitly including conditions expected to violate start/wait assumptions.
No simulated timer output is directly forced. Only VDD and VH are independent.
"""
from ictest import *
def nethead(co,temp,seed=None,k=1):
    with BUILDLOCK:
        addtimer(replace(IC,side=round(IC.side*math.sqrt(k),3)))
        s='Supply extremes for MZM timer\n'+PDK.format(co=co,temp=temp)+net(['IcWait'],bool(seed))+assembly(S,bool(seed),False)
    s+='XStart vdd pgd waitn go IcWait\nCload go 0 180f\n.options trtol=1 reltol=1e-4 abstol=1e-10\n'
    return s
def observe(s,stop,step='1u',seed=None,cache=True):
    vec=PROBE+['xguard.th','xguard.ea']
    s+=ctrl(u(stop),step,' '.join('v('+k+')'for k in vec),seed)
    y=simulate(s,'limit',['t']+vec,cache)
    assert abs(y['t'][-1]*1e6-stop)<1e-6
    y['t']=y['t']*1e6
    return y
def fall(point):
    co,temp,v,dt=point
    at=900
    src=f'Vdd vdd 0 {pw([(0,0),(100,v),(at,v),(at+dt,0)])}\nVhh vh 0 PWL(0 0 100u 3.3)\n'
    # An unconnected alternating source sets fine time points near the 1.7V boundary.
    spacing=min(.01,dt/400)
    grid=np.arange(at-.01,at+dt*(1-1.68/v)+.03,spacing)
    src+='Vstep unattached 0 PWL(0 0\n'+''.join(f'+ {t:.9f}u {i%2}\n'for i,t in enumerate(grid))+'+ )\n'
    q=observe(nethead(co,temp)+src,at+dt+10,cache=False)
    t=q['t'];vd=q['vdd'];limit=at+dt*(1-1.7/v)
    ix=(t>=820)&(t<at)
    assert np.min(q['go'][ix])>.95*v
    row=dict(corner=co,temp_C=temp,start_V=v,fall_us=dt,slew_V_us=v/dt,t_1p7_us=limit-at,fine_ns=spacing*1e3)
    for k in ['oc','pgd','go']:
        # A collapsing logic high tracks VDD. Check for an actively reset signal, relative to the actual rail.
        cross=edge(t,q[k]-.3*vd,0,False)
        c=cross[(cross>=at)&(cross<=at+.55*dt)]
        row[k+'_VDD_at_low']=np.interp(c[0],t,vd)if len(c) else None
        row[k+'_to_low_us']=c[0]-at if len(c) else None
        row[k+'_at_1p7_V']=np.interp(limit,t,q[k])
        row[k+'_low_by_min']=bool(len(c) and c[0]<=limit and row[k+'_at_1p7_V']<.51)
    return row
def long(point):
    co,temp,v,dt,case,seed,k=point
    v0=300 if case=='core_late' else 0
    h0=300 if case=='vh_late' else 0
    vh=3.20 if case in ('core_late','vh_late','vmin') else 3.30
    ht=100 if v0 else dt
    vt=100 if h0 else dt
    dd=pw([(0,0)]+([(v0,0)]if v0 else [])+[(v0+vt,v)])
    hh=pw([(0,0)]+([(h0,0)]if h0 else [])+[(h0+ht,vh)])
    settled=max(v0+vt,h0+ht)
    src='Vdd vdd 0 '+dd+'\nVhh vh 0 '+hh+'\n'
    q=observe(nethead(co,temp,seed,k)+src,settled+1000,'1.6u',seed)
    t=q['t'];g=edge(t,q['go'],v/2);p=edge(t,q['pgd'],v/2)
    delay=g[0]-settled if len(g)==1 else None
    return dict(corner=co,temp_C=temp,mode=case,VDD=v,VH=vh,seed=seed or 0,area=k,core_delay_us=v0,vh_delay_us=h0,
       core_ramp_us=vt,heat_ramp_us=ht,both_settled_us=settled,pg_count=len(p),go_count=len(g),
       pg_us=p[0] if len(p)else None,go_us=g[0] if len(g)else None,
       delay_to_core_us=g[0]-(v0+vt) if len(g)==1 else None,delay_to_both_us=delay,
       ok_both=bool(len(p)==1 and delay is not None and delay>=100 and q['go'][-1]>.95*v),
       ok_core=bool(len(p)==1 and delay is not None and g[0]-v0-vt>=100 and q['go'][-1]>.95*v))
def sweepgrid(key):
    if key=='drop':return fall,list(itertools.product(CO,TC,(1.80,1.89),(.1,1,2,3,4,5,7.5,10,25,100)))
    if key=='arrival':
        return long,[(co,t,v,dt,mode,None,1)for co,t,v,dt,mode in itertools.product(CO,TC,(1.80,1.89),(100,1000),('core_late','vh_late'))]
    if key=='slow':
        return long,[(co,t,v,dt,'sync',se,k)for co,t,v,se,k in [('ff',70,1.89,73634,.9),('ff',70,1.89,None,1),('tt',27,1.8,None,1),('tt',27,1.89,None,1)] for dt in (1000,1500,2000,2500,3000,4000,5000,10000)]
    raise KeyError(key)
if __name__=='__main__':
    for key in sys.argv[1:]:
        fn,jobs=sweepgrid(key)
        out=execute(fn,jobs,'ic_'+key,1,10)
        if fn==long:
            print(key,'meet both, meet core, total',sum(r['ok_both'] for r in out),sum(r['ok_core']for r in out),len(out),flush=True)
        else:
            for dt in sorted(set(x['fall_us']for x in out)):
                r=[q for q in out if q['fall_us']==dt]
                print('fall',dt,'us GO cleared',sum(q['go_low_by_min']for q in r),'of',len(r),flush=True)

