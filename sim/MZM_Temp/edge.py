"""Fast detector transition checks. Independent of the long thermal trajectories."""
from switch import *
def fast(job):
    item,dt=job
    label,seed,ratio,t=item
    ks=next(ks for se,r,ks in lut() if se==seed and ratio==r)
    vin=.013 if t>40 else -.014
    final=ks[0] if t<0 else ks[2]
    probe=f'DC {vin} PWL(0 {vin} 0.1u {vin} 2.1u 0 5u 0)'
    s=assembled('wide','tt',t,ratio,ks,probe=probe,mc=True,extra=LINK)
    for key,node,v in [('VDD','vdd',1.8),('VHH','vh',3.3),('Vflux','flux',.75),('Vdrift','drift',-.25)]:
        s=re.sub(f'(?m)^{key} .*',f'{key} {node} 0 {v}',s)
    s=s.replace('reltol=1e-4 abstol=1e-12 vntol=1e-6','reltol=1e-4 abstol=1e-10 vntol=1e-6')
    s+=hint(t,1)+CTRL+f'setseed {seed}\nreset\ntran {dt:g}n 5u 0 {dt:g}n\nwrdata fast.dat {VECS} v(nbit0) v(nbit1) v(nbit2) v(nbit3)\nquit\n.endc\n.end\n'
    try:(v,),_=run(s,['fast.dat'],160)
    except RuntimeError:
        s=s.replace(hint(t,1),'.nodeset v(ctrl)=1.227 v(los)=0 v(sense)=.97824 v(ref)=.97893 v(therm)=1.818 v(pd0)=.83 v(pd1)=.83 v(tpg)=1.15 v(ea)=.75 v(eb)=.7 v(warm)=1.8 v(hot)=0\n')
        (v,),_=run(s,['fast.dat'],160)
    tm=v[:,0]
    bits=v[:,4:8];ref=v[:,8];los=v[:,12]
    codes=(bits>.9).astype(int)@np.array([1,2,4,8])
    idx=np.flatnonzero(np.diff(codes)!=0)
    assert len(idx)>0 and codes[0]==ks[1] and codes[-1]==final,(label,ks,final,codes[0],codes[-1])
    ts=[]
    for bit in bits.T:
        at=edges(tm,bit)
        if len(at):ts.extend(at.tolist())
    ts=np.sort(ts)
    zz=(tm>=min(ts)-20e-9)&(tm<=max(ts)+20e-9)
    before=np.mean(ref[tm<.08e-6]);after=np.mean(ref[tm>4.9e-6])
    r=dict(case=label,seed=seed,maxstep_ns=dt,points=len(tm),K0=codes[0],K1=codes[-1],codes_in_order=','.join(map(str,[codes[0]]+list(codes[idx+1]))),
        switch_at_us=1e6*min(ts),skew_ns=np.ptp(ts)*1e9,edge_samples=int(zz.sum()),min_step_ps=1e12*min(np.diff(tm)),Vref0=before,Vref1=after,ref_min_V=min(ref),ref_max_V=max(ref),
        excursion_mV=1000*max(min(before,after)-min(ref),max(ref)-max(before,after)),ctrl_pp_mV=1e3*np.ptp(v[:,10]),phase_pp_deg=np.ptp(np.degrees(v[:,11])),
        peak_LOS_mV=1e3*max(los),peak_sensor_uA=1e6*max(v[:,13]),peak_mux_uA=1e6*max(v[:,14]))
    tag='edge_'+label+'_'+str(dt).replace('.','p')+'ns'
    np.savez_compressed(D/(tag+'.npz'),data=v,fields=fields.split()+['nbit'+str(j) for j in range(4)])
    (D/(tag+'.cir')).write_text(s,encoding='ascii')
    print(label,dt,r['codes_in_order'],'skew_ns',round(r['skew_ns'],4),'ref mV',round(r['excursion_mV'],4),'los',round(r['peak_LOS_mV'],4),'n',r['points'],flush=True)
    return r
def complete_slow():
    rows=read('switching.csv') if (D/'switching.csv').is_file() else []
    for test in tasks:
        if test[0] not in [z['case'] for z in rows]:
            rows.append(switchcase(*test))
            write('switching.csv',rows)
if __name__=='__main__':
    complete_slow()
    result=[]
    for dt in [1,.25]:
        result+=jobs(fast,[(test,dt) for test in tasks],3)
        write('edges.csv',result)
