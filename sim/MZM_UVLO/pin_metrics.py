"""Secondary measurements at pins of Qucs-S exported complete loops.
No injected bits or controller-internal reconstructed signals. Time measured in microseconds.
"""
from measure_u import *
from icloop import IC_TOP
def pin(d,key,n,a,b,clk,fall,command,word,*,rail=None):
    t=d['time_s'];v=rail if rail is not None else (1.89 if key=='BiasIC_Ramp' else 1.8)
    # For full frames only. Use the return to high at 30%VDD as the conservative CS hold endpoint.
    cross=lambda k,h,up:edge(t,d[k],h*v,up)
    nearest=lambda x,z:x[np.argmin(abs(x-z))]
    cs=nearest(cross('csb',.3,False),a)
    end=nearest(cross('csb',.3,True),b)
    window=lambda q:q[(q>a)&(q<b)]
    lo,hi,fh,fl=[window(cross('sck',h,up)) for h,up in [(.3,1),(.7,1),(.7,0),(.3,0)]]
    assert all(len(q)==40 for q in (lo,hi,fh,fl,clk,fall))
    hs=np.min(fh-hi)*1e9;ls=np.min(lo[1:]-fl[:-1])*1e9
    rise=max(hi-lo)*1e9;down=max(fl-fh)*1e9
    first=(lo[0]-cs)*1e9;last=(end-fl[-1])*1e9
    transfer=(end-cs)*1e6
    si=np.sort(np.concatenate([window(cross('si',h,u))for h,u in itertools.product((.3,.7),(True,False))]))
    assert len(si)==4
    su=min(u-max([cs]+list(si[si<u])) for u in lo[:16])*1e9
    hold=min(min([end]+list(si[si>u]))-u for u in hi[:16])*1e9
    # SO is observed at the clock and between its surrounding crossings. Use the last
    # sample before the input becomes continuously valid until SCK 70% high.
    setup=[];noise=[]
    for j,(left,right)in enumerate(zip(fl[15:39],lo[16:40])):
        bit=(word>>(23-j))&1
        ok=d['so']-.7*v if bit else .3*v-d['so']
        x=(t>=left)&(t<right)
        notyet=np.where(x&(ok<0))[0]
        ts=left if not len(notyet)else t[notyet[-1]+1]
        setup.append((right-ts)*1e9)
        noise.append(min(near(t,ok,right,hi[j+16]))*1e3)
    budget=min(lo[16:40]-fl[15:39])*1e9-40
    f=1e-6/min(np.diff(clk))
    supply=min(near(t,d['vdd'],a,b))
    done=window(cross('done',.5,True))
    # In some variants done goes high just after CS rises.
    if not len(done):
        ee=cross('done',.5,True);done=ee[(ee>a)&(ee<b+70e-9)]
    assert len(done)==1 and max(d['ack'][(t>a)&(t<b)])>.5
    assert f<=5 and min(hs,ls)>=40 and max(rise,down)<=2000 and min(first,last)>=80
    assert su>=5 and hold>=20 and budget>0 and min(setup)>0 and min(noise)>0 and supply>=1.70
    return dict(sheet=key,frame=n,command=f'{command:04X}',word=f'{word:06X}',n_sck=len(clk),
          cs_start_us=cs*1e6,cs_stop_us=end*1e6,transfer_us=transfer,peak_MHz=f,high_ns=hs,low_ns=ls,
          max_rise_ns=rise,max_fall_ns=down,cs_setup_ns=first,cs_hold_ns=last,si_setup_ns=su,si_hold_ns=hold,
          so_setup_ns=min(setup),so_margin_mV=min(noise),so_budget_after_40ns_ns=budget,min_supply_V=supply,passed=True)
