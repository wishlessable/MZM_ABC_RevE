"""Read actual saved pins. Time in seconds, decoded rails in volts, powers in mW or uW as labelled."""
from ucase import *
def raw(name,folder=PREVIEW):
    cols,a,_=sn.parse_raw(folder/(name+'_run.raw'))
    def key(n):return 'time_s' if n=='time' else (n[2:-1] if n.startswith('v(') else n)
    return {key(n):a[:,i] for i,n in enumerate(cols)}
def augment(d):
    t=d['time_s']
    if 'heatmw' not in d:
        d['heatmw']=5*(d['vh']-d['hd'])**2
        d['errdeg']=np.degrees(d['phi'])-90
        d['coreuw']=-d['vdd']*d['ivdd']*1e6
        d['sm18uw']=d['vdd']*d['iuvc']*1e6;d['sm33uw']=d['vh']*d['iuvh']*1e6;d['monuw']=d['sm18uw']+d['sm33uw']
        d['totalmw']=d['coreuw']*.001-d['ivhh']*d['vh']*1e3
        for base,out in [('cold','kcold'),('norm','kmid'),('high','khot'),('pbit','kact')]:
            d[out]=sum((1<<j)*d[base+str(j)] for j in range(4))/(d['vdd']+1e-8)
    assert np.all(np.diff(t)>=0) and all(len(q)==len(t) and np.isfinite(q).all() for q in d.values())
    return d
def loadrun(key,gui=False):
    if gui:return augment(raw(CONFIG[key][0]))
    s,_=deck(key,setup(key));return augment(data_file(D/'records'/(key+'_'+digest(s)[:14]+'.npz')))
def near(t,y,lo,hi):
    valid=(t>=lo)&(t<=hi)
    return np.r_[np.interp(lo,t,y),y[valid],np.interp(hi,t,y)]
def mean(t,y,lo,hi):
    assert hi>lo
    ix=(t>lo)&(t<hi)
    return np.trapz(np.r_[np.interp(lo,t,y),y[ix],np.interp(hi,t,y)],np.r_[lo,t[ix],hi])/(hi-lo)
def stay(t,y,lo,hi,limit=1,dur=.005):
    # Use first saved sample after last violation; report no lock if stay is under 5ms.
    i=np.flatnonzero((t>=lo)&(t<=hi))
    if not len(i):return None
    m=i[abs(y[i])>limit]
    j=m[-1]+1 if len(m) else i[0]
    if j>i[-1] or hi-t[j]<dur:return None
    return float((t[j]-lo)*1000)
