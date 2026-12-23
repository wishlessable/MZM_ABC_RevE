"""Frozen new design and guard bands. Validation seeds were not used for resistor selection."""
from independent import *
VAL=list(range(60300,60428))
GROUPS=['training','independent','validation']
# Covers both histories plus process/voltage and mismatch scatter, counted in degree C.
# At overlapping points, the larger of the errors in both legal bands is used.
LIMITS=(-9.,6.,34.,48.)
def source(g):
    return read('wide_multilight.csv' if g=='training' else g+'_words.csv')
def choices(row,steps=5,limits=LIMITS,thresholds=(1.4,43.9,-4.5,38.4)):
    s,r=int(row['seed']),float(row['ratio'])
    keys=['Kc','Km','Kh','Kfix','oldKc','oldKm','oldKh']
    ks=tuple(int(row[k]) for k in keys)
    err={k:np.degrees(fetch(s,r,k,steps)[:,:,1])-90 for k in set(ks)}
    tc=np.arange(-20,70.01,steps)
    out=[]
    for i,t in enumerate(tc):
        C,D,H,J=limits
        val=lambda k:np.max(abs(err[k][:,i]))
        def sched(j,w,h):return ks[j+int(t>=w)+int(t>=h)]
        def guard(j):
            opts=([ks[j]] if t<=D else [])+([ks[j+1]] if C<=t<=J else [])+([ks[j+2]] if t>=H else [])
            return max(opts,key=val)
        wu,hu,wd,hd=thresholds
        sel=dict(fixed1=ks[5],fixed3=ks[1],compromise3=ks[3],first_up=sched(0,5.95,51.15),first_down=sched(0,.15,45.65),
                 up1=sched(4,wu,hu),down1=sched(4,wd,hd),guard1=guard(4),hot3=ks[1+int(t>=hu)],
                 up3=sched(0,wu,hu),down3=sched(0,wd,hd),guard3=guard(0))
        entry=dict(seed=s,ratio=r,temp_C=t,Kc=ks[0],Km=ks[1],Kh=ks[2])
        for md,k in sel.items():
            a0=abs(err[k][:,i])
            entry.update({md+'_K':k,md+'_deg':max(a0),md+'_at':KEYS[int(np.argmax(a0))]})
        out.append(entry)
    avg=dict(seed=s,ratio=r,Kc=ks[0],Km=ks[1],Kh=ks[2],Kfix=ks[3],K1=ks[5])
    for md in sel:avg[md+'_deg']=max(q[md+'_deg'] for q in out)
    return out,avg
def stats(g,pts,rows):
    sums=[]
    for key in [k for k in rows[0] if k.endswith('_deg')]:
        md=key[:-4];bad=max(pts,key=lambda z:z[key]);metric=np.array([q[key] for q in rows])
        row=dict(group=g,policy=md,n=len(rows),passed=sum(metric<=1),failed_temp=sum(x[key]>1 for x in pts),
                 max_deg=max(metric),p95_deg=np.percentile(metric,95),p50_deg=np.percentile(metric,50),
                 worst_seed=bad['seed'],ratio=bad['ratio'],temp_C=bad['temp_C'],code=bad[md+'_K'],condition=bad[md+'_at'])
        sums.append(row)
        if md in ['fixed1','fixed3','up3','down3','guard3','guard1']:
            print(g,md,len(rows),row['passed'],round(row['max_deg'],6),bad['seed'],bad['ratio'],bad['temp_C'],flush=True)
    return sums
def assess(g):
    rows=source(g)
    vals=[choices(q) for q in rows]
    q=[x for s,_ in vals for x in s];r=[row for _,row in vals]
    write('v2_'+g+'_detail.csv',q);write('v2_'+g+'_score.csv',r)
    out=stats(g,q,r)
    write('v2_'+g+'_stats.csv',out)
    return q,r,out
def final_grid():
    z=[];s=[];summary=[]
    for g in GROUPS:
        d,r,table=assess(g)
        z+=d;s+=r;summary+=table
    summary.extend(stats('combined',z,s))
    write('v2_summary.csv',summary)
    by=[]
    for t in TEMPS:
        q=[x for x in z if x['temp_C']==t]
        by.append(dict(temp_C=t,**{key:max(x[key] for x in q) for key in s[0] if key.endswith('_deg')}))
    write('v2_profile.csv',by)
def verify_data():
    start=time.time()
    prepare(VAL,workers=5,group='validation')
    print('Validation grid done in',round(time.time()-start,1),'s',flush=True)
    final_grid()
if __name__=='__main__':verify_data()
