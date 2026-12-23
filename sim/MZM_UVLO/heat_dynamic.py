"""Close the feedback and use on-chip timing. These sweeps exercise option C without a control override.
No extra PG stimulus, heater-enable override or ideal delay.
"""
from heater_trim import *
from heater_start import robust
import slowgrid
def monitor(job):
    r=robust(job)
    r['started_3135']=bool(r['pg_3135'] and r['passed'])
    return r
def jobs_ord():
    # Same physical order and seed as A, followed by PVT and both arrival directions.
    for seed in (41798,41813,*[n for n in range(41756,41820) if n not in (41798,41813)]):
        yield ('C','ff',-20,1.89,seed,'core_first')
    for co,t,v,o in itertools.product(CO,TC,(1.782,1.8,1.89),('core_first','both','heater_first')):
        yield ('C',co,t,v,None,o)
    for v,o in itertools.product((1.782,1.80,1.89),('core_first','both','heater_first')):
        yield ('C','ff',-20,v,41813,o)
def bench(job):
    co,t,v,h,r,off,area,se,cap=job
    z=ic_edges.nethead(co,t,se,area)
    assert z.count(pieces(S,bool(se)))==1
    z=z.replace(pieces(S,bool(se)),pieces(SC,bool(se)))
    if cap>1:
        a=round(IC.side*math.sqrt(area),3)
        z+=f'XExtra waitn 0 mimcap_2p0_sin_3ds lt={a:g}u wt={a:g}u mf=9\n'
        if cap>2:
            c=round((cap-2)**.5*a,3)
            z+=f'XExtra2 waitn 0 mimcap_2p0_sin_3ds lt={c:g}u wt={c:g}u mf=9\n'
    hv,hh=max(0,-off),max(0,off)
    dd=pw([(0,0)]+([(hv,0)]if hv else [])+[(hv+r,v)])
    hd=pw([(0,0)]+([(hh,0)]if hh else [])+[(hh+r,h)])
    settled=r+abs(off)
    z+='Vdd vdd 0 '+dd+'\nVhh vh 0 '+hd+'\n'
    q=observe(z,settled+(1300 if cap==1 else 2500),'1.55u',se)
    tm=q['t'];rise=lambda k:edge(tm,q[k],v/2)
    p=rise('pgd');g=rise('go');pn=edge(tm,q['pgd'],v/2,False);gn=edge(tm,q['go'],v/2,False)
    correct=len(p)==len(g)==1 and not len(gn) and not len(pn) and min(q['go'][-10:])>.90*v
    go=g[0] if len(g)else np.nan
    return dict(co=co,temp_C=t,VDD=v,VH=h,ramp_us=r,heater_late_us=off,settled_us=settled,
            area=area,seed=se or 0,mim_count=cap,n_pg=len(p),n_go=len(g),min_wait_us=go-settled,
            pg_us=p[0] if len(p)else None,go_us=go,gap_to_core_us=go-(hv+r),correct_transition=bool(correct),
            passed=bool(correct and go-settled>=100))
def runs(key):
    if key=='pre':
        return [('ff',70,1.89,h,r,0,.9,73634 if h==3.3 else None,cap)
           for r,cap in [(5000,2),(1000,1),(5000,1)]for h in [3.3,3.135]]+[('tt',70,1.8,3.135,100,0,1,None,1)]
    if key=='orders':return list(jobs_ord())
    if key=='normal':
        return [(co,t,v,h,r,0,1,None,1)for co,t,v,h,r in itertools.product(CO,TC,(1.782,1.80,1.89),(3.135,3.30),(100,1000))]
    if key=='arrival':
        return [(co,t,v,3.135,1000,off,1,None,1)for co,t,v,off in itertools.product(CO,TC,(1.782,1.89),(-300,300))]
    if key=='slow':
        return [(co,t,v,h,5000,0,.90,None,2)for co,t,v,h in itertools.product(CO,TC,(1.782,1.89),(3.135,3.3))]+[('ff',70,1.89,3.3,5000,0,.90,m,2)for m in range(73601,73665)]
    if key=='local':
        return [(co,t,v,h,1000,0,k,m,1)for co,t,v,h,k in [('ff',70,1.89,3.30,.90),('ff',-20,1.89,3.135,1),('ff',-20,1.782,3.135,1)] for m in range(73601,73665)]
    raise KeyError(key)
if __name__=='__main__':
    for key in sys.argv[1:]:
        fn=monitor if key=='orders'else bench
        rows=execute(fn,runs(key),'heatC_'+('mc' if key=='local' else key),1,1 if key=='pre'else 8)
        if key=='orders':print('3.135 V passes',sum(y['started_3135']for y in rows),'of',len(rows),flush=True)
        else:print('minimum',min(y['min_wait_us'] for y in rows),'failures',sum(not y['passed']for y in rows),flush=True)
