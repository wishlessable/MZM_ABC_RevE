"""Joint electrical and electrothermal loop. Supply ramp, optical steps, loss of light, restart."""
from switch import *
from grid import fetch
import json
PAIRS=[(3,.5),(8,5),(8,2),(8,.1)]
SCALARS=['initial_deg','second_deg','third_deg','flux075_deg','flux115_deg']
EXTRA=' v(warm) v(hot) v(pbit0) v(pbit1) v(pbit2) v(pbit3) i(vsen) i(vmux) v(ea) v(eb)'
CF='time_s,error_deg,Pheat_mW,err_mV,ctrl_V,flux_pu,los_V,ref_V,sense_V,drift_rad,Idd_A,Ihh_A,hd_V,vh_V,vdd_V,pd0_V,pd1_V,warm_V,hot_V,p0_V,p1_V,p2_V,p3_V,Isen_A,Imux_A,ea_V,eb_V'
NORMS={q:k for _,q,k in lut('primitive')}
TUNED=False
SENSOR_CONFIG=SEL
def dynamic_deck(job,step=50,att=0):
    mode,seed,co,t,r,ks,cp,tau,v,tag=job
    mm=mode=='wide'
    s=assembled(mode,co,t,r,ks,cp,tau,cfg=SENSOR_CONFIG,mc=mm,extra=LINK,supply=v,tuned=TUNED)
    # The seed and original analog instances are preserved through the appended subcircuits.
    post=loop(mode,r,co,t,cp,tau,step).split('.control')[1].replace('set wr_vecnames','')
    post=one(post,'v(pd0) v(pd1)\n','v(pd0) v(pd1)'+EXTRA+'\n')
    s=s.replace('abstol=1e-12','abstol=1e-11' if att<2 else 'abstol=1e-10')
    if att:
        s+=hint(t,ANCHORS.index(t) if t in ANCHORS else int(t>=6)+int(t>=51),1)
        s+='.options gminsteps=30\n'
    s+='.control\n'+(f'setseed {seed}\nreset\n' if mm else '')+post
    return s
def single(job,debug=False):
    mode,seed,co,t,r,ks,cp,tau,v,tag=job
    folder=D/'cache'/'dynamic';folder.mkdir(exist_ok=True,parents=True)
    stamp='_'.join(map(str,[mode,seed,co,t,r,*ks,cp,tau,v]))
    import hashlib
    path=folder/(stamp+'_'+hashlib.md5(dynamic_deck(job).encode()).hexdigest()[:7]+'.json')
    if path.exists() and not debug and (not tag or (D/(tag+'_time.csv')).exists()):return json.loads(path.read_text())
    started=time.time()
    for att,step in enumerate([50,50,25,10]):
        s=dynamic_deck(job,step,att)
        try:
            (ac,tr),m=run(s,['freq.dat','time.dat'],75)
            break
        except (sp.TimeoutExpired,RuntimeError) as ex:
            print('Retry',stamp,step,str(ex)[:95],flush=True)
            if att>=3:raise
    row=b.abc.measure('check',co,t,tr[:,:17],ac);row.pop('case')
    i=int(np.searchsorted(tr[:,0],.15))
    code=(tr[:,19:23]>v/2).astype(int)@np.array([1,2,4,8])
    warm,hot=(tr[:,17:19]>v/2).astype(int).T
    band=warm+hot
    mask=tr[:,0]>.001
    assert (warm[mask]>=hot[mask]).all()
    assert len(np.unique(code[mask]))==1 and len(np.unique(band[mask]))==1
    if t in ANCHORS:assert code[i]==ks[ANCHORS.index(t)] and band[i]==ANCHORS.index(t)
    stable=np.flatnonzero((code!=code[i])|(band!=band[i]))
    code_ready=(tr[stable[-1]+1,0] if len(stable) else tr[0,0])*1e6
    corr=-1.
    if mode=='wide' and co=='tt' and v==1.8 and t in [-20,70]:
        d=fetch(seed,r,code[i])
        delta=np.degrees(d[:,0 if t<0 else -1,1])-90
        corr=float(np.max(abs(delta-np.array([row[key] for key in SCALARS]))))
    result=dict(group=mode,seed=seed,ratio=r,Cpd_pF=cp,tau_ms=tau,VDD=v,Kcold=ks[0],Kmid=ks[1],Khot=ks[2],band=int(band[i]),code=int(code[i]),stable_logic_us=code_ready,sens_uW=tr[i,23]*1e6*v,mux_uW=tr[i,24]*1e6*v,step_us=step,attempt=att+1,delta_DC_deg=corr,**row)
    if tag:
        savecsv(tag+'_ac.csv',ac,'frequency_Hz,gain_dB,phase_deg')
        savecsv(tag+'_time.csv',tr,CF)
        (D/(tag+'.cir')).write_text(s,encoding='ascii')
    if debug:
        print(stamp,'s',round(time.time()-started,1),'PM',round(row['PM_deg'],3),'err',round(row['max_tail_deg'],4),'code',code[i],'logic us',round(code_ready,2),'power',round(1e3*row['core_mW'],3),flush=True)
    path.write_text(json.dumps(result,default=lambda x:x.item()))
    return result
def nominal_cases(vdds=(1.8,),pairs=PAIRS):
    return [('primitive',38010,co,t,r,ks,cp,tau,v,
             f'Normal_{cp}p_{str(tau).replace(".","p")}ms' if co=='tt' and t==70 and r==.475 and v==1.8 and (cp,tau) in PAIRS[:2] else '')
            for v in vdds for cp,tau in pairs for co in CORNERS for t in ANCHORS for r,ks in NORMS.items()]
def mismatch_cases():
    return [('wide',se,'tt',t,r,ks,cp,tau,1.8,('Sample41143_'+str(cp)+'p' if se==41143 and t==70 and r==.475 else ''))
        for se,r,ks in lut() if (se,r) in [(q[1],q[2]) for q in tasks] for t in ANCHORS for cp,tau in PAIRS[:2]]
def series(fn,items,n=5):
    rows=[];start=time.time()
    for part in ranges(items,10):
        rows+=jobs(single,part,n)
        write(fn,rows)
        print(fn,len(rows),len(items),'pass',sum(int(r['criteria_met']) for r in rows),'PM',round(min(r['PM_deg'] for r in rows),3),'max deg',round(max(r['max_tail_deg'] for r in rows),4),'s',int(time.time()-start),flush=True)
    return rows
if __name__=='__main__':
    series('dynamic_grid.csv',nominal_cases())
    series('dynamic_mc.csv',mismatch_cases())
