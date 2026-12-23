"""Reproduce the switch in the closed electrical loop. Die temperature is fixed for a transient.
A small differential test source changes only the detector input, never the feedback code.
"""
from assembly import *
from grid import lut
LINK='Cwirew warm 0 0.5p\nCwireh hot 0 0.5p\n'
fields='sec probe_V warm_V hot_V p0_V p1_V p2_V p3_V ref_V sense_V ctrl_V phi_rad los_V Isen_A Imux_A Idd_A heatV_V'
VECS='v(te,eb) v(warm) v(hot) v(pbit0) v(pbit1) v(pbit2) v(pbit3) v(ref) v(sense) v(ctrl) v(phi) v(los) i(vsen) i(vmux) i(vdd) v(vh,hd)'
def hint(temp,gatev,light=.75):
    # Initial linearization only. The subsequent physical op and transient are unforced.
    wh,hh=(0,0) if gatev==0 else ((1.8,1.8) if gatev==2 else (1.8,0))
    return f'.nodeset v(tpg)=1.25 v(ea)=.7 v(eb)=.62 v(warm)={wh:g} v(hot)={hh:g} v(ctrl)=1.22 v(therm)=1.83 v(pd0)=.82 v(pd1)=.83 v(ref)={.83+.21*light:.4f} v(sense)={.83+.21*light:.4f} v(ap)=.95 v(an)=.95 v(pg)=1.1 v(vb)=.4 v(los)=0\n'
def switchcase(label,seed,ratio,temp,cp=3,tau=.5,f=.75,dr=-.25,group='wide',mc=True,step=10,at=None,gate=None,tuned=False,program=None,cfg=SEL):
    ks=next(k for se,r,k in lut(group) if se==seed and r==ratio) if program is None else program
    # start in middle band, then release to the actual hot or cold reading
    vin=.013 if temp>40 else -.014
    if at is not None:vin=at
    target=ks[0] if temp<10 else ks[2]
    stop=40 if tau<=.5 else 100
    probe=f'DC {vin} PWL(0 {vin} 1m {vin} 2m 0 {stop}m 0)'
    s=assembled(group,'tt',temp,ratio,ks,cp,tau,cfg=cfg,probe=probe,mc=mc,extra=LINK,tuned=tuned)
    if cfg==FINAL or cfg.tap:s=s.replace('abstol=1e-12','abstol=1e-11')
    if tuned and seed in (41101,41106):
        s=s.replace('abstol=1e-12','abstol=1e-10')
        if seed==41106:
            s+='.nodeset v(ctrl)=1.227 v(los)=0 v(sense)=.97824 v(ref)=.97893 v(therm)=1.818 v(pd0)=.83 v(pd1)=.83 v(tpg)=1.15 v(ea)=.75 v(eb)=.7 v(warm)=1.8 v(hot)=0\n'
    s=re.sub('(?m)^VDD .*','VDD vdd 0 1.8',s)
    s=re.sub('(?m)^VHH .*','VHH vh 0 3.3',s)
    s=re.sub('(?m)^Vflux .*',f'Vflux flux 0 {f:g}',s)
    s=re.sub('(?m)^Vdrift .*',f'Vdrift drift 0 {dr:g}',s)
    if gate is not None:s=gate(s)
    # DC solve only sets the initial point. No UIC or forced logic state.
    vec=VECS.replace('v(te,eb)','v(te,et)') if cfg.tap else VECS
    s+=CTRL+f'setseed {seed}\nreset\ntran {step:g}u {stop}m 0 {step:g}u\nwrdata sw.dat {vec}\nquit\n.endc\n.end\n'
    try:(d,),m=run(s,['sw.dat'],110)
    except (RuntimeError,sp.TimeoutExpired):
        s=s.replace('.control\n',hint(temp,1,f)+'.control\n')
        (d,),m=run(s,['sw.dat'],110)
    assert d.shape[1]==len(fields.split()) and d[-1,0]>=stop*.001-1e-10
    sec,pre,w,h,p0,p1,p2,p3,ref,sense,ctrl,phase,los,isen,imux,idd,vh=d.T
    bits=d[:,4:8];weighted=bits@np.array([1,2,4,8])/1.8
    code=(bits>.9).astype(int)@np.array([1,2,4,8]); err=np.degrees(phase)-90
    dif=np.flatnonzero(np.diff(code)!=0)
    before=sec<.00095;after=sec>(stop-5)*.001
    assert len(dif)>0 and np.all(code[before]==ks[1]) and np.all(code[after]==target),(label,ks,target,code[0],code[-1])
    assert len(edges(sec,w if temp<10 else h,.9))==1
    invalid=(code!=target)&(code!=ks[1])
    # Bounding interval for multi-bit transitions, including all intervening threshold crossings.
    ts=sec[dif[0]];dt=(sec[dif[-1]+1]-ts)*1e9
    idx=(sec>ts-2e-6)&(sec<ts+10e-6)
    tchk=sec[idx];rt=ref[idx]
    outside_ref=max(0,max(rt)-max(np.mean(ref[before]),np.mean(ref[after])),min(np.mean(ref[before]),np.mean(ref[after]))-min(rt))
    preE=float(np.mean(err[before]));postE=float(np.mean(err[after]))
    exc=max(0,max(err)-max(preE,postE),min(preE,postE)-min(err))
    def settle(lim,b):
        ids=np.flatnonzero((sec>=ts)&(abs(b)>lim))
        if not len(ids):return 0
        return (sec[ids[-1]+1]-ts)*1e3 if ids[-1]+1<len(sec) else None
    row=dict(case=label,seed=seed,ratio=ratio,group=group,detector_mc=mc,temp_C=temp,factor=f,drift_rad=dr,Cpd_pF=cp,tau_ms=tau,step_us=step,K0=code[0],K1=code[-1],
        start_deg=preE,final_deg=postE,max_deg=max(abs(err)),extra_deg=exc,switch_ms=ts*1e3,back_in_one_deg_ms=settle(1,err),within_final_005deg_ms=settle(.05,err-postE),
        settle_ref_us=settle(.0005,ref-np.mean(ref[after]))*1e3,ref_extra_mV=1000*outside_ref,peak_los_V=max(los),
        first_last_cross_ns=dt,intermediate='-'.join(str(i) for i in sorted(set(code[invalid]))) if np.any(invalid) else 'none',
        ctrl_min_V=min(ctrl),ctrl_max_V=max(ctrl),peak_heater_mW=1000*max(vh**2)/200,points=len(d),tmin_ps=1e12*np.min(np.diff(sec)),sens_uW=1.8e6*np.mean(isen[after]),mux_uW=1.8e6*np.mean(imux[after]))
    (D/(label+'.cir')).write_text(s,encoding='ascii')
    savecsv(label+'_wave.csv',np.column_stack([d,weighted,code,err]),','.join((fields+' code_weighted code_bits error_deg').split()))
    print(label,'codes',row['K0'],row['K1'],'err pre/post/excess',np.round([preE,postE,exc],5),'ref excess mV',round(1000*outside_ref,4),'span ns',round(dt,4),'LOS peak',round(max(los),5),flush=True)
    return row
tasks=[('hot41143',41143,.475,70),('hot7to8',41127,.5,70),('cold8to7',41100,.5,-20),('hot3to4',41101,.475,70),('cold4to3',41106,.475,-20),('hot11to12',41129,.525,70)]
if __name__=='__main__':
    results=[]
    for test in tasks:
        try:results.append(switchcase(*test))
        except Exception as e:print(test,type(e).__name__,str(e)[:420],flush=True);continue
        write('switching.csv',results)
    assert len(results)==len(tasks)
