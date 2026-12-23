"""READY source boundary: the actual permit cell under high-PGD bias.
The upstream source, line resistance, open switch and load are test conditions,
not pad or package models. Voltage sweep uses unloaded ARM DC. A transient
test uses the actual timer with 180 fF at GO in a powered, already-enabled state.
"""
from envu import *
import itertools
P=D/'diagnostics'/'permit_pin'
P.mkdir(exist_ok=True)
BASE=(D/'CandidateD'/'preview'/'IcPermitD_export.cir').read_text('utf8')
def head(co,te,v):
    assert co in CO and te in TC and v in [1.782,1.80,1.89]
    # Qucs-S header and math library are not required or used in this subcircuit.
    a=BASE[BASE.index('.SUBCKT TSMC18_Rpoly'):BASE.index('VDD vdd ')]
    assert a.endswith('.ENDS\n')and 'XPair vd pgd ready holdb BtNd2'in a
    return 'Ready input isolated boundary\n'+a+f".lib 'cmn018_assp_v1d3_usage.l' {co}_lib\n.temp {te}\n"+ \
        '.options method=gear maxord=2 reltol=1e-4 vntol=1e-6 abstol=1e-11 itl4=150 trtol=1 chgtol=2e-15\n'+\
        f'VDD vdd 0 {v:g}\nVhold pg2 vdd 0\nXPermit vdd pg2 ready arm UvPermitD\n'
def solve(z,check):
    key=digest(z)
    p=P/(key[:16]+'.cir');b=p.with_suffix('.npz')
    if not p.is_file():
        assert not check
        p.write_text(z,'ascii')
    assert p.read_text('ascii')==z
    if not b.is_file():
        assert not check
        x=run(z,timeout=180,stats={})
        np.savez_compressed(b,v=x)
    with np.load(b)as d:m=d['v']
    assert np.isfinite(m).all()and np.all(np.diff(m[:,0])>=0)
    return m.T,dict(deck=key,record=digest(b.read_bytes()),n=len(m))
def transfer(co='tt',te=70,v=1.89,check=False):
    z=head(co,te,v)+'Vpin ready 0 0\n'
    z+=dc(f'dc Vpin 0 {v:g} 0.001','v(ready) v(arm) i(vpin) i(vdd) v(xpermit.holdb)')
    (u,p,a,i,src,iv),h=solve(z,check)
    assert abs(u[-1]-v)<1e-7 and np.allclose(u,p)
    assert min(p)>=-1e-6 and a[0]<.1 and a[-1]>.95*v
    y0,y1,y2=(edge(p,a,val*v,True)for val in (.1,.50,.9))
    assert len(y0)==len(y1)==len(y2)==1
    inj=-np.interp(y1[0],p,i)*1e6
    return dict(co=co,temp_C=te,vdd=v,ready10=y0[0],ready50=y1[0],ready90=y2[0],current_at50_uA=inj,
        high_uA=-i[-1]*1e6,high_uW=-v*i[-1]*1e6,high_equiv_kohm=-v/i[-1]*.001,max_logic_uA=max(-src)*1e6,**h)
def discharge(co='tt',te=70,v=1.89,cp=2,res=0,check=False,dt=1.):
    # A common initial DC solution fully charges the real timer. Source commands
    # begin at 50 ns. High-Z opens the switch at 55 ns (same 10 ns ramp as push-pull).
    z=head(co,te,v)+'XWait2 vdd arm ct2 go2 IcWaitD\nCl2 0 go2 180f\n'
    z+=f'Coutside ready 0 {cp:g}p\n'
    mode='active'if res else 'high-Z'
    z+=f'Vrequest command 0 PWL(0 {v:g} 50n {v:g} 60n 0)\n'
    if res:z+=f'Rsource command ready {res:g}\n'
    else:z+=f'Soutside vdd ready command 0 ideal_open\n.model ideal_open sw ron=1 roff=1e12 vt={v/2:.6f} vh=0\n'
    end=2000 if res else 5000+3000*cp
    step=dt if res else 5*dt
    z+=ctrl(f'{end+50:g}n',f'{step:g}n','v(command) v(ready) v(arm) v(ct2) v(go2)').replace(' uic','')
    (t0,c,p,a,ct,g),h=solve(z,check)
    t=t0*1e9-50
    assert min(a[t<0])>.95*v and min(g[t<0])>.95*v
    assert max(g[(t>end-50)])<.05*v and abs(t[-1]-end)<1e-4
    time={}
    for k,y in [('drive',c),('ready',p),('arm',a),('go',g)]:
        falls=edge(t,y,v/2,False)
        assert len(falls)==1,(co,te,v,cp,res,k,falls)
        time[k+'_ns']=falls[0]
    assert abs(time['drive_ns']-5.)<1e-5 and time['go_ns']>time['arm_ns']
    return dict(co=co,temp_C=te,vdd=v,source=mode,source_ohm=res or None,load_pF=cp,max_step_ns=step,
             level_on_V=np.interp(-10,t,p),go_at500_V=np.interp(500,t,g),ready_at500_V=np.interp(500,t,p),lead_ns=500-time['go_ns'],
             before_500=bool(time['go_ns']<500 and np.interp(500,t,g)<.3*v),**time,**h)
def batch(name,check=False):
    rows=[]
    if name=='dc':
        for v,co,te in itertools.product([1.782,1.89],CO,TC):
            r=transfer(co,te,v,check);rows.append(r)
            print(name,co,te,v,r['ready50'],r['current_at50_uA'],flush=True)
    else:
        if name=='tt':jobs=[('tt',70,c,r)for c,r in itertools.product([.5,2,10],[0,100,1000,10000])]
        elif name=='pvt':jobs=[(co,te,2,r)for co,te,r in itertools.product(CO,TC,[0,1000])]
        elif name=='resolution':jobs=[('tt',70,c,r)for c,r in itertools.product([.5,2,10],[0,1000])]
        else:raise KeyError(name)
        for co,te,c,r in jobs:
            q=discharge(co,te,1.89,c,r,check,.25 if name=='resolution'else 1.)
            rows.append(q)
            print(name,co,te,c,r,round(q['go_ns'],3),q['before_500'],flush=True)
    write('results/permit_pin_'+name+'.csv',rows)
    return rows
if __name__=='__main__':
    for n in sys.argv[1:]:
        if n in ('dc','tt','pvt','resolution'):batch(n,'--check'in sys.argv)

