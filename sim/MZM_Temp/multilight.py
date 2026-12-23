"""Compare external calibration procedures. Only observed heater I*V and a fitted null enter K.
For each calibration temperature keep the nominal-light scan and repeat the 16-code power
measurements at 75% and 115% light. Drift is zero throughout these extra calibration measurements.
"""
from evaluate import *
RDIR=D/'cache'/'mlight';RDIR.mkdir(exist_ok=True,parents=True)
FL=[.75,1.,1.15]
def reads(job):
    mode,t,seeds=job
    path=RDIR/(mode+f'_T{t}_s{seeds[0]}_n{len(seeds)}.npz')
    if not path.exists():
        deck=deckcal(mode,t)
        cmds=[]
        for r in RATIOS:
            for f in FL:
                cmds.append((f'alter vratio={r:g}\nalter vfactor={f:g}\nalter voff=0\nalter vtest=0\ndc Vcode 0 15 1','v(vh,hd) i(vhh) v(sense)'))
        rec,_=batch(deck,cmds,seeds,300)
        data=np.stack([np.stack(z) for z in rec])
        assert np.max(abs(data[:,:,:,0]-np.arange(16)))==0
        np.savez_compressed(path,traces=data.reshape(len(seeds),3,3,16,4))
    return np.load(path,allow_pickle=False)['traces']
def measure(mode,nworkers=4):
    start=time.time()
    sam=[38010] if mode=='primitive' else SEEDS
    for t in ANCHORS:
        pack=jobs(reads,[(mode,t,h) for h in ranges(sam,4)],nworkers)
        ds=np.vstack(pack).reshape(-1,3,16,4)
        print(mode,t,ds.shape,round(time.time()-start,1),flush=True)
        cal=read(mode+f'_{t}_cal.csv')
        test=read(mode+f'_{t}_codes.csv')
        code=[]
        for a0,(s,r,k),q in zip(ds,lut(mode),cal):
            assert int(q['seed'])==s and float(q['ratio'])==r
            U=a0[:,:,1];mA=-a0[:,:,2]*1e3;power=U*mA
            for i in range(16):
                code.append(dict(seed=s,ratio=r,temp_C=t,code=i,**{'mW_'+str(int(f*100)):p for f,p in zip(FL,power[:,i])}))
        check=max(abs(float(row['power_mW'])-v['mW_100']) for row,v in zip(test,code))
        assert check<1e-4,check
        write(mode+f'_{t}_mlpower.csv',code)
        np.savez_compressed(D/(mode+f'_{t}_mlraw.npz'),traces=ds,keys=['code','Vheater_V','Isource_A','sense_V'],flux=FL)
def choose(anchors,powers):
    q=np.array([float(row['quadrature_mW']) for row in anchors])[:,None,None]
    ppi=np.array([float(row['fit_Ppi_mW']) for row in anchors])[:,None,None]
    dev=(powers-q)*180/ppi
    # code from minimax error per-temperature or across all temperatures
    per=tuple(map(int,np.argmin(np.max(np.abs(dev),axis=1),axis=-1)))
    fixed=int(np.argmin(np.max(np.abs(dev),axis=(0,1))))
    return per,fixed,dev
def load(mode='wide'):
    keys=lut(mode)
    ca=[read(mode+f'_{t}_cal.csv') for t in ANCHORS]
    data=np.stack([np.load(D/(mode+f'_{t}_mlraw.npz'))['traces'] for t in ANCHORS])
    p=-1e3*data[:,:,:,:,1]*data[:,:,:,:,2]
    idx=[]
    for i,(s,r,ks) in enumerate(keys):
        cl=[a[i] for a in ca]
        assert all((s,r)==(int(z['seed']),float(z['ratio'])) for z in cl)
        per,fixed,d=choose(cl,p[:,i])
        idx.append((s,r,ks,per,fixed,d))
    return idx
def assess(mode,nworkers=3):
    idx=load(mode)
    grid([(s,r,(*new,fix)) for s,r,old,new,fix,d in idx],mode,5,nworkers)
    sr={int(x['seed']):x for x in read('sensor_mc.csv')}
    scores=[];agg=[];envelope=[]
    for s,r,old,new,fix,d in idx:
        sen=sr[s+21000] if mode=='wide' else read('sensor_nominal.csv')[0]
        cubes={int(k):np.degrees(fetch(s,r,k,5,mode)[:,:,1])-90 for k in set((*old,*new,fix))}
        xs=[]
        for i,t in enumerate(TEMPS):
            pick=lambda dr:new[int(t>=float(sen['W_'+dr]))+int(t>=float(sen['H_'+dr]))]
            poss=([new[0]] if t<=15 else [])+([new[1]] if -10<=t<=60 else [])+([new[2]] if t>=35 else [])
            sel=dict(hold_27=new[1],single=fix,up=pick('up'),down=pick('dn'),hot_only=new[1+int(t>=float(sen['H_up']))],
                     env=max(poss,key=lambda k:max(abs(cubes[k][:,i]))))
            x=dict(seed=s,ratio=r,temp_C=t,Kc=new[0],Km=new[1],Kh=new[2],Kfix=fix)
            for name,k in sel.items():
                x[name+'_deg']=max(abs(cubes[k][:,i]))
                x[name+'_code']=k
            xs.append(x)
        scores.extend(xs)
        agg.append(dict(seed=s,ratio=r,Kc=new[0],Km=new[1],Kh=new[2],Kfix=fix,oldKc=old[0],oldKm=old[1],oldKh=old[2],
                        **{name+'_deg':max(x[name+'_deg'] for x in xs) for name in sel},projected_fix_deg=max(abs(d[:,:,fix]).ravel())))
        envelope.append(np.stack([np.max(abs(cubes[k]),axis=0) for k in new]))
    write(mode+'_multilight.csv',agg)
    write(mode+'_multilight_points.csv',scores)
    sums=[]
    for name in sel:
        k=name+'_deg'
        a0=max(scores,key=lambda x:x[k])
        sums.append(dict(mode=name,pass_groups=sum(z[k]<=1 for z in agg),max_deg=a0[k],worst_seed=a0['seed'],ratio=a0['ratio'],temp_C=a0['temp_C'],K=a0[name+'_code'],p95_deg=np.percentile([z[k] for z in agg],95)))
        print(mode,sums[-1],flush=True)
    write(mode+'_multilight_summary.csv',sums)
    write(mode+'_multilight_bound.csv',[dict(temp_C=t,cold_deg=c,mid_deg=m,hot_deg=h) for t,c,m,h in zip(TEMPS,*np.max(np.stack(envelope),axis=0))])
if __name__=='__main__':
    for group in ['primitive','wide']:
        measure(group)
        assess(group)
