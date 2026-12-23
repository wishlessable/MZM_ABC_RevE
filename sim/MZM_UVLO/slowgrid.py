"""Optional second on-chip MIM for supplies with a monotonic rise up to 5 ms.
Each cap has the same geometry and the same full corner+extra area deviation.
"""
from ic_edges import *
def add_ramp(co,temp,seed=None,k=1):
    z=nethead(co,temp,seed,k)
    side=round(IC.side*math.sqrt(k),3)
    return z+f'XExtra waitn 0 mimcap_2p0_sin_3ds lt={side:g}u wt={side:g}u mf=9\n'
def extended(z):
    co,temp,v,k,seed,kind=z
    dt=5000
    s=add_ramp(co,temp,seed,k)
    active=kind=='dips'
    if active:
        s+='Vdd vdd 0 PWL(0 0 100u 1.8 1800u 1.8 1800.05u 1.71 1800.15u 1.71 1800.2u 1.8)\nVhh vh 0 PWL(0 0 100u 3.3 3600u 3.3 3600.05u 2.8 3600.25u 2.8 3600.30u 3.3)\n'
        from active_pulse import grid
        s+='Vsteps unused 0 PWL(0 0\n'+grid(1800,630)+grid(3600,730)+'+ )\n'
        times=[100,1800.2,3600.3];stop=5300
    else:
        s+=ramps(v=v,r=dt)
        times=[dt];stop=dt+2000
    q=observe(s,stop,'1.5u',seed)
    t=q['t']
    rise=lambda n:edge(t,q[n],v/2)
    p=rise('pgd');g=rise('go')
    pf=edge(t,q['pgd'],v/2,False);gf=edge(t,q['go'],v/2,False)
    ok=len(p)==len(g)==len(times) and len(pf)==len(gf)==len(times)-1
    wait=min(g-times)if ok else None
    block=max(np.interp(pf+1,t,q['waitn']))if active and ok else 0.
    return dict(corner=co,temp_C=temp,VDD=v,VH=3.3,mim_ratio=k,seed=seed or 0,mode=kind,
          rise_us=100 if active else dt,n_pg=len(p),n_go=len(g),n_stop=len(gf),go1_us=g[0]if len(g)else None,
          min_wait_us=wait,max_pg_go_us=max(g-p)if ok else None,residual_at_1us_V=block if active else '',
          passed=bool(ok and wait>=100 and block<.01 and q['go'][-1]>.9*v))
def design():
    yield ('ff',70,1.89,.9,73634,'fastest_check')
    for co,temp,v,k in itertools.product(CO,TC,[1.89,1.8],[.9,1,1.1]):yield (co,temp,v,k,None,'pvt')
    for co,temp in itertools.product(CO,TC):yield (co,temp,1.8,1.1,None,'dips')
    for seed in range(73601,73665):
        if seed!=73634:yield ('ff',70,1.89,.9,seed,'fast_mc')
if __name__=='__main__':
    gridcase=list(design())
    print(extended(gridcase[0]),flush=True)
    res=execute(extended,gridcase,'ic_extended',1,8)
    for group in ('pvt','dips','fast'):
        a=[v for v in res if v['mode'].startswith(group)]
        print(group,len(a),sum(v['passed'] for v in a),min(v['min_wait_us']for v in a),max(v['max_pg_go_us']for v in a),flush=True)

