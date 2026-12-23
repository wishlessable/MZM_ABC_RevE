"""C2. Measure coupling to OC when VH falls, independent of the MEn turn-off test.
The full loop's two VH waveforms are applied at 1.2 ms in a smaller test (GO 180 fF,
VALID=0, no controller). Measure terminal differences in a clearly delimited window.
Optional small OC-to-ground load is a sensitivity test, never a part of BiasIC_Main.
"""
from kick_focus import marker,edit,pulse,save_trace
from c2u import update_timer
from envu import *
HEREOUT=D/'diagnostics'/'oc_edge'
def inputs(label,co,temp,vc,vh,extra=0,kind='medium'):
    s,nodes,mos=pulse(('C',co,temp,vc),True)
    assert edit(s,'base',.4,5)==update_timer(s)
    a=edit(s,kind,.4,5)
    assert vh in (3.3,3.135) and vc in (1.8,1.89) and extra in (0,5)
    for key,vec in [('Vdd vdd',[(0,0),(100,vc)]),('Vhh vh',[(0,0),(100,vh),(1200,vh),(1225,2.8)])]:
        a,n=re.subn('(?m)^'+key+' 0 PWL.*$',key+' 0 '+pw(vec),a)
        assert n==1
    a=a.replace(' 3600u 0 ',' 1240u 0 ')
    if extra:a=a.replace('Cload go 0 180f','XProbe oc 0 mimcap_2p0_sin_3ds lt=5u wt=5u mf=1\nCload go 0 180f')
    assert len(mos)==65 and a.count('XBucket')==1 and a.count('XProbe')==bool(extra)
    assert '1240u 0 'in a and 'XBrake hmon 0 'in a
    return a,nodes,mos

def width(t,y,i,level):
    # Connected time interval containing the peak, not the full sum of all excursions.
    q0=np.where(y[:i]<level)[0];q1=np.where(y[i:]<level)[0]
    assert len(q0)>0 and len(q1)>0 and y[i]>=level
    def cross(k):
        return t[k]+(t[k+1]-t[k])*(level-y[k])/(y[k+1]-y[k])
    return cross(i+q1[0]-1)-cross(q0[-1])

def observe(z,ns,mos,k,check=False,save=False):
    markhash=digest(z)[:16]
    file=HEREOUT/(markhash+'.npz')
    if not file.is_file():
        if check:raise FileNotFoundError(str(file))
        file.parent.mkdir(exist_ok=True,parents=True)
        (file.with_suffix('.cir')).write_text(z,encoding='ascii')
        y=run(z,timeout=240,stats={})
        np.savez_compressed(file,data=y)
    assert file.with_suffix('.cir').read_text('ascii')==z
    with np.load(file)as f:y=f['data']
    assert np.all(np.isfinite(y)) and abs(y[-1,0]-.00124)<1.e-12 and y.shape[1]==len(ns)+3
    x=dict(zip(['time']+ns+['idd','ihh'],y.T))
    t=x['time']*1e12
    x['0']=np.zeros_like(t)
    vc=x['vdd'][-1];vh=max(x['vh'])
    def change(k,up=False):
        e=edge(t,x[k],vc/2,up)
        e=e[e>1.2e9]
        assert len(e)==1,(k,e)
        return e[0]
    origin=change('oh');pg=change('pgd');go=change('go')
    good=(t>1120e6)&(t<1200e6)
    assert min(x['go'][good])>.9*vc and max(x['go'][t>1228e6])<.1
    assert origin<pg<go and min(x['oc'][t>1200e6])>.7*vc
    q=(t>origin-3000)&(t<origin+12000)
    a,b=np.flatnonzero(q)[[0,-1]]
    def peak(vec):
        i=a+np.argmax(vec[a:b+1]);assert a<i<b
        return i,float(vec[i])
    m,oc=peak(x['oc'])
    u,late=peak(x['xstart.late'])
    p=x['oc']-x['vdd'];half=width(t,p,m,p[m]/2)
    o=x['oc']-x['xguard.bc']
    r=dict(grid_ps=k,source_id=markhash,oh_us=origin*1e-6,pgd_from_oh_ns=(pg-origin)*.001,
           go_from_oh_ns=(go-origin)*.001,go_since_fall_us=go*1e-6-1200,
           OC_peak_V=oc,OC_excess_mV=p[m]*1e3,OC_peak_at_ps=t[m]-origin,
           OC_halfwidth_ps=half,OC_before_ps=t[m]-t[m-1],OC_after_ps=t[m+1]-t[m],
           BC_at_OC_V=x['xguard.bc'][m],late_peak_V=late,late_at_ps=t[u]-origin,late_before_ps=t[u]-t[u-1],
           late_after_ps=t[u+1]-t[u],OC_measured_GD_V=max(o[a:b+1]),samples=1+b-a)
    centers=[origin,t[m],t[u],pg]
    for cat in ('18','33'):
        for ad,bd,typ in [(1,2,'gs'),(1,0,'gd'),(0,2,'ds'),(1,3,'gb')]:
            seq=[]
            for ins,dev,pp in mos:
                if dev.endswith('3')!=(cat=='33'):continue
                d=np.abs(x[pp[ad]][a:b+1]-x[pp[bd]][a:b+1])
                i=np.argmax(d)
                seq.append((float(d[i]),ins,i+a))
            v,comp,i=max(seq)
            tag='M'+cat+'_'+typ
            r[tag+'_V']=v;r[tag+'_device']=comp;r[tag+'_at_ps']=t[i]-origin
            r[tag+'_left_ps']=t[i]-t[i-1];r[tag+'_right_ps']=t[i+1]-t[i]
            if cat=='18'and k and v>vc+.001:centers.append(t[i])
    if save:
        fields=['vdd','vh','oc','oh','xguard.bc','xguard.xboth.x','xguard.xboth.y','pgd','xstart.late','go']
        save_trace('oc_'+markhash+'.csv',['from_oh_ps']+fields+['oc_minus_bc'],np.column_stack([t[q]-origin]+[x[key][q]for key in fields]+[o[q]]))
    return r,centers
