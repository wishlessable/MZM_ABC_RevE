"""Forced-state trip curves and PNP transfer. Actual regenerative behavior checked in history.py."""
from select_sensor import *
SEL=B
# The 3-flux design uses the same total available ladder length.
FINAL=replace(B,top=426,mid=126,bot=4825.5)
def runone(job):
    group,ss,co,vdd,cfg=job
    bench=bare(cfg,co,vdd=vdd,mc=(group=='mc'),openfb=True)+CTRL
    # Cases in order: cold, mid, hot. Both inputs to the analog comparators remain attached.
    tests=[]
    for w,h in [(0,0),(1,0),(1,1)]:
        tests.append((f'alter vfw={w*vdd:g}\nalter vfh={h*vdd:g}\ndc temp -20 70 0.5',VEC))
    # Bias the initial Newton iteration near the actual active region if the
    # high gain comparator needs homotopy. No nodes are held during measurement.
    for ns in ['.nodeset v(ea)=.70 v(eb)=.63 v(tpg)=1.25 v(tsw)=1.19 v(tsh)=1.19 v(trw)=.34 v(trh)=.34',
               '', '.nodeset v(tpg)=1.25 v(tow)=.6 v(toh)=.6']:
        try:
            recs,m=batch(bench.replace('.control',ns+'\n.control'),tests,ss)
            break
        except RuntimeError as exc:
            if 'gmin' not in str(exc) or 'v(tow)' in ns:raise
    out=[];raw=[]
    for seed,rr in zip(ss,recs):
        four=extract(rr,vdd)
        assert four[1]<four[0]<four[3]<four[2],(job,four)
        stats=dict(group=group,seed=seed,corner=co,VDD=vdd,W_up=four[0],W_dn=four[1],H_up=four[2],H_dn=four[3],Whyst=four[0]-four[1],Hhyst=four[2]-four[3])
        xx=rr[0][:,0]
        up=(xx>=four[0]).astype(int)+(xx>=four[2]).astype(int)
        dn=(xx>=four[1]).astype(int)+(xx>=four[3]).astype(int)
        cube=np.stack(rr)
        uv=cube[up,np.arange(len(up))]
        dv=cube[dn,np.arange(len(dn))]
        stats.update(min_rail_margin_V=min(np.min(abs(uv[:,5:7]-.5*vdd)),np.min(abs(dv[:,5:7]-.5*vdd))),peak_uW=max(max(-uv[:,-1]),max(-dv[:,-1]))*vdd*1e6)
        for mode,x in zip(('cold','room','hot'),ANCHORS):
            line=uv[np.argmin(abs(xx-x))]
            stats[mode+'_uW']=-line[-1]*vdd*1e6
            stats[mode+'_dV_mV']=1e3*(line[1]-line[2])
        out.append(stats);raw.append(np.column_stack([xx,uv[:,1:-1],uv[:,-1]*-1e6*vdd,dv[:,1:-1],dv[:,-1]*-1e6*vdd]))
    return out,raw
def screen(scope,jb,workers=4,prefix=''):
    st=time.time()
    packs=jobs(runone,jb,workers)
    rows=[r for f,_ in packs for r in f];arr=np.stack([x for _,q in packs for x in q])
    delta=arr[:,:,1]-arr[:,:,2]
    dn=arr[:,:,10]-arr[:,:,11]
    tt=arr[0,:,0];at=np.argmin(abs(tt-27))
    # Common typ slope from anchored nominal sensor. Calibration corrects offset or both gain and offset.
    r=read(prefix+'sensor_nominal.csv')[0] if scope!='nominal' else rows[0]
    k=(float(r['hot_dV_mV'])-float(r['cold_dV_mV']))/90000
    mids=[r for r in rows if r['VDD']==1.8]
    for i,row in enumerate(rows):
        same=next(x for x in mids if x['corner']==row['corner'] and x['seed']==row['seed'])
        base=float(same['room_dV_mV'])*1e-3;lo=float(same['cold_dV_mV'])*1e-3;hi=float(same['hot_dV_mV'])*1e-3
        row['one_point_max_C']=max(float(np.max(np.abs((vd[i]-base)/k+27-tt))) for vd in (delta,dn))
        row['two_point_max_C']=max(float(np.max(np.abs((vd[i]-lo)/(hi-lo)*90-20-tt))) for vd in (delta,dn))
        row['min_step_uV']=min(float(np.min(np.diff(vd[i]))*1e6) for vd in [delta,dn])
        row['PTAT_uV_K']=(delta[i,-1]-delta[i,0])*1e6/90
    write(prefix+'sensor_'+scope+'.csv',rows)
    cols=['temp_C']+[dir+'_'+node for dir in ['up','dn'] for node in 'ea_V eb_V tw_V th_V warm_V hot_V tow_V toh_V uW'.split()]
    np.savez_compressed(D/f'{prefix}sensor_{scope}.npz',traces=arr,columns=cols)
    if scope=='nominal':savecsv(prefix+'sensor_curve.csv',arr[0],','.join(cols))
    print(scope,len(rows),round(time.time()-st,2),'s')
    for key in ['W_up','W_dn','H_up','H_dn','Whyst','Hhyst','room_uW','peak_uW','PTAT_uV_K','one_point_max_C','two_point_max_C','min_step_uV']:
        y=np.array([x[key] for x in rows])
        print(key,'min/mean/max',np.round([y.min(),y.mean(),y.max()],4),flush=True)
if __name__=='__main__':
    screen('nominal',[('nominal',[10],'tt',1.8,SEL)])
    screen('pvt',[('pvt',[10],c,v,SEL) for c in CORNERS for v in [1.71,1.8,1.89]])
    screen('mc',[('mc',ss,'tt',1.8,SEL) for ss in ranges(list(range(62100,62228)),4)])
