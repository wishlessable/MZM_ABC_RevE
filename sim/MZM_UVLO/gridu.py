"""Closed-loop supply detection and startup at the real BtStart gate, with no injected power-good."""
from integrate import *
def simulate(s,label,cols,cache=True):
    fp=D/'records'/(label+'_'+digest(s)[:16]+'.npz')
    if cache and fp.is_file():
        with np.load(fp) as z:a=z['data']
    else:
        a=run(s,timeout=1000,stats={})
        if cache:np.savez_compressed(fp,data=a)
    assert a.shape[1]==len(cols) and np.all(np.diff(a[:,0])>=0)
    return dict(zip(cols,a.T))
def system(d=S,co='tt',temp=27,cap=CAP,seed=None,mcg=False):
    s='Dual supervisor with the boot sequencer input and delay capacitor\n'+PDK.format(co=co,temp=temp)
    s+=bt.net(['BtStart'],bool(mcg))+assembly(d,bool(seed),False)
    s+='XStart vdd pgd waitn go BtStart\nCdelay waitn 0 %gp\nCload go 0 180f\n'%cap
    s+='.options trtol=1 reltol=5e-5 abstol=1e-10\n'
    return s
PROBE='vdd vh oc oh pgd waitn go xguard.xboth.slow'.split()
def bench(src,stop,step='.5u',vars_=PROBE,seed=None,label='start',cache=True,**kw):
    vec=' '.join('v('+p+')' for p in vars_)+' i(vuvc) i(vuvh)'
    s=system(seed=seed,**kw)+src+ctrl(stop,step,vec,seed)
    w=simulate(s,label,['t']+vars_+['iuvc','iuvh'],cache)
    assert abs(w['t'][-1]-secs(stop))<1e-11
    return w
def ramp_case(x):
    co,t,v,r,cap,h,dc,dh=x
    dd=pw([(0,0)]+([(dc,0)] if dc else [])+[(dc+r,v)])
    hh=pw([(0,0)]+([(dh,0)] if dh else [])+[(dh+r,h)])
    src=f'Vdd vdd 0 {dd}\nVHH vh 0 {hh}\n'
    stable=r+max(dc,dh)
    y=bench(src,u(stable+560),'1.5u',co=co,temp=t,cap=cap,label='ramp')
    a=y['t']*1e6
    e=lambda k:edge(a,y[k],v*.5)
    pg=e('pgd');go=e('go');okc=e('oc');okh=e('oh')
    row=dict(corner=co,temp_C=t,VDD=v,VHH=h,ramp_us=r,C_pF=cap,core_late_us=dc,heat_late_us=dh,pg_count=len(pg),go_count=len(go),
        pg_us=pg[0] if len(pg) else None,go_us=go[0] if len(go) else None,stable_us=stable,from_core_settled_us=go[0]-r-dc if len(go) else None,
        from_both_settled_us=go[0]-stable if len(go) else None,pg_go_us=go[0]-pg[-1] if len(go) and len(pg) else None,
        core_trip_V=np.interp(okc[-1],a,y['vdd']) if len(okc) else None,heater_trip_V=np.interp(okh[-1],a,y['vh']) if len(okh) else None,
        pg_after_raw_us=pg[-1]-max(okc[-1],okh[-1]) if len(pg)*len(okc)*len(okh) else None,
        pg_VDD=np.interp(pg[0],a,y['vdd']) if len(pg) else None,
        power_uW=(y['iuvc'][-1]*v+y['iuvh'][-1]*h)*1e6)
    row['passed']=bool(len(pg)==len(go)==1 and y['go'][-1]>.9*v and row['from_core_settled_us']>=100 and row['pg_go_us']>100 and row['pg_VDD']>=1.7)
    return row
def design_grid():
    # Run the worst case first. Include the old 330 pF at its -20% endpoint.
    cases=[(co,t,v,r,cap,3.3,0,0) for r in (1000,100,25) for cap in (264,376,470,564) for co in ('ff','fs','sf','tt','ss') for t in (70,-20,27) for v in (1.89,1.8)]
    cases+=[(co,t,1.8,100,470,h,dc,dh) for co in CO for t in TC for h in (3.2,3.3) for dc,dh in [(300,0),(0,300)]]
    return cases
def execute(f,todo,name,n=3,interval=20):
    lines=[];t0=time.monotonic()
    with ThreadPoolExecutor(n) as exe:
        for x,g in zip(todo,exe.map(f,todo)):
            lines.append(g)
            if len(lines)%interval==0 or len(lines)==len(todo):
                print(name,len(lines),'of',len(todo),'failed',sum('passed' in y and not y['passed'] for y in lines),round(time.monotonic()-t0,1),'s',flush=True)
                write(name+'.csv',lines)
    return lines
if __name__=='__main__':
    todo=design_grid()
    execute(ramp_case,todo,'ramp_grid',int(sys.argv[1]) if len(sys.argv)>1 else 3,15)

