"""Prospective validation on a disjoint TSMC18 mismatch stream.
The three light levels, band policy, and heater-fit method were fixed before replay.
Calibration files here contain no hidden optical phase.
"""
from multilight import choose,FL
from grid import *
HSEEDS=list(range(51700,51828))
PATH=D/'cache'/'independent';PATH.mkdir(parents=True,exist_ok=True)
def take(job):
    temp,ss=job
    path=PATH/f'anchor{temp}_{ss[0]}_{len(ss)}.npz'
    if path.is_file():return
    deck=deckcal('wide',temp)
    cases=[]
    for ratio in RATIOS:
        cases.append((f'alter vratio={ratio:g}\nalter vfactor=1\nalter voff=0\nalter vtest=1\ndc Vset .9 1.25 .005','v(vh,hd) i(vhh) v(sense)'))
        for f in FL:
            cases.append((f'alter vtest=0\nalter vfactor={f:g}\ndc Vcode 0 15 1','v(vh,hd) i(vhh) v(sense)'))
    try:
        packs,_=batch(deck,cases,ss,300)
    except RuntimeError:
        packs,_=batch(deck.replace('.control','.options itl1=350 itl2=180\n.control'),cases,ss,400)
    sweeps=np.stack([np.stack(case[::4]) for case in packs])
    codes=np.stack([np.stack([v for j,v in enumerate(case) if j%4]) for case in packs]).reshape(len(ss),3,3,16,4)
    assert sweeps.shape==(len(ss),3,71,4)
    assert np.all(codes[:,:,:,:,0]==np.arange(16))
    np.savez_compressed(path,scans=sweeps,codes=codes,ids=ss,ratios=RATIOS,levels=FL)
def getdata(t,ss):
    cell=np.load(PATH/f'anchor{t}_{ss[0]}_{len(ss)}.npz')
    assert list(cell['ids'])==ss
    return cell['scans'],cell['codes']
def pack(ss):
    traces,powers=zip(*[getdata(t,ss) for t in ANCHORS])
    scans=np.stack(traces)
    volt=np.stack(powers)
    P=-1e3*volt[:,:,:,:,:,1]*volt[:,:,:,:,:,2]
    rows=[];allcal=[]
    for j,seed in enumerate(ss):
        for a0,r in enumerate(RATIOS):
            fs=[];old=[]
            for i,t in enumerate(ANCHORS):
                v=scans[i,j,a0]
                p=-1000*v[:,1]*v[:,2]
                assert np.min(np.diff(p))>0
                f=fit(p,v[:,3])
                fmt,span=select(f,volt[i,j,a0,1,:,3])
                fs.append(f);old.append(fmt)
                allcal.append(dict(seed=seed,ratio=r,temp_C=t,Knom=fmt,in_span=span,**f))
            new,fix,projection=choose(fs,P[:,j,a0])
            rows.append(dict(seed=seed,ratio=r,Kc=new[0],Km=new[1],Kh=new[2],Kfix=fix,oldKc=old[0],oldKm=old[1],oldKh=old[2],projected_single=max(abs(projection[:,:,fix]).ravel())))
    return rows,allcal
def check():
    for t in ANCHORS:take((t,[41143]))
    test,_=pack([41143])
    for q in test:
        baseline=next(x for x in read('wide_multilight.csv') if int(x['seed'])==q['seed'] and float(x['ratio'])==q['ratio'])
        assert all(str(q[key])==baseline[key] for key in ['Kc','Km','Kh','Kfix','oldKc','oldKm','oldKh'])
    print('Training sample reproduced',test[0],flush=True)
def prepare(seeds=HSEEDS,workers=6,group='independent'):
    start=time.time()
    chunks=ranges(seeds,3)
    for t in ANCHORS:
        for part in ranges(chunks,12):
            jobs(take,[(t,ss) for ss in part],workers)
            print('Anchors',t,part[-1][-1],int(time.time()-start),'s',flush=True)
    vals=jobs(pack,chunks,3)
    words=[x for z,c in vals for x in z];cal=[x for z,c in vals for x in c]
    write(group+'_cal.csv',cal);write(group+'_words.csv',words)
    print('Outside range',sum(not bool(x['in_span']) for x in cal),'maximum fit residual',max(x['fit_rms_uV'] for x in cal),flush=True)
    items=[(x['seed'],x['ratio'],tuple(x[k] for k in ['Kc','Km','Kh','Kfix','oldKm','oldKc','oldKh'])) for x in words]
    grid(items,'wide',5,workers)
def grade(rows=None,group='independent'):
    if rows is None:rows=read(group+'_words.csv')
    out=[];detail=[];sums=[]
    for row in rows:
        se,r=int(row['seed']),float(row['ratio'])
        ks=tuple(int(row[k]) for k in ['Kc','Km','Kh','Kfix','oldKc','oldKm','oldKh'])
        err={k:np.degrees(fetch(se,r,k)[:,:,1])-90 for k in set(ks)}
        last=[]
        for i,t in enumerate(TEMPS):
            # Rising/falling approximate the direction-specific nominal comparator test.
            def sel(j):return ks[j] if t<6 else (ks[j+1] if t<51.2 else ks[j+2])
            def bounds(j):
                possible=([ks[j]] if t<=15 else [])+([ks[j+1]] if -10<=t<=60 else [])+([ks[j+2]] if t>=35 else [])
                return max(possible,key=lambda k:max(abs(err[k][:,i])))
            mix=dict(fixed1=ks[5],switched1=sel(4),bounds1=bounds(4),fixed3=ks[1],compromise3=ks[3],up3=sel(0),
                     down3=ks[int(t>=.2)+int(t>=45.7)],hot3=ks[1+int(t>=51.2)],bounds3=bounds(0))
            info=dict(seed=se,ratio=r,temp_C=t)
            for md,k in mix.items():
                groupE=abs(err[k][:,i])
                info.update({md+'_K':k,md+'_deg':max(groupE),md+'_at':KEYS[int(np.argmax(groupE))]})
            last.append(info)
        detail.extend(last)
        out.append(dict(**row,**{md+'_deg':max(z[md+'_deg'] for z in last) for md in mix}))
    write(group+'_score.csv',out);write(group+'_detail.csv',detail)
    for md in mix:
        k=md+'_deg'
        worst=max(detail,key=lambda v:v[k]);vv=[x[k] for x in out]
        z=dict(policy=md,n_groups=len(out),n_good=sum(q<=1 for q in vv),failed_temps=sum(q[k]>1 for q in detail),max_deg=max(vv),p95_deg=np.percentile(vv,95),seed=worst['seed'],ratio=worst['ratio'],temp_C=worst['temp_C'],code=worst[md+'_K'],condition=worst[md+'_at'])
        sums.append(z);print(group,z,flush=True)
    write(group+'_summary.csv',sums)
    return out
if __name__=='__main__':
    check()
    grade(read('wide_multilight.csv'),'training')
    prepare();grade()
