"""Full closed loop audit for the 1.782 V / 3.135 V supply-window experiment.
Derive expected lock intervals from actual resets, keeping the false reset as a failure
of the no-interruption criterion even after a successful reread."""
from span_run import *
from measure_u import stay,mean,frames
from pin_metrics import pin
from edge_audit import check_edges
from counter_audit import probe
from collections import Counter
VH=3.135
R=1.782
DOWN=.110
def inspect_span(d,name,high,short=False):
    t=d['time_s'];v=d['vdd'];h=d['heatmw']
    end=.00059 if short else (.135 if high==1.818 else .225)
    assert abs(t[-1]-end)<1e-10 and np.all(np.diff(t)>=0)
    assert all(len(q)==len(t)and np.isfinite(q).all()for q in d.values())
    assert abs(np.interp(.00022,t,v)-R)<2.e-6 and max(abs(d['vh'][t>.00011]-VH))<1.e-6
    scope='D · low rail start' if short else ('W'if name.startswith(('Width_','BiasIC_W'))else 'D')+' · '+str(high)+' V to 1.782 V'
    count=probe(name,'span',FOLDER,False,data=d,rail=R)
    tx=list(frames(d,R))
    ct,bits=check_edges(name,FOLDER,count,scope,data=d,rail=R)
    q=dict(name=name,high_V=high,step_ns=100,points=len(t),end_ms=t[-1]*1000,frames=len(tx),SCK='/'.join(str(len(x[2]))for x in tx),
        words='/'.join(f'{x[5]:06X}'for x in tx),min_VDD=min(v[t>=.000101]),complete_reads=0,read_verified=False,initial_verified=False,
        trip_count=None,continuous=None,oc_off_ns=None,pgd_off_ns=None,go_off_ns=None,valid_off_ns=None,heat_off_ns=None,go_out_us=None,valid_out_us=None,
        lock1_ms=None,first_error_deg=None,max_abs_error_before_deg=None,min_ratio_valid=None,min_ratio_go=None,heat_min_mW=None,heat_max_mW=None,peak_after_deg=None,
        final_error_deg=None,final_power_mW=None,final_mon_uW=None,final_total_mW=None,kact=None,relock_ms=None,reloaded=None,reviewed=False)
    info=dict(counter=count,frames=ct,bits=bits)
    E=lambda k,up,ref=R/2:edge(t,d[k],ref,up)
    vf=E('valid',False);vu=E('valid',True)
    def first(k,ev):
        q[k]=float(ev[0])*1e6 if len(ev)else None
    for k in ['pgd','go','valid','fault','load','sck']:
        a=E(k,True);b=E(k,False)
        q[k+'_up']=len(a);q[k+'_dn']=len(b);first(k+'_us',a)
    first('cs_us',E('csb',False))
    first('cs_stop_us',E('csb',True)[1:])
    q['complete_reads']=sum(1 for a,b,clk,fall,cmd,word in tx if len(clk)==len(fall)==40 and cmd==0x300 and word==0x036324)
    if (not len(tx) or len(tx)!=len(vu) or q['complete_reads']!=len(tx)or
        not all(c['passed']for c in ct+count) or q['fault_up'] or q['sck_up']!=40*len(tx)or q['sck_dn']!=40*len(tx)):
        print('Reject read',name,q['SCK'],q['words'],q['valid_up'],q['fault_up'],flush=True)
        return q,info
    pins=[]
    for j,x in enumerate(tx):
        a,b=x[:2]
        assert min(v[(t>=a)&(t<=b)])>R-1.e-6 and max(v[(t>=a)&(t<=b)])<R+1.e-6
        pins.append(pin(d,name,j+1,*x,rail=R))
        assert b-70e-9<vu[j]<b+70e-9
    info['pins']=pins
    assert len(bits)==79*len(tx) and sum(z['checked']for z in count)==41*len(tx)
    assert all(q0['passed']for q0 in pins)
    q['read_verified']=True
    assert max(d['fault'])<.1 and max(h[t<vu[0]-1e-9])<.01
    assert .00020<tx[0][0]<vu[0]<.000590 and q['pgd_us']<q['go_us']<q['cs_us']
    assert q['load_up']==len(tx) and q['go_up']==q['pgd_up']==len(tx)
    q['initial_verified']=True
    if short:
        assert len(tx)==1 and len(vf)==0
        q['reviewed']=True
        return q,info
    for x,lev in [(.097,R),(.100,high),(.10999,high),(.11000005,(R+high)*.5),(.116,R),(end,R)]:
        assert abs(np.interp(x,t,v)-lev)<2.e-6,(name,x)
    for x,expected in [(.098, R),(.0981,high),(.110,high),(.1100001,R)]:
        assert abs(np.interp(x,t,v)-expected)<1.e-6
    assert max(abs(d['vh'][t>.080]-VH))<.00001
    assert max(d['sck'][(t>=.001)&(t<DOWN)])<.1
    lk=stay(t,d['errdeg'],0,.097)
    assert lk is not None and lk<92
    ini=(t>=.092)&(t<DOWN)
    after=(t>=DOWN);inhold=(t>=.097)
    assert min(d['valid'][ini]/v[ini])>.7 and min(d['go'][ini]/v[ini])>.7
    q.update(lock1_ms=lk,first_error_deg=mean(t,d['errdeg'],.092,.097),max_abs_error_before_deg=max(abs(d['errdeg'][ini])),
        trip_count=len(vf),continuous=bool(len(vf)==0 and min(d['valid'][inhold]/v[inhold])>.7 and min(d['go'][inhold]/v[inhold])>.7),
        min_ratio_valid=min(d['valid'][inhold]/v[inhold]),min_ratio_go=min(d['go'][inhold]/v[inhold]),
        heat_min_mW=min(h[inhold]),heat_max_mW=max(h[inhold]),peak_after_deg=max(abs(d['errdeg'][after])),
        final_error_deg=mean(t,d['errdeg'],end-.005,end),final_power_mW=mean(t,h,end-.005,end),
        final_mon_uW=mean(t,d['monuw'],end-.005,end),final_total_mW=mean(t,d['totalmw'],end-.005,end),kact=mean(t,d['kact'],end-.005,end))
    assert len(tx)==len(vf)+1
    if len(vf):
        assert len(vf)==1 and DOWN<vf[0]<DOWN+.000003
        for k in ['oc','pgd','go','valid','heatmw']:
            ev=E(k,False,.1 if k=='heatmw'else R/2);ev=ev[ev>=DOWN]
            assert len(ev)==1,(k,ev)
            q[('heat'if k=='heatmw'else k)+'_off_ns']=(ev[0]-DOWN)*1.e9
        q.update(go_out_us=(E('go',True)[1]-E('go',False)[0])*1.e6,valid_out_us=(vu[1]-vf[0])*1.e6,reloaded=True)
        assert q['valid_out_us']>100 and q['go_out_us']>100 and max(h[(t>=DOWN+.000003)&(t<vu[1]-2.e-9)])<.01
    else:
        assert len(tx)==1 and q['continuous'] and q['go_dn']==q['pgd_dn']==0
        q['reloaded']=False
    q['relock_ms']=stay(t,d['errdeg'],DOWN,end)
    assert abs(q['kact']-4)<.08
    q['reviewed']=True
    return q,info
def evaluate_file(n,high,short=False,folder=FOLDER,save=True):
    x=raw(n,folder)
    q,z=inspect_span(x,n,high,short)
    q.update(deck=digest((folder/(n+'.cir')).read_text('utf8')),record=digest((folder/(n+'_run.raw')).read_bytes()))
    if save:
        write('results/'+n.lower()+'_span.csv',[q])
        for k,values in z.items():
            if len(values):write('results/'+n.lower()+'_'+k+'.csv',values)
    print(q,flush=True)
    return q,z
if __name__=='__main__':
    for n in sys.argv[1:]:
        if n.startswith(('Window_','Wide_')):
            high=1.818 if n.startswith('Window_')else 1.89
            short=n.endswith('_start')
            assert run_span(high,n.split('_')[1],short,True)
            evaluate_file(n,high,short)

