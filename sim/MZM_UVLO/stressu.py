"""Closed-loop trip, power-cut and pulse testing. All times are in microseconds.
Run the transient circuit including the boot delay; EEPROM and heater excluded here."""
from gridu import *
def crosses(t,x,rail,up):return edge(t,x-.5*rail,0,up)
def fast(x):
    co,temp,fall,v=x
    at=655;h=3.3
    src=f'Vdd vdd 0 {pw([(0,0),(100,v),(at,v),(at+fall,0)])}\nVhh vh 0 PWL(0 0 100u 3.3)\n'
    q=bench(src,u(at+fall+15),'1u',co=co,temp=temp,label='cut')
    a=q['t']*1e6;vd=q['vdd'];r=dict(corner=co,temp_C=temp,start_V=v,fall_us=fall,slew_V_per_us=v/fall)
    et=at+fall*(1-1.7/v)
    r['t_to_1p7_us']=et-at
    for k in ('oc','pgd','go'):
        # At low voltage the output follows the collapsing rail. Report the relative 50% point,
        # or NA if the supply collapses before a driven low exists. Also keep the absolute 0.9 V point.
        cross=crosses(a,q[k],vd,False)
        t=cross[(cross>=at)&(cross<at+fall*.65)]
        r[k+'_asserted']=len(t)>0
        r[k+'_assert_us']=float(t[0]-at) if len(t) else None
        r[k+'_assert_VDD']=float(np.interp(t[0],a,vd)) if len(t) else None
        ab=edge(a,q[k],v/2,False);ab=ab[ab>=at]
        r[k+'_half_us']=ab[0]-at if len(ab) else None
        r[k+'_at_1p7']=float(np.interp(et,a,q[k]))
    r['go_before_min']=bool(r['go_asserted'] and r['go_assert_VDD']>=1.70 and r['go_at_1p7']<.3*1.7)
    return r
def droop(x):
    co,temp,cap=x
    # One approved boot, two independent 20-25 us dips, one rearm per dip.
    src='Vdd vdd 0 PWL(0 0 100u 1.8 800u 1.8 820u 1.71 960u 1.71 980u 1.8)\nVhh vh 0 PWL(0 0 100u 3.3 1800u 3.3 1825u 2.8 1960u 2.8 1985u 3.3)\n'
    q=bench(src,'2.7m','1u',co=co,temp=temp,cap=cap,label='dips')
    a=q['t']*1e6;v=q['vdd'];h=q['vh']
    cross=lambda k,up:edge(a,q[k],.9,up)
    pr,pf=cross('pgd',1),cross('pgd',0);gr,gf=cross('go',1),cross('go',0)
    good=bool(len(pr)==len(gr)==3 and len(pf)==len(gf)==2)
    r=dict(corner=co,temp_C=temp,C_pF=cap,pg_count=len(pr),go_count=len(gr),n_disables=len(gf),passed=good)
    assert good,r
    r.update(trip_core_V=np.interp(pf[0],a,v),rearm_core_V=np.interp(pr[1],a,v),trip_heat_V=np.interp(pf[1],a,h),rearm_heat_V=np.interp(pr[2],a,h),
        core_detect_us=pf[0]-800,heat_detect_us=pf[1]-1800,earliest_go_us=min(gr-[100,980,1985]),latest_pg_go_us=max(gr-pr),max_pg_disable_ns=max(gf-pf)*1000,
        core_rc_end_mV=1e3*np.interp(950,a,q['waitn']),heater_rc_end_mV=1e3*np.interp(1950,a,q['waitn']))
    r['passed']=bool(good and r['earliest_go_us']>=100 and r['core_detect_us']<40 and r['heat_detect_us']<40 and 0<r['max_pg_disable_ns']<50 and max(r['core_rc_end_mV'],r['heater_rc_end_mV'])<10)
    return r
