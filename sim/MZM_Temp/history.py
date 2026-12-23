"""At each fixed die temperature precondition the detector in both directions, remove
the differential test input and measure its settled flags. No native dc TEMP state memory is assumed.
"""
from window import *
PRE='PWL(0 60m 10u 60m 30u 0 80u 0 100u -60m 110u -60m 130u 0 180u 0)'
TNA=[-20,-15,-10,-5,-2,-1,0,1,2,3,4,5,6,7,8,10,15,20,25,27,30,35,40,43,44,45,46,47,48,49,50,51,52,53,54,55,60,65,70]
BASEC='.options method=gear maxord=2 reltol=5e-5 abstol=1e-13 vntol=1e-7'
def histbench(co='tt',vdd=1.8,seed=10,mc=False,cfg=SEL):
    s=bare(cfg,co,27,vdd,mc,False,True)
    s=re.sub('(?m)^.options .*$',BASEC,s)
    ref='et' if cfg.tap else 'eb'
    return one(s,'Vtest te '+ref+' 0','Vtest te '+ref+' '+PRE)+CTRL
def collect(job):
    key,co,vdd,seed,mc,ts,step,*opts=job
    s=histbench(co,vdd,seed,mc,*opts)
    ref='et' if opts and opts[0].tap else 'eb'
    cmds=[(f'set temp = {t:g}\ntran {step}u 180u 0 {step}u',f'v(te,{ref}) '+VEC) for t in ts]
    try:(arr,),log=batch(s,cmds,[seed],200)
    except RuntimeError:
        s=s.replace('.control','.nodeset v(tpg)=1.25 v(ea)=.7 v(eb)=.63 v(tow)=.1 v(toh)=.1\n.control')
        (arr,),log=batch(s,cmds,[seed],200)
    rows=[]
    for t,z in zip(ts,arr):
        x=z[:,0]
        assert abs(1e6*x[-1]-180)<.001
        vals=[z[np.where(x<=ii*1e-6)[0][-1]] for ii in [9,79,109,180]]
        assert max(vals[0][6:8])<vdd*.1 and min(vals[2][6:8])>vdd*.9
        q=dict(label=key,corner=co,vdd=vdd,seed=seed,mismatch=mc,temp_C=t,step_us=step)
        for label,line in [('up',vals[1]),('dn',vals[-1])]:
            _,v,ea,eb,tw,th,w,h,ow,oh,idd=line
            assert abs(v)<1e-8 and (h<vdd*.5 or w>vdd*.5)
            q.update({label+'_'+k:r for k,r in zip(['ea','eb','dV_mV','warm','hot','uW','band'],[ea,eb,1e3*(ea-eb),w,h,-vdd*1e6*idd,int(w>vdd/2)+int(h>vdd/2)])})
        rows.append(q)
    return rows
def trip(rows):
    v=rows[0]['vdd'];t=np.array([x['temp_C'] for x in rows]);r={}
    for field in ['up_warm','dn_warm','up_hot','dn_hot']:
        h=np.array([x[field] for x in rows])
        idx=np.flatnonzero((h[:-1]<v*.5)&(h[1:]>=v*.5))
        assert len(idx)==1 and not np.any((h[:-1]>=v*.5)&(h[1:]<v*.5)),(field,idx)
        j=idx[0]
        r[field+'_lo_C']=t[j];r[field+'_hi_C']=t[j+1]
    return dict(label=rows[0]['label'],**r)
def main(cfg=SEL,prefix='',temps=TNA):
    coarse=collect(('F2','tt',1.8,10,False,temps,2,cfg))
    write(prefix+'history_f2.csv',coarse)
    print(trip(coarse),flush=True)
    mc=read(prefix+'sensor_mc.csv')
    choose={int(x(mc,key=lambda q:float(q[k]))['seed']) for x in [min,max] for k in ['W_up','H_up','W_dn','H_dn','peak_uW']}
    pts=[('nominal','tt',1.8,10,False)]
    pts+= [(f'{co}_{v}',co,v,10,False) for co,v in [('ss',1.71),('ff',1.89),('fs',1.71),('sf',1.89)]]
    pts+= [('MC'+str(seed),'tt',1.8,seed,True) for seed in sorted(choose)]
    result=[];cuts=[]
    for label,co,v,seed,mm in pts:
        ref=next(r for r in (mc if mm else read(prefix+'sensor_pvt.csv')) if r['corner']==co and float(r['VDD'])==v and int(r['seed'])==seed)
        # Search 0.1 C near expected nominal thresholds and 0.25 C elsewhere.
        refine=.1 if label=='nominal' else .25
        rng=set()
        for k in ['W_up','W_dn','H_up','H_dn']:
            mid=round(float(ref[k])*2)*.5
            for h in np.arange(mid-1.5,mid+1.51,refine):rng.add(round(h,2))
        tests=[(label,co,v,seed,mm,ts,2,cfg) for ts in ranges(sorted(rng),10)]
        rows=[r for block in jobs(collect,tests,3) for r in block]
        result+=rows
        cut=trip(rows)
        cuts.append(cut)
        print(cut,flush=True)
        write(prefix+'history_limits.csv',cuts);write(prefix+'history_detail.csv',result)
if __name__=='__main__':main()
