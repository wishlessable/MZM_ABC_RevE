"""Transient terminal checks of the switched reference in IcWait, with and without extra capacitance.
Use the exact supply_check test. Observe real time points, not a resampled depiction.
"""
from supply_check import *
import supply_check
opts={
 'base':None,
 'medium':('1u','2e-15','1e-4'),
 'fine':('1u','2e-16','3e-5'),
 'tight':('0.5u','2e-17','1e-5'),
 'dense':('0.25u','2e-17','1e-5')}
def edit(z,kind,width=.0,side=0):
    tag='MStop foot gob 0 0 nch W=2U L=0.6U'
    assert z.count(tag)==1
    if width:
        z=z.replace(tag,f'MStop foot gob 0 0 nch W={width:g}U L=0.6U')
    if side:
        assert 4<=side<=30
        z=z.replace('.ends IcWait',f'XBucket foot 0 mimcap_2p0_sin_3ds lt={side:g}u wt={side:g}u mf=1\n.ends IcWait')
    if opts[kind]:
        dt,ch,rel=opts[kind]
        assert 'tran 1u 3600u 0 1u uic' in z
        z=z.replace('chgtol=2e-14 trtol=1 abstol=1e-10',f'chgtol={ch} trtol=1 abstol=1e-11 reltol={rel}')
        z=z.replace('tran 1u 3600u 0 1u uic',f'tran {dt} 3600u 0 {dt} uic')
    return z
def test(q):
    design,co,tm,vd,kind,width,cap=q
    job=q[:4]
    z,nodes,mos=pulse(job,True)
    z=edit(z,kind,width,cap)
    x=simulate(z,'rail_stress',['time']+nodes+['idd','ihh'])
    t=x['time']*1e6;x['0']=np.zeros_like(t)
    foot=x['xstart.foot'];gate=x['pgd'];gob=x['xstart.gob']
    go=edge(t,x['go'],.5*vd);pg=edge(t,gate,.5*vd)
    assert len(go)==len(pg)==2 and all(go-pg>=100)
    vgs=gate-foot
    ix=np.argmax(abs(vgs))
    assert 1<ix<len(t)-2
    result=dict(variant=design,corner=co,temp_C=tm,VDD=vd,kind=kind,width_um=width or 2,foot_MIM_um=cap,
                first_us=go[0],second_us=go[1],pg1_us=pg[0],pg2_us=pg[1],Vgs_pk_V=vgs[ix],Vgd_pk_V=max(abs(gate-x['xstart.gated'])),
                nearest_GO_us=go[np.argmin(abs(go-t[ix]))],t_pk_us=t[ix],pre_step_ns=(t[ix]-t[ix-1])*1000,post_step_ns=(t[ix+1]-t[ix])*1000,
                foot_pk_V=foot[ix],PGD_pk_V=gate[ix],GOB_pk_V=gob[ix],samples=len(t),file=digest(z)[:16])
    for seq,base in enumerate(go,1):
        k=(abs(t-base)<.05);u=t[k];p=vgs[k]
        result['vgs'+str(seq)]=max(p)
        result['peak_step'+str(seq)+'_ps']=(u[np.argmax(p)]-u[np.argmax(p)-1])*1e6 if np.argmax(p)>0 else np.nan
        result['points'+str(seq)]=int(k.sum())
    for a,b,key in [(1,2,'gs'),(1,0,'gd'),(0,2,'ds'),(1,3,'gb')]:
        vv,xid,tt=max((float(np.max(abs(x[p[a]]-x[p[b]]))),n,float(t[np.argmax(abs(x[p[a]]-x[p[b]]))])) for n,typ,p in mos if not typ.endswith('3'))
        result.update({'max_'+key:vv,'mos_'+key:xid,'time_'+key:tt})
    if job==('C','tt',-20,1.89) or kind=='dense':
        cuts=['pgd','xstart.foot','xstart.gated','xstart.gob','go','waitn']
        for i,at in enumerate(go,1):
            w=(t>=at-.03)&(t<=at+.12)
            data=np.column_stack([(t[w]-at)*1e3]+[x[k][w]for k in cuts]+[vgs[w]])
            save_trace('kick_'+result['file']+'_'+str(i)+'.csv',['from_go_ns']+cuts+['men_gs'],data)
    print(q,'Vgs',round(vgs[ix],6),'foot',round(foot[ix],6),'step ps',round(result['pre_step_ns']*1e3,3),'top',result['mos_gs'],round(result['max_gs'],6),flush=True)
    return result
BASE=('C','tt',-20,1.89)
def samples(s):
    if s=='grid':return [(*BASE,k,0,0) for k in opts]
    if s=='shape':return [(*BASE,'fine',w,c)for w,c in [(0,4),(0,5),(0,7),(0,10),(.4,0),(.6,0),(.4,4),(.6,4)]]
    if s=='points':
        return [(v,co,t,1.89,k,0,0)for (v,co,t),k in itertools.product([('A','ss',27),('A','sf',27),('B','fs',27),('A','tt',70)],('base','fine'))]
    raise KeyError(s)
if __name__=='__main__':
    for name in sys.argv[1:]:
        r=execute(test,samples(name),'results/kick_'+name,1,1)

