"""Experimental C2, an option C detector with a revised stop switch and foot capacitance.
Grid definitions are shared with heat_dynamic. Designs C and C2 have separate source hashes.
"""
import heat_dynamic as h
from heat_dynamic import *
import active_pulse
WSTOP=.40
SIDE=5.
def update_timer(z,scale=1.):
    pat=r'(?m)^([MX]Stop foot gob 0 0 (?:nch|nch_mac) W=)2U L=0.6U'
    z,n=re.subn(pat,lambda m:m[1]+f'{WSTOP:g}U L=0.6U',z)
    assert n==1 and z.count('.ends IcWait')==1
    size=round(SIDE*math.sqrt(scale),3)
    assert 4<=size<=30
    return z.replace('.ends IcWait',f'XBucket foot 0 mimcap_2p0_sin_3ds lt={size:g}u wt={size:g}u mf=1\n.ends IcWait')
def network(co,t,variant,seed=None):
    s=ic_edges.nethead(co,t,seed,1)
    assert s.count(pieces(S,bool(seed)))==1
    s=s.replace(pieces(S,bool(seed)),pieces(SC,bool(seed)))
    return update_timer(s)if variant=='C2'else s
def matched(job):
    # Single-worker process. Restore nethead immediately to protect other tests.
    original=h.ic_edges.nethead
    try:
        h.ic_edges.nethead=lambda co,t,se,area:update_timer(original(co,t,se,area),area)
        m=h.bench(job)
        return dict(design='C2',**m)
    finally:h.ic_edges.nethead=original
def waveform(typ,co,t,V,H,wave_d,wave_h,stop,extra='',step='.65u'):
    f=network(co,t,typ)
    z=f+'Vdd vdd 0 '+pw(wave_d)+'\nVhh vh 0 '+pw(wave_h)+'\n'+extra
    return observe(z,stop,step)
def ripple(job):
    typ,co,t,rail=job
    # Approach a common central band from low, high, low. 250 kHz triangle.
    v=1.80;vh=3.135
    if rail=='core':lo,u,e,hi=1.71,1.750,.005,v
    else:lo,u,e,hi=2.80,3.000,.025,vh
    a=[(0,0),(100,lo),(130,u)]
    for j in (150,1340,2390):
        if j==1340:a.extend([(300,hi),(1270,hi),(1320,u)])
        if j==2390:a.extend([(1530,lo),(2330,lo),(2370,u)])
        a.extend((j+2*i,u-e if i%2==0 else u+e)for i in range(50))
    a.extend([(2550,hi),(3550,hi)])
    q=waveform(typ,co,t,v,vh,a if rail=='core'else [(0,0),(100,v)],a if rail=='heat'else[(0,0),(100,vh)],3550)
    tm=q['t'];rise=lambda k,p=True:edge(tm,q[k],.9,p)
    on=rise('pgd');off=rise('pgd',False);go=rise('go');down=rise('go',False)
    p0,one,p1=[q['pgd'][(tm>=j)&(tm<=j+98)]for j in (150,1340,2390)]
    good=len(on)==len(go)==2 and len(off)==len(down)==1 and max(p0)<.18 and min(one)>1.62 and max(p1)<.18
    return dict(design=typ,co=co,temp_C=t,rail=rail,center_V=u,pp_mV=e*2000,n_pgu=len(on),n_pgd=len(off),n_gou=len(go),n_god=len(down),
        before_max=max(p0),during_min=min(one),after_max=max(p1),passed=bool(good))
def dips(job):
    typ,co,t,hv=job
    a=[(0,0),(100,1.71),(1000,1.71),(1010,1.8),(1070,1.8),(1080,1.71),(1300,1.71),(1310,1.8),
       (2300,1.8),(2300.05,1.71),(2300.15,1.71),(2300.2,1.8)]
    b=[(0,0),(100,hv),(3400,hv),(3400.05,2.8),(3400.25,2.8),(3400.3,hv)]
    grid='Vmesh isolated 0 PWL(0 0\n'+''.join(f'+ {base+(j-10)*.001:.4f}u {1-j%2}\n' for base in (2300,3400) for j in range(380))+'+ )\n'
    q=waveform(typ,co,t,1.8,hv,a,b,4500,grid)
    tm=q['t'];ev=lambda k,p=True:edge(tm,q[k],.9,p)
    p,n,g,d=ev('pgd'),ev('pgd',False),ev('go'),ev('go',False)
    good=(len(p),len(n),len(g),len(d))==(4,3,3,2)
    w=min(g-[1310,2300.2,3400.3])if good else None
    volt=max(q['go'][tm<1300])
    rst=max(np.interp(n+.95,tm,q['waitn']))*1e3 if good else None
    verify=[2300,3400]
    def count(k,at):return int(np.sum((k>at-.05)&(k<at+10)))
    assert max(q['go'][tm<1300])<.1
    assert min(np.interp([2250,3350,4440],tm,q['go']))>1.62
    core,heat=[count(d,at)for at in verify]
    cp,hp=[count(n,at)for at in verify]
    return dict(design=typ,co=co,temp_C=t,VH=hv,core_clear=core,heat_clear=heat,core_pg_clear=cp,heat_pg_clear=hp,n_pg=len(p),n_pg_off=len(n),n_go=len(g),n_go_off=len(d),
        first_block_max=volt,reset_mV=rst,min_wait_us=w,core_pg_low_us=p[2]-n[1]if good else None,
        heater_pg_low_us=p[3]-n[2]if good else None,passed=bool(good and w>=100 and volt<.1 and rst<10))
def plateau(job):
    typ,co,t,x=job
    # Staged upper rail. Only evaluate final-settling wait as a test assumption,
    # not as a model of EEPROM memory retention or an arbitrary regulator.
    v=1.89;vh=3.135
    a=[(0,0),(100,x),(1600,x),(1700,v),(2900,v)]
    q=waveform(typ,co,t,v,vh,a,[(0,0),(100,vh)],2900)
    tm=q['t']
    p=edge(tm,q['pgd'],v/2);g=edge(tm,q['go'],v/2)
    assert len(g)==len(p)==1
    early=g[0]<1600
    return dict(design=typ,co=co,temp_C=t,plateau_V=x,plateau_us=1500,final_V=v,settled_us=1700,go_us=g[0],pg_us=p[0],
        before_final_rise=bool(early),delay_after_final_us=g[0]-1700,passed=bool(g[0]>=1800))
def jobs(key):
    if key=='plateau':return plateau,list(itertools.product(('C','C2'),CO,TC,(1.71,1.80)))
    if key=='dips':return dips,list(itertools.product(('C','C2'),CO,TC,(3.135,3.30)))
    if key=='ripple':return ripple,list(itertools.product(('C','C2'),CO,TC,('core','heat')))
    return matched,h.runs(key)
def simulate_group(keys):
    for key in keys:
        fn,todo=jobs(key)
        a=execute(fn,todo,'c2_'+('mc' if key=='local' else key),1,5)
        print(key,'n',len(a),'conditions not met',sum(not x['passed']for x in a),'min delay',min((x['min_wait_us']for x in a if x.get('min_wait_us')is not None),default=None),flush=True)
if __name__=='__main__':simulate_group(sys.argv[1:])

