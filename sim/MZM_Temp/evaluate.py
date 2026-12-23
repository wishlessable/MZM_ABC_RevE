"""Compare fixed and switched calibration using independent replay of measured flag thresholds.
The phase monitor is used for scoring only. The stored words and the fixed compromise code
are derived entirely from the externally observable fitted voltage and measured DC readings.
"""
from grid import *
def mapped(group='wide'):
    l=lut(group)
    table={};cal={}
    for t in ANCHORS:
        cal[t]={(int(x['seed']),float(x['ratio'])):x for x in read(f'{group}_{t}_cal.csv')}
        table[t]={(int(x['seed']),float(x['ratio']),int(x['code'])):x for x in read(f'{group}_{t}_codes.csv')}
    opt={}
    for s,r,ks in l:
        loss=[]
        for k in range(16):
            estimates=[]
            for t in ANCHORS:
                z=cal[t][s,r];v=table[t][s,r,k]
                estimates.append((float(v['sense_V'])-float(z['target_V']))/float(z['ampl_V']))
            loss.append(max(abs(x) for x in estimates))
        opt[s,r]=int(np.argmin(loss))
    return l,cal,table,opt
def evaluate(group='wide',save=True,workers=4):
    l,cal,tb,opt=mapped(group)
    grid([(s,r,(opt[s,r],)) for s,r,_ in l],group,5,workers)
    sr={int(x['seed']):x for x in read('sensor_mc.csv')}
    out=[];ls=[];mark=[];equiv=[]
    for s,r,ks in l:
        sen=sr[s+21000] if group=='wide' else read('sensor_nominal.csv')[0]
        oneK=opt[s,r]
        actual={int(k):fetch(s,r,k,5,group) for k in set((*ks,oneK))}
        for k,f in actual.items():
            for t,j in [(-20,0),(70,-1)]:
                h=tb[t][s,r,k]
                for i,name in enumerate(KEYS):
                    e=np.degrees(f[i,j,1])-90
                    equiv.append(abs(e-float(h[name+'_deg'])))
        flags={dr:(float(sen['W_'+dr]),float(sen['H_'+dr])) for dr in ['up','dn']}
        series={}
        for i,T in enumerate(TEMPS):
            pick=lambda d:ks[int(T>=flags[d][0])+int(T>=flags[d][1])]
            # Covers representative signed offsets, process corners, hysteresis, and either initial state.
            possible=([ks[0]] if T<=15 else [])+([ks[1]] if -10<=T<=60 else [])+([ks[2]] if T>=35 else [])
            E={k:np.degrees(f[:,i,1])-90 for k,f in actual.items()}
            W={k:float(max(abs(v))) for k,v in E.items()}
            modes=dict(hold27=ks[1],compromise=oneK,hot_only=ks[2] if T>=flags['up'][1] else ks[1],
                       up=pick('up'),down=pick('dn'),envelope=max(possible,key=lambda k:W[k]))
            rec=dict(seed=s,ratio=r,temp_C=T,Kc=ks[0],Km=ks[1],Kh=ks[2],sensor_seed=sen['seed'])
            for name,k in modes.items():
                p=int(np.argmax(abs(E[k])))
                rec.update({name+'_K':k,name+'_deg':W[k],name+'_at':KEYS[p]})
                series.setdefault(name,[]).append(W[k])
            out.append(rec)
            if (s,r)==(41143,.475) or group=='primitive':
                mark.append(dict(**rec,**{name+'_'+kind+'_deg':E[k][j] for kind,k in modes.items() for j,name in enumerate(KEYS)}))
        ls.append(dict(seed=s,ratio=r,Kc=ks[0],Km=ks[1],Kh=ks[2],Kcompromise=oneK,
                       **{name+'_max_deg':max(vals) for name,vals in series.items()}))
    assert max(equiv)<.005,max(equiv)
    print(group,'endpoints max difference',max(equiv),'N',len(equiv),flush=True)
    result=[];vsT=[]
    for mode in modes:
        q=max(out,key=lambda z:z[mode+'_deg']);k=mode+'_deg'
        losses=[a[mode+'_max_deg'] for a in ls]
        result.append(dict(mode=mode,groups=len(l),pass_groups=sum(x<=1 for x in losses),fail_temperature_groups=sum(x[k]>1 for x in out),
                max_deg=max(losses),p95_group_deg=np.percentile(losses,95),p50_group_deg=np.median(losses),
                worst_seed=q['seed'],ratio=q['ratio'],temp_C=q['temp_C'],code=q[mode+'_K'],condition=q[mode+'_at'],max_anchor_diff_deg=max(equiv)))
        print(mode,result[-1]['pass_groups'],result[-1]['fail_temperature_groups'],round(max(losses),6),q['seed'],q['ratio'],q['temp_C'],q[mode+'_at'],flush=True)
    for t in TEMPS:
        pr=[x for x in out if x['temp_C']==t]
        vsT.append(dict(temp_C=t,**{md+'_max_deg':max(x[md+'_deg'] for x in pr) for md in modes},**{md+'_fail':sum(x[md+'_deg']>1 for x in pr) for md in modes}))
    if save:
        write(group+'_policy.csv',result);write(group+'_profile.csv',vsT);write(group+'_points.csv',out)
        write(group+'_lookup.csv',ls);write(group+'_sample.csv',mark)
    return ls,result
def dense():
    rows=read('wide_lookup.csv')
    subset=set()
    for md in ['hold27','compromise','up','down','envelope','hot_only']:
        y=sorted(rows,key=lambda z:-float(z[md+'_max_deg']))[:3]
        subset.update((int(j['seed']),float(j['ratio'])) for j in y)
    tasks=[(int(x['seed']),float(x['ratio']),tuple(int(x[key]) for key in ['Kc','Km','Kh','Kcompromise'])) for x in rows if (int(x['seed']),float(x['ratio'])) in subset]
    grid(tasks,step=1,workers=3)
    curve=[]
    for s,r,ks in tasks:
        raw={k:fetch(s,r,k,1) for k in set(ks)}
        for i,t in enumerate(range(-20,71)):
            rawE={k:(np.degrees(d[:,i,1])-90) for k,d in raw.items()}
            W={k:max(abs(e)) for k,e in rawE.items()}
            poss=([ks[0]] if t<=15 else [])+([ks[1]] if -10<=t<=60 else [])+([ks[2]] if t>=35 else [])
            v=dict(seed=s,ratio=r,temp_C=t,Kc=ks[0],Km=ks[1],Kh=ks[2],
                   hold_deg=W[ks[1]],compromise_deg=W[ks[3]],cold_deg=W[ks[0]],hot_deg=W[ks[2]],envelope_deg=max(W[k] for k in poss),
                   hold_075=rawE[ks[1]][3],hot_075=rawE[ks[2]][3],cold_075=rawE[ks[0]][3])
            curve.append(v)
    write('dense_detail.csv',curve)
    print(len(subset),'1C points worst envelope',max(x['envelope_deg'] for x in curve),'worst compromise',max(x['compromise_deg'] for x in curve))
if __name__=='__main__':
    evaluate('primitive')
    evaluate()
    dense()
