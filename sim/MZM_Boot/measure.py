"""Measure actual bus pins and interlock signals. Time is always in seconds on disk."""
from attach_loop import *
from cells import ring,delay
def data_file(path):
    with np.load(path) as z:return dict(zip(z['names'],z['wave'].T))
def bits(vals,v):
    return sum(int(a>v/2)<<(len(vals)-1-i) for i,a in enumerate(vals))
def frames(d,v,rail_events=None):
    t=d['time_s']
    cs=edge(t,d['csb'],v/2,False)
    off=edge(t,d['csb'],v/2)
    up=edge(t,d['sck'],v/2);dn=edge(t,d['sck'],v/2,False)
    for a in cs:
        ends=off[off>a]
        b=ends[0] if len(ends) else t[-1]
        u=up[(up>a)&(up<b)];fall=dn[(dn>a)&(dn<b)]
        # A fixed absolute threshold is crossed on power-down even when CSB follows VDD.
        # Exclude only verified rail tracking with inactive clock, ACK and PG. Never drop a
        # short or empty selection at operating voltage, nor a selection that includes clocks.
        if np.interp(a,t,d['vdd'])<.75*v:
            when=(t>=a)&(t<=b)
            assert when.any() and len(u)==0 and len(fall)==0 and b<t[-1]
            residual=max(abs(d['csb'][when]-d['vdd'][when]))
            assert max(d['vdd'][when])<.75*v and residual<.01*v
            assert max(abs(d['sck'][when]))<.05*v and max(abs(d['pgd'][when]))<.05*v
            assert max(abs(d['ack'][when]))<.05
            if 'valid' in d:assert max(abs(d['valid'][when]))<.05*v
            if rail_events is not None:
                rail_events.append(dict(t_fall_ms=a*1000,t_rise_ms=b*1000,clk_edges=0,max_csb_tracking_error_mV=1000*residual,
                                        max_sck_mV=max(abs(d['sck'][when]))*1000,max_ack=max(abs(d['ack'][when]))))
            continue
        cm=bits(np.interp(u[:16],t,d['si']),v);im=bits(np.interp(u[16:],t,d['so']),v)
        yield a,b,u,fall,cm,im
def check_bus(c,d,idx=0):
    v=c.v;t=d['time_s']
    z=list(frames(d,v));assert len(z)>idx,'No selected SPI frame'
    a,b,u,fall,cm,im=z[idx]
    assert len(u)==len(fall)==40 and cm==0x300,('SPI framing',len(u),len(fall),hex(cm))
    assert np.all(fall>u) and np.all(u[1:]>fall[:-1])
    prefix='xboot.'+('' if c.mode=='master' else 'xmaster.')
    during=lambda a_:a_[(a_>a)&(a_<b+70e-9)]
    falls=[during(edge(t,d[prefix+y],v/2,False)) for y in ('clk','q0','q1','q2','q3','q4','q5')]
    assert [len(q) for q in falls]==[41,20,10,5,2,1,0],('counter',list(map(len,falls)))
    gaps=[q-p[1::2] for p,q in zip(falls[:-1],falls[1:]) if len(q)]
    assert min(map(np.min,gaps))>-1e-11 and max(map(np.max,gaps))<12e-9,'ripple count skips'
    imok=c.seq!='noimage' and not ((c.seq=='failreboot' and idx==1) or (c.seq=='retry' and idx==0))
    expected=int.from_bytes(c.img(),'big') if imok else 0
    assert im==expected,('SPI data',hex(im),hex(expected))
    cs_start=edge(t,d['csb'],.3*v,False);cs_end=edge(t,d['csb'],.3*v)
    a=cs_start[np.argmin(abs(cs_start-a))]
    b=cs_end[np.argmin(abs(cs_end-b))]
    def sliced(k,frac,r):return during(edge(t,d[k],v*frac,r))
    lo=sliced('sck',.3,True);hi=sliced('sck',.7,True)
    fallhi=sliced('sck',.7,False);falllo=sliced('sck',.3,False)
    assert [len(a_) for a_ in (lo,hi,fallhi,falllo)]==[40]*4,'runt SCK'
    si_e=np.sort(np.concatenate([sliced('si',p,r) for p in (.3,.7) for r in (0,1)]))
    timing=lambda e,i,j:np.array([(0 if i==1 else 1)]) if not len(e) else e
    assert len(si_e)==4,('SI glitches',len(si_e))
    su,hold=[],[]
    for l,h in zip(lo[:16],hi[:16]):
        su.append(l-max([a]+[j for j in si_e if j<l]));hold.append(min([b]+[j for j in si_e if j>h])-h)
    vs=np.interp(u[16:],t,d['so'])
    input_noise=min(np.maximum(.3*v-vs,vs-.7*v))
    before=falllo[15:39]
    sample=lo[16:]
    # First/last non-valid point in each SO aperture. If SO has not changed, reference the previous fall.
    so=d['so']
    setup=[]
    for i,(left,right) in enumerate(zip(before,sample)):
        ids=np.flatnonzero((t>=left)&(t<right))
        err=(so[ids]<.7*v) if vs[i]>v/2 else (so[ids]>.3*v)
        setup.append(right-(t[min(ids[err][-1]+1,len(t)-1)] if err.any() else left))
    pg=edge(t,d['pgd'],.5*v)
    pgat=pg[pg<a][-1]
    from_last=c.seq=='reboot' and idx==1
    start=.6711 if from_last else (pgat-10.05e-6-c.rise*1e-6 if idx else 0.)
    supply_stable=.6712 if from_last else (c.rise*1e-6 if not idx else pgat)
    after=(t>=supply_stable)&(t<a)
    scale=d['vdd'][after]
    cssafe=np.min(d['csb'][after]/scale) if len(scale) else 0
    done=during(edge(t,d['done'],v/2))
    assert len(done)==1,('bad done transitions',len(done))
    row=dict(clock_count=len(u),header=f'{cm:04X}',readback=f'{im:06X}',first_cs_us=a*1e6,from_supply_us=(a-supply_stable)*1e6,
        pg_cs_us=(a-pgat)*1e6,cs_setup_ns=(lo[0]-a)*1e9,cs_hold_ns=(b-falllo[-1])*1e9,
        bus_us=(b-a)*1e6,done_us=done[0]*1e6,avg_MHz=1e-6/np.mean(np.diff(u)),peak_MHz=1e-6/min(np.diff(u)),
        min_high_ns=1e9*min(fallhi-hi),min_low_ns=1e9*min(lo[1:]-falllo[:-1]),
        max_edge_ns=max(max(hi-lo),max(falllo-fallhi))*1e9,
        mosi_setup_ns=1e9*min(su),mosi_hold_ns=1e9*min(hold),so_setup_ns=1e9*min(setup),
        so_budget_ns=(min(sample-before)-40e-9)*1e9,so_level_margin_mV=input_noise*1e3,ack=max(d['ack'][((t>=a)&(t<=b))]))
    assert row['peak_MHz']<=5 and row['min_high_ns']>=40 and row['min_low_ns']>=40
    assert row['max_edge_ns']<=2000 and row['cs_setup_ns']>=80 and row['cs_hold_ns']>=80
    assert row['mosi_setup_ns']>=5 and row['mosi_hold_ns']>=20 and row['so_budget_ns']>0 and row['so_setup_ns']>0 and input_noise>0
    assert row['from_supply_us']>=100 and row['pg_cs_us']>=100
    # CS remains high between power-up and selection. Exclude the selected falling edge.
    pre=(t>=supply_stable)&(t<a-80e-9)
    if pre.any():assert np.min(d['csb'][pre]/d['vdd'][pre])>.7
    return row
