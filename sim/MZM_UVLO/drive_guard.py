"""Screen both directions with complete turn-on, loss of one rail, and recovery.
All measurements refer to the actual samples of the native ngspice binary files.
This is not an electrical rating check. The GO load, disabled brake and thermal integrator
boundary conditions are deliberately held identical in each pair.
"""
from trunc_u import batch
from measure_u import raw,mean
from drive_u import *
from guard_edge import width
P=D/'diagnostics'/'drive_guard'
VAR={'C2':(2,2,2,1,2,1),'D':(4,.4,.6,1,6,1),'S':(2,.4,.6,1,6,1),'W':(4,.4,.6,1,2,1)}
def spec(co,te,v,h,rail,version,level='medium',ticks=None):
    z,nodes,mos=circuit(VAR[version],tc(co,te,v,h,level))
    assert rail in ('vh','vdd')
    a=[(0,0),(100,v)]
    b=[(0,0),(100,h)]
    if rail=='vh':b+=[(1200,h),(1225,2.8),(1320,2.8),(1345,h)]
    else:a+=[(1200,v),(1220,1.71),(1320,1.71),(1340,v)]
    for lead,vec in [('Vdd vdd',a),('Vhh vh',b)]:
        z,n=re.subn('(?m)^'+lead+' 0 PWL.*$',lead+' 0 '+pw(vec),z)
        assert n==1
    prefix=z.split('.control\n')[0]
    nets=' '.join('v('+n+')' for n in nodes)+' i(vdd) i(vhh)'
    if ticks:prefix+=marker(ticks)
    src=prefix+'.control\nset filetype=binary\nsave '+nets+'\ntran 1u 2400u 0 1u uic\nwrite custom#run#.plot '+nets+'\nquit\n.endc\n.end\n'
    return src,nodes,mos
def decode(n,mos,job):
    co,te,v,h,rail,variant,level=job
    x=raw(n,P);t=x['time_s'];x['0']=np.zeros_like(t)
    assert np.all(np.diff(t)>=0)and abs(t[-1]-.0024)<1.e-13 and all(np.isfinite(a).all() for a in x.values())
    assert abs(max(x['vdd'])-v)<1e-7 and abs(max(x['vh'])-h)<1.e-7
    tm=t*1e6;ps=tm*1e6
    e=lambda k,up=True:edge(tm,x[k]-.5*x['vdd'],0,up)
    evt=lambda k,up=True:e(k,up)[e(k,up)>1100]
    target,still=('oc','oh') if rail=='vdd'else ('oh','oc')
    r=dict(device=variant,co=co,temp_C=te,VDD=v,VH=h,fall=rail,options=level,run=n,points=len(t),
           go_up=len(e('go')),pgd_up=len(e('pgd')),go_down=len(evt('go',False)),pgd_down=len(evt('pgd',False)))
    vdd=x['vdd'];vh=x['vh']
    def chk(z):
        return len(evt(z,False))==1 and len(evt(z))==1
    no_other=len(evt(still,False))==len(evt(still))==0 and min((x[still]/np.maximum(vdd,.1))[tm>1100])>.7
    ok=(chk(target)and chk('go')and chk('pgd')and no_other
        and min(x['go'][(tm>1100)&(tm<1200)])>.95*v and min(x['go'][tm>2375])>.95*v)
    pg0=edge(tm,x['pgd'],v/2);go0=edge(tm,x['go'],v/2)
    correct=bool(ok and len(pg0)==len(go0)==2)
    r.update(two_valid_cycles=correct,other_rail_stable=bool(no_other))
    if not correct:
        print('Edge count',n,{a:(e(a),evt(a,False))for a in ('oc','oh','pgd','go')},flush=True)
        return r,None
    origin=evt(target,False)[0];restored=evt(target)[0]
    assert 1200<origin<1235 and 1320<restored<1360
    mw=-(x['i(vdd)']*vdd+x['i(vhh)']*vh)*1e6
    r.update(first_pg_us=pg0[0],first_go_us=go0[0],timer0_us=go0[0]-pg0[0],
             threshold_fall_V=np.interp(origin,tm,x[rail]),threshold_rise_V=np.interp(restored,tm,x[rail]),
             detect_us=origin-1200,pg_off_us=evt('pgd',False)[0]-1200,go_off_us=evt('go',False)[0]-1200,
             reset_ns=(evt('go',False)[0]-origin)*1e3,go_after_power_us=go0[1]-(1340 if rail=='vdd'else 1345),
             timer1_us=go0[1]-pg0[1],initial_after_power_us=go0[0]-100,pre_uW=mean(tm,mw,1120,1199),late_uW=mean(tm,mw,2340,2399),
             while_go_max_V=max(x['go'][(tm>1240)&(tm<1320)]),while_waitn_max_V=max(x['waitn'][(tm>1240)&(tm<1320)]))
    r['functional']=bool(min(r['go_after_power_us'],r['initial_after_power_us'])>100 and r['while_go_max_V']<.01 and r['while_waitn_max_V']<.01 and r['detect_us']<r['pg_off_us']<r['go_off_us'])
    cntr={'fall':origin*1e6,'rise':restored*1e6}
    def terminals(window):
        i,j=np.flatnonzero(window)[[0,-1]]
        mx=[]
        for label,kind,pp in mos:
            if kind.endswith('3'):continue
            for k,u,w in [('gs',1,2),('gd',1,0),('ds',0,2),('gb',1,3)]:
                seg=abs(x[pp[u]][i:j+1]-x[pp[w]][i:j+1])
                m=np.argmax(seg)
                mx.append((float(seg[m]),label,k,i+m))
        return max(mx)
    def stats_at(m):
        return max(ps[m]-ps[m-1],ps[m+1]-ps[m]) if 0<m<len(t)-1 else None
    for name,anchor in cntr.items():
        window=(ps>anchor-3000)&(ps<anchor+12000)
        st=ps-anchor
        y=x[still]-vdd
        ii=np.flatnonzero(window);m=ii[np.argmax(y[ii])];j=ii[np.argmin(y[ii])]
        peak,dev,typ,l=terminals(window)
        r.update({name+'_us':anchor*1e-6,name+'_max_V':peak,name+'_worst':dev,name+'_term':typ,
                  name+'_at_ps':st[l],name+'_step_ps':stats_at(l),name+'_still_V':x[still][m],
                  name+'_over_mV':y[m]*1e3,name+'_under_mV':y[j]*1e3,name+'_oc_step_ps':stats_at(m),
                  name+'_halfwidth_ps':width(ps,y,m,y[m]*.5)if y[m]>.0005 else None,
                  name+'_late_V':max(x['xstart.late'][window]),name+'_rawok_V':max(x['xguard.xboth.rawok'][window])})
    r.update(fully_qualified=bool(correct and r['functional']))
    return r,cntr