def cases(sheet,key,data=None):
    d=augment(raw(sheet) if data is None else data);t=d['time_s'];h=d['heatmw'];tr=[]
    frames_=list(frames(d,setup(key).v,tr))if key not in ('hotfast','standby') else []
    if key=='hotfast':
        idx=t<.16
        frames_=list(frames({k:v[idx]for k,v in d.items()},1.8,tr))
        # Verify no post-cut clocks even including the 100 ns transition.
        idx=t>=.16
        assert max(d['sck'][idx])<.09 and max(d['ack'][idx])<.1
    for row in tr:row.update(sheet=sheet)
    pins=[];aborted=[]
    for n,(a,b,clk,down,cmd,word) in enumerate(frames_,1):
        if len(clk)==40:
            pins.append(pin(d,sheet,n,a,b,clk,down,cmd,word))
            continue
        assert key in ('interrupt','abort')and n==1 and 0<len(clk)<40 and len(frames_)==2
        end=frames_[1][0]
        at=518e-6 if key=='abort' else 392e-6
        z=(t>=a)&(t<end)
        partial=dict(sheet=sheet,fall_us=at*1e6,select_us=a*1e6,release_us=b*1e6,clocks_up=len(clk),clocks_down=len(down),retry_us=end*1e6,valid_max_V=max(d['valid'][z]),load_max_V=max(d['load'][z]),heat_max_mW=max(h[z]),brake_min_V=min(d['brake'][z]),fault_max_V=max(d['fault'][z]))
        assert partial['valid_max_V']<.18 and partial['load_max_V']<.18 and partial['heat_max_mW']<.01 and partial['brake_min_V']>2.7
        aborted.append(partial)
    on=edge(t,d['valid'],.5*setup(key).v)
    # Qualification is always low until the complete, validated word. Ignore only a
    # sub-mV numerical floor for energy; never clip the actual saved power columns.
    end=on[0] if len(on) else t[-1]
    block=t<end-1e-9
    blocked=max(h[block])
    assert blocked<.01
    if key=='bad':
        mask=t>t[-1]-.005
        assert min(d['fault'][mask])>1.6 and max(d['valid'][mask])<.1
        assert min(d['brake'][mask])>3.2 and np.max(abs(d['kact'][mask]-8))<.02
    if key=='standby':assert max(abs(d['csb']-d['vdd']))<.05
    def val(k):return mean(t,d[k],t[-1]-.005,t[-1]-1e-9)
    def energy(k):return mean(t,d[k],0,end)*end
    watts=dict(sheet=sheet,permitted=len(on)>0,valid_or_end_us=end*1e6,heat_before_valid_max_uW=blocked*1e3,
         monitor_before_valid_nJ=energy('monuw')*1e3,core_before_valid_nJ=energy('coreuw')*1e3,boot_before_valid_nJ=energy('digmw')*1e6,
         monitor_tail_uW=val('monuw'),core_tail_uW=val('coreuw'),boot_tail_uW=val('digmw')*1e3,total_tail_mW=val('totalmw'),
         valid_tail_V=val('valid'),fault_tail_V=val('fault'),brake_tail_V=val('brake'),heat_tail_mW=val('heatmw'))
    return pins,aborted,tr,[watts]
def checks(only=None,report=True):
    tasks=[(v,k)for k,v in IC_TOP.items()]+[(x[0],k)for k,x in CONFIG.items()]
    todo=[(n,k)for n,k in tasks if not only or n in only]
    out=[cases(n,k) for n,k in todo]
    print('Checked',len(todo),'sheets,',sum(len(v[0])for v in out),'complete frames',flush=True)
    if report:
        assert not only and len(todo)==len(tasks)==20
        for j,key in enumerate(('pins','aborted','rail_tracking','preload')):
            rows=[z for item in out for z in item[j]]
            assert len(rows)>0
            write('results/'+key+'.csv',rows)
    return out
if __name__=='__main__':
    pick=sys.argv[1:];allrows=checks(pick,not pick)
    if pick:
        for one in allrows:print(one[0][:1],one[1],one[3],flush=True)