def one(job,check=False):
    label,co,te,v,h,num,kind=job
    z,nodes,mos=inputs(*job)
    aux=set();out=[]
    for k in (0,20,2):
        if not k:source=z
        else:
            ranges=[(int(round(c/k))*k,int(s/k)*k)for c,s in plans]
            for c,s in ranges:aux.update(range(c-s,c+s+1,k))
            source=z.replace('.control\n',marker(aux)+'.control\n')
        row,centers=observe(source,nodes,mos,k,check,k==2)
        attempts=1
        if k:
            # The comparator time can move when the new points are inserted.
            # Retain all parent marks and repeat the same pitch until the
            # measured peaks lie in those windows. Keep the raw trial inputs.
            def covered():
                return all(any(abs(c-center)<span-3*k for center,span in ranges) for c in centers)
            while not covered() and attempts<5:
                fresh=[(int(round(c/k))*k,6500 if k==20 else 550) for c in centers if not any(abs(c-w)<s-3*k for w,s in ranges)]
                if k==20:fresh=[(int(round((centers[0]+2200)/k))*k,9000)]
                for center,span in fresh:aux.update(range(center-span,center+span+1,k))
                ranges.extend(fresh)
                source=z.replace('.control\n',marker(aux)+'.control\n')
                row,centers=observe(source,nodes,mos,k,check,k==2)
                attempts+=1
            assert covered(),(label,num,k,centers,ranges)
        row['grid_attempts']=attempts
        if not check:print(label,k,round(row['OC_excess_mV'],4),round(row['OC_halfwidth_ps'],3),round(row['late_peak_V'],4),row['M18_gs_device'],round(row['M18_gs_V'],5),round(row['M18_ds_V'],5),row['source_id'],flush=True)
        plans=[(centers[0]+2200,6500)] if not k else [(c,325) for c in centers]
        out.append(dict(label=label,co=co,temp_C=te,VDD=v,VH=h,added_OC_MIM_side_um=num,solver=kind,**row))
    row=out[-1]
    assert max(row['OC_before_ps'],row['OC_after_ps'],row['late_before_ps'],row['late_after_ps'])<=2.01
    return out
def point(n):
    return ('tt70low','tt',70,1.8,3.135,n,'medium')
if __name__=='__main__':
    for s in sys.argv[1:]:
        if s=='pilot':one(point(0))
        if s=='pilot5':one(point(5))
        if s=='high':one(('ttcold','tt',-20,1.89,3.3,0,'medium'))