def repet(x):
    co,temp,mode=x
    c=mode=='core'
    # Approach the middle of the hysteresis window from each side. 2 us per half-cycle.
    a=[];v=1.75 if c else 3.05;e=.005 if c else .025
    top=1.8 if c else 3.3;lo=1.71 if c else 2.8
    a=[(0,0),(100,lo),(130,v)]
    for start in (150,930,1740):
        if start==930:a+=[(290,top),(870,top),(910,v)]
        if start==1740:a+=[(1100,lo),(1670,lo),(1710,v)]
        a.extend((start+2*i,v-e if not i%2 else v+e) for i in range(50))
    a.extend([(1900,top),(2480,top)])
    dd=pw(a) if c else 'PWL(0 0 100u 1.8)'
    hh=pw(a) if not c else 'PWL(0 0 100u 3.3)'
    q=bench('Vdd vdd 0 '+dd+'\nVhh vh 0 '+hh+'\n','2.5m','.5u',co=co,temp=temp,label='ripple')
    t=q['t']*1e6
    r=dict(co=co,temp_C=temp,rail=mode,center_V=v,ripple_pp_mV=2*e*1e3)
    r['pg_up']=len(edge(t,q['pgd'],.9));r['pg_down']=len(edge(t,q['pgd'],.9,False))
    r['go_up']=len(edge(t,q['go'],.9));r['go_down']=len(edge(t,q['go'],.9,False))
    r['before_max']=max(q['pgd'][(t>=140)&(t<=248)])
    r['after_min']=min(q['pgd'][(t>=930)&(t<=1028)])
    r['after_reset_max']=max(q['pgd'][(t>=1740)&(t<=1838)])
    r['passed']=r['pg_up']==r['go_up']==2 and r['pg_down']==r['go_down']==1 and r['before_max']<.2 and r['after_min']>1.45 and r['after_reset_max']<.2
    return r
DUR=[.02,.05,.1,.2,.3,.5,.75,1,1.5,2,3,5,10,20]
def short(x):
    co,temp,rail,low=x
    # 50 ns linear edges on either side of each flat-bottom width. 32 us recovery.
    base=1.8 if rail=='core' else 3.3
    a=[(0,0),(100,base)]
    starts=[];at=150.
    for w in DUR:
        starts.append(at);a+=[(at,base),(at+.05,low),(at+.05+w,low),(at+.1+w,base)];at+=32+w+.1
    dd=pw(a) if rail=='core' else 'PWL(0 0 100u 1.8)'
    hh=pw(a) if rail=='heat' else 'PWL(0 0 100u 3.3)'
    q=bench('Vdd vdd 0 '+dd+'\nVhh vh 0 '+hh+'\n',u(at),'.25u',co=co,temp=temp,label='pulse')
    t=q['t']*1e6;pg=q['pgd'];v=q['vdd'];p=pg/np.maximum(.05,v)
    rows=[]
    for at,w in zip(starts,DUR):
        sel=(t>=at-.1)&(t<at+w+30);tt=t[sel];y=p[sel];x0=edge(tt,y,.5,False);x1=edge(tt,y,.5)
        assert y[0]>.9 and y[-1]>.9,(co,temp,rail,low,at,w,y[0],y[-1])
        assert len(x0)==len(x1) and len(x0)<=1
        rows.append(dict(corner=co,temp_C=temp,rail=rail,floor_V=low,flat_us=w,edge_us=.05,pg_min_fraction=min(y),pg_triggered=bool(len(x0)),pg_low_us=x1[0]-x0[0] if len(x0) else 0,begin_to_trigger_us=x0[0]-at if len(x0) else None))
    return rows
if __name__=='__main__':
    for k in sys.argv[1:]:
        if k=='fall':execute(fast,list(itertools.product(CO,TC,(100,250,50,25,10,1,.1),(1.8,1.89))),'fall_slew',1,15)
        if k=='dips':execute(droop,list(itertools.product(CO,TC,[376,470,564])),'dips',1,10)
        if k=='ripple':execute(repet,list(itertools.product(CO,TC,['core','heat'])),'ripple',1,10)
        if k=='pulse':
            todo=[(co,t,r,v) for r,v in [('core',1.71),('core',1.65),('core',1.5),('heat',2.8),('heat',0)] for co,t in itertools.product(CO,TC)]
            rows=[]
            with ThreadPoolExecutor(1) as exe:
                for i,rr in enumerate(exe.map(short,todo),1):
                    rows.extend(rr)
                    if i%5==0:write('pulses.csv',rows);print(i,len(todo),flush=True)