def sample(job,ticks=None,check=False):
    s,ns,mos=spec(*job,ticks=ticks)
    name='Guard_'+digest(s)[:16]
    status=batch(name,s,check,300,P,False)
    assert status=='complete',(name,status,job)
    a,cntr=decode(name,mos,job)
    a.update(source_sha=digest(s),raw_sha=digest((P/(name+'_run.raw')).read_bytes()))
    return a,cntr
def trial(job,check=False,fine=False,pitch=2):
    ticks=set()
    first,h=sample(job,None,check)
    assert h is not None,(job,first)
    a=[first]
    for dt in ((20,pitch) if fine else (20,)):
        for attempt in range(4):
            for idx,center in h.items():
                if dt==20:
                    base=int(round(center/dt))*dt
                    ticks.update(range(base-4000,base+13001,dt))
                else:
                    for base in (center,center+a[-1][idx+'_at_ps']):
                        c=int(round(base/dt))*dt
                        ticks.update(range(c-550,c+551,dt))
            item,h=sample(job,ticks,check)
            assert h is not None
            if all(item[ix+'_step_ps'] and item[ix+'_step_ps']<=dt*1.1 and (ix!='fall' or item['fall_oc_step_ps']<=dt*1.1) for ix in ('rise','fall')):break
        else:
            print('Check coverage',job,item['fall_step_ps'],item['rise_step_ps'],item['fall_oc_step_ps'],flush=True)
        a.append(item)
    out=a[-1]
    r=dict(**out,refined_step=dt,coarse_id=a[0]['run'],mid_id=a[1]['run'],
           max_gap_ps=max(out[q+'_step_ps'] for q in ('fall','rise')),delta_last_mV=max(abs(a[-1][k+'_max_V']-a[-2][k+'_max_V'])*1.e3 for k in ('fall','rise')),
           delta_last_ov_mV=abs(a[-1]['fall_over_mV']-a[-2]['fall_over_mV']))
    return r
def execute(phase,check=False):
    rows=[]
    if phase=='pilot':
        specs=product([('tt',-20,1.89,3.3)],['vh','vdd'],['C2','D','S','W'])
    elif phase in ('all','vh','vdd'):
        specs=product([(c,t,1.89,3.3)for c,t in product(CO,TC)]+[('tt',70,1.8,3.3),('tt',70,1.8,3.135)],['vh','vdd'] if phase=='all'else [phase],['C2','D'])
    else:raise ValueError(phase)
    for (co,t,v,h),rail,version in specs:
        kind='base'if (co,t)in (('ff',27),('fs',70)) else 'medium'
        job=(co,t,v,h,rail,version,kind)
        r=trial(job,check,phase!='pilot')
        print(*job,*(round(r[k],6)for k in ['fall_over_mV','fall_max_V','rise_max_V','go_off_us','go_after_power_us','pre_uW','max_gap_ps']),r['functional'],flush=True)
        rows.append(r)
        if not check:write('diagnostics/drive_guard/'+phase+'_progress.csv',rows)
    write('results/drive_guard_'+phase+'.csv',rows)
    return rows
if __name__=='__main__':execute(sys.argv[1],'--check'in sys.argv)