def inspect(key,gui=False,integrated=False,supplied=None):
    original=key
    c=setup(key);v=c.v
    if supplied is not None:
        assert gui and integrated
        d=augment(supplied)
    elif integrated:
        from icloop import IC_TOP
        assert gui and key in IC_TOP
        d=augment(raw(IC_TOP[key]))
    else:d=loadrun(key,gui)
    if original in ('tuned','main'):key='cross'
    if original in ('window','quiet'):key='heat'
    t=d['time_s'];h=d['heatmw'];err=d['errdeg'];rail=d['vdd']
    assert abs(t[-1]-secs(c.stop))<1e-9
    evt=lambda k,up=True,lev=max(.9,v/2):edge(t,d[k],lev,up)
    u=lambda q:[round(w*1e6,6) for w in q]
    # For a complete supply loss with no return, the last CSB crossing is rail tracking.
    subset=d
    if key in ('hotfast','hotcut'):
        ix=t<.16
        subset={n:a[ix] for n,a in d.items()}
        after=t>.1603
        assert np.max(abs(d['sck'][after]))<.05 and np.max(abs(d['valid'][after]))<.05
    track=[]
    if key in ('nocore','standby','novh'):
        assert max(d['sck'])<.09 and max(d['valid'])<.09 and max(d['pgd'])<.09
        assert max(abs(d['csb']-d['vdd']))<.05 and max(h)<.01
        z=[]
    else:z=list(frames(subset,v,track))
    print(original,'gui' if gui else 'direct','N',len(t),'pgd',u(evt('pgd')),u(evt('pgd',False)),'GO',u(evt('go')),'VALID',u(evt('valid')),u(evt('valid',False)),'SPI',[(round(a*1e6,6),len(clk),len(down),hex(cm),hex(im)) for a,b,clk,down,cm,im in z],flush=True)
    mode='C2_export_variant' if supplied is not None else ('integrated' if integrated else ('qucs' if gui else 'direct'))
    complete=[];aborted=[];bus=[];locks=[];drops=[]
    for idx,(a,b,clk,down,cm,im) in enumerate(z):
        if len(clk)!=40:
            assert key in ('interrupt','abort') and idx==0 and 0<len(clk)<40 and max(d['valid'][t<=b])<.1
            aborted.append(len(clk))
            continue
        assert len(down)==len(clk) and cm==0x300 and im==int.from_bytes(c.img(),'big')
        complete.append(idx)
        if not gui:
            dv,cc=subset,c
            # After an interrupted first read the expected frame is the second CSB interval.
            timing=check_bus(cc,dv,idx)
        else:timing={}
        pg=evt('pgd');lastpg=pg[pg<a][-1]
        settled=(.6712 if key=='reboot' else (.16202 if key=='core' else (.162025 if key=='heat' else .000855))) if idx else c.rise*1e-6
        if key=='cross':settled=[.0001,.16202,.322025][idx]
        assert a-lastpg>=100e-6 and a-settled>=100e-6
        assert np.all(down>clk) and np.all(clk[1:]>down[:-1]) and np.min(np.diff(clk))>200e-9
        assert max(h[(t>=a)&(t<=clk[-1])])<.01
        assert min(d['safe'][(t>=a)&(t<=down[-1])])>.7*v and min(d['brake'][(t>=a)&(t<=down[-1])])>2.7
        bus.append(dict(key=key,source=mode,transaction=idx+1,spi=hex(cm),word=f'{im:06X}',clocks=len(clk),select_us=a*1e6,wait_from_stable_us=(a-settled)*1e6,wait_from_pgd_us=(a-lastpg)*1e6,clock_peak_MHz=1e-6/min(np.diff(clk)),CS_high_us=b*1e6,**timing))
    disabled=key in ('nocore','novh','standby','bad')
    nexp=0 if key in ('nocore','novh','standby') else (2 if key in ('core','heat','reboot') else 1)
    if key=='cross':nexp=3
    nr=nexp+(1 if key in ('interrupt','abort') else 0)
    assert len(complete)==nexp and len(z)==nr and len(evt('pgd'))==len(evt('go'))==nr,(key,len(z),nexp,nr)
    assert len(evt('valid'))==(0 if disabled else nexp)
    assert len(evt('fault'))==int(key=='bad')
    if disabled:assert max(h)<.01
    if not disabled:
        for j,valid in enumerate(evt('valid')):
            i=complete[j]
            a,b,clk,down,cm,im=z[i]
            assert valid>down[-1]
            assert min(d['brake'][(t>a)&(t<down[-1])])>2.7
            assert max(abs(d['kact'][(t>a)&(t<clk[-1])]-8))<.4
            end=.16 if (j==0 and key in ('core','heat','hotcut','hotfast')) else (.161 if j==0 and key=='reboot' else t[-1])
            start=0 if not j else {'core':.162,'heat':.162,'reboot':.6711,'cross':.162}[key]
            if key=='cross':start,end=[(0,.16),(.162,.32),(.322,t[-1])][j]
            if key in ('interrupt','abort'):start=.00085
            lock=stay(t,err,start,end)
            assert lock is not None and lock<145,(key,start,end,lock)
            late=(t>=end-.005)&(t<=end-1e-8)
            assert np.max(np.abs(err[late]))<1
            assert np.max(abs(d['kact'][late]-4))<.02 and max(abs(d['khot'][late]-4))<.02
            assert np.max(abs(d['kcold'][late]-3))<.02 and max(abs(d['kmid'][late]-3))<.02
            assert max(d['safe'][late])<.1 and max(d['brake'][late])<.1
            assert min(d['valid'][late])>1.5
            win=lambda k:mean(t,d[k],end-.005,end-1e-8)
            locks.append(dict(key=key,source=mode,read=i+1,reference_ms=start*1e3,valid_after_us=(valid-start)*1e6,lock_ms=lock,last_phase_error_deg=win('errdeg'),peak_final_abs_deg=max(abs(err[late])),heater_mW=win('heatmw'),core_uW=win('coreuw'),core_supervisor_uW=win('sm18uw'),heater_supervisor_uW=win('sm33uw'),monitor_uW=win('monuw'),total_mW=win('totalmw')))
    events={'core':[(.16,.162)],'heat':[(.16,.162)],'hotfast':[(.16,t[-1])],'hotcut':[(.16,t[-1])],'reboot':[(.161,.6711)],'cross':[(.16,.162),(.32,.322)]}
    for trigger,nextpower in events.get(key,[]):
        q=evt('pgd',False);q=q[q>=trigger-1e-10];assert len(q)>=1
        pg=q[0];tv=evt('valid',False);tv=tv[tv>=trigger-1e-10][0]
        sw=evt('brake',True,1.65);sw=sw[sw>=trigger-1e-10][0]
        peak=max(h[(t>=pg)&(t<nextpower)])
        target=edge(t,h,.1,False);off=target[target>=trigger][0]
        low=max(h[(t>=trigger+55e-6)&(t<nextpower)])
        assert low<.01,(key,low)
        assert np.max(d['valid'][(t>=trigger+55e-6)&(t<nextpower)])<.1
        drops.append(dict(key=key,source=mode,t0_ms=trigger*1e3,pg_fall_us=(pg-trigger)*1e6,pg_core_V=np.interp(pg,t,rail),pg_heat_V=np.interp(pg,t,d['vh']),valid_fall_us=(tv-trigger)*1e6,brake_rise_us=(sw-trigger)*1e6,heater_100uW_us=(off-trigger)*1e6,after55us_max_heat_mW=low,peak_heat_from_pg_fall_mW=peak))
    row=dict(key=key,source=mode,points=len(t),end_ms=t[-1]*1e3,pg_rises=len(evt('pgd')),go_rises=len(evt('go')),full_reads=len(complete),aborted_clocks=aborted[0] if aborted else 0,valid_rises=len(evt('valid')),fault_rises=len(evt('fault')),rail_tracking=len(track),max_heat_mW=max(h),passed=True)
    for q in [row,*bus,*locks,*drops]:q['key']=original
    return row,bus,locks,drops
def check_set(keys,gui=False,integrated=False):
    results=[inspect(k,gui,integrated) for k in keys]
    tag='integrated' if integrated else ('qucs' if gui else 'direct')
    for i,f in enumerate(['systems','transactions','locks','shutdown']):
        rows=[r[i] for r in results] if not i else [x for r in results for x in r[i]]
        if rows:write('results/'+tag+'_'+f+'.csv',rows)
    return results
if __name__=='__main__':
    check_set([k for k in sys.argv[1:] if not k.startswith('--')],'--qucs' in sys.argv or '--chip' in sys.argv,'--chip' in sys.argv)