def integrated_nJ(t,p,end):
    """Trapezoidal integration with the actual endpoint, even if it lies between adaptive steps.
    Supply power is zero at t=0 in all of the ramped power-up benches.
    """
    assert 0<end<=t[-1]
    cut=np.searchsorted(t,end)
    if t[0]>0:
        times=np.r_[0.,t[:cut],end];watts=np.r_[0.,p[:cut],np.interp(end,t,p)]
    else:
        times=np.r_[t[:cut],end];watts=np.r_[p[:cut],np.interp(end,t,p)]
    return float(np.trapz(watts,times)*1.e9)

def energy(c,d):
    t=d['time_s'];v=d['vdd']
    pd=d['ivdig']*v
    pg=-d['ivpgd']*d['pgd']
    cs=(v-d['csb'])*v/10000
    end=edge(t,d['done'],c.v/2)[0]+15e-6
    stop=t<=end
    inte=lambda p:integrated_nJ(t,p,end)
    out=dict(boot_core_nJ=inte(pd),boot_pg_nJ=inte(pg),boot_cs_pull_nJ=inte(cs),boot_all_nJ=inte(pd+pg+cs),idle_nW=(pd[-1]+pg[-1]+cs[-1])*1e9,peak_core_mA=max(d['ivdig'][stop])*1e3)
    out.update(energy_2ms_core_nJ=integrated_nJ(t,pd,.002),energy_2ms_pg_nJ=integrated_nJ(t,pg,.002),
               energy_2ms_cs_nJ=integrated_nJ(t,cs,.002),energy_2ms_total_nJ=integrated_nJ(t,pd+pg+cs,.002))
    return out
def facts(c):
    return dict(corner=c.co,temp_C=c.temp,VDD=c.v,rise_us=c.rise,Cdelay_pF=c.cap,load_pF=c.load,pattern=c.img().hex().upper(),group=c.mode,sequence=c.seq,seed=c.mc,tolerance=c.err,dt=c.step,stop=c.stop)
def digest_run(c):
    s,names=make(c)
    return digest(s),s,names
def read_or_simulate(c,base,again=False,timeout=3300):
    sig,s,names=digest_run(c)
    f=D/'records'/(base+'_'+sig[:12]+'.npz')
    if not f.exists() or again:
        x=run(s,timeout=timeout)
        assert x.shape[1]==len(names)
        np.savez_compressed(f,names=names,wave=x)
    return data_file(f),f,s
def default_design():ring();delay()
