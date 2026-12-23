"""On-chip qualification after a false start and after two short dips with GO already high.
Force fine time points using only a switch-free separate PWL voltage source. No DUT connections."""
from ictest import *
def grid(x0,stopns):
    return ''.join(f'+ {x0+(i-10)/1e3:.6f}u {(i//2)%2}\n' for i in range(0,stopns+1,2))
def scenario(when):
    co,temp=when
    # 1.71 V plateau, a 60 us false start, a genuine boot and two short dips.
    v=[(0,0),(100,1.71),(1000,1.71),(1010,1.8),(1070,1.8),(1080,1.71),(1300,1.71),(1310,1.8),
       (2300,1.8),(2300.05,1.71),(2300.15,1.71),(2300.2,1.8)]
    h=[(0,0),(100,3.3),(3400,3.3),(3400.05,2.8),(3400.25,2.8),(3400.3,3.3)]
    s='Qualified go under partial startup, followed by active supply glitches\n'+PDK.format(co=co,temp=temp)+assembly(S,lm=False)+net(['IcWait'])
    s+='Vdd vdd 0 '+pw(v)+'\nVhh vh 0 '+pw(h)+'\n'
    s+='Vsteps unused 0 PWL(0 0\n'+grid(2300,630)+grid(3400,730)+'+ )\n'
    s+='XStart vdd pgd waitn go IcWait\nCload go 0 180f\n.options trtol=1 reltol=1e-4 abstol=1e-10\n'
    vec=PROBE+['xstart.bias','xstart.waitb']
    s+=ctrl('4.5m','.8u',' '.join('v('+k+')' for k in vec))
    q=simulate(s,'active',['t']+vec)
    t=q['t']*1e6
    evt=lambda k,b:edge(t,q[k],.9,b)
    up=evt('pgd',True);off=evt('pgd',False);gu=evt('go',True);gd=evt('go',False)
    ok=len(up)==4 and len(off)==3 and len(gu)==3 and len(gd)==2
    assert t[-1]>4499.99
    r=dict(corner=co,temp_C=temp,pg_up=len(up),pg_low=len(off),go_up=len(gu),go_low=len(gd),
           max_go_before_boot=max(q['go'][t<1300]),go_min_after_start=None,pg_core_width_us=None,pg_heat_width_us=None,go_core_width_us=None,go_heat_width_us=None,cap_reset_max_mV=None,passed=False)
    if ok:
        r.update(go_min_after_start=min(gu-[1310,2300.2,3400.3]),pg_core_width_us=up[2]-off[1],pg_heat_width_us=up[3]-off[2],go_core_width_us=gu[1]-gd[0],go_heat_width_us=gu[2]-gd[1],
                 cap_reset_max_mV=max(np.interp(off+.95,t,q['waitn']))*1e3)
        r['passed']=bool(r['max_go_before_boot']<.1 and r['go_min_after_start']>=100 and r['cap_reset_max_mV']<10)
    if not r['passed']:print('Inspect',r,up,off,gu,gd,flush=True)
    return r
if __name__=='__main__':
    execute(scenario,list(itertools.product(CO,TC)),'ic_active',1,5)

