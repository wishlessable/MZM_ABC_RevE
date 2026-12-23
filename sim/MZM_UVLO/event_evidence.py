"""Independently evaluate simulation resolution and observable pins.
Keep every selection at operating voltage including any 0-clock glitches in the coarse archive.
Time resolutions refer to the real RAW steps, not spacing of an imposed isolated source.
"""
from pin_metrics import *
import event_grid as grid
import mesh_test as mesh
jobs={**{v:k for k,v in IC_TOP.items()},**{n[0]:k for k,n in CONFIG.items()}}
def intervals(n):
    key=jobs[n]
    if key in ('cross','tuned','main'):return [(160e-3,162e-3),(320e-3,322e-3)]
    if key in ('heat','core','window','quiet'):return [(160e-3,162e-3)]
    if key=='reboot':return [(161e-3,671.1e-3)]
    if key=='hotfast':return [(160e-3,182e-3)]
    if key in ('interrupt','abort'):return [((392 if key=='interrupt' else 518)*1e-6,850e-6)]
    return []
def report_sheet(n,d,tag,release=False):
    t=d['time_s'];key=jobs[n];v=setup(key).v;hot=key=='hotfast'
    begin=float(t[0])
    def steps(u):
        if u is None:return None,None
        j=np.searchsorted(t,u)
        assert 2<=j<len(t)
        return (t[j]-t[j-1])*1e9,(t[j-1]-t[j-2])*1e6
    def count(u):
        if u is None or 'xboot.xmaster.q0'not in d:return None
        return sum((1<<i)*int(np.interp(u,t,d['xboot.xmaster.q'+str(i)])>v/2)for i in range(6))
    def events(k,up=True,lev=None):
        return edge(t,d[k],v/2 if lev is None else lev,up)
    def near_event(k,lo,hi,up=True,lev=None):
        pts=events(k,up,lev);u=pts[(pts>=lo)&(pts<hi)]
        return u[0]if len(u)else None
    def scale(z,factor=1e6,base=0):return None if z is None else (z-base)*factor
    # At a terminal power cut, CSB remains unpowered at the end. Inspect clocks
    # separately through the entire collapse rather than creating an open-ended frame.
    first={k:r[t<.16]for k,r in d.items()}if hot else d
    track=[]
    z=list(frames(first,v,track))if key!='standby' else []
    r=[];expected=events('go')
    for j,g in enumerate(expected):
        stop=expected[j+1]if j+1<len(expected)else t[-1]
        gap,prev=steps(g)
        select=[(a,b,clk,dn,cmd,img)for a,b,clk,dn,cmd,img in z if g<=a<stop]
        if select:
            a,b,clk,dn,cmd,img=select[0]
        else:a,b,clk,dn,cmd,img=None,None,[],[],None,None
        valid=near_event('valid',g,stop)
        fault=near_event('fault',g,stop)
        row=dict(sheet=n,source=tag,index=j+1,go_us=scale(g),go_bracket_ns=gap,pre_step_us=prev,
                cs_delay_ns=scale(a,1e9,g),q_before=count(g-20e-9),q_after=count(g+50e-9),
                q_1st_fall=count(dn[0]+40e-9)if len(dn)else None,up=len(clk),down=len(dn),other_selections=len(select)-1 if select else 0,
                command=f'{cmd:04X}'if cmd is not None else '',word=f'{img:06X}'if img is not None else '',
                valid_after_go_us=scale(valid,1e6,g),fault_after_go_us=scale(fault,1e6,g))
        if len(clk)==40 and row['q_before'] is not None:
            falls=[events('xboot.xmaster.'+k,False) for k in ('clk','q0','q1','q2','q3','q4','q5')]
            falls=[w[(w>a)&(w<b+70e-9)] for w in falls]
            row.update(counter_falls='/'.join(str(len(w))for w in falls),max_ripple_ns=None)
            if release:
                assert list(map(len,falls))==[41,20,10,5,2,1,0],row
                gaps=[c-p[1::2]for p,c in zip(falls[:-1],falls[1:])if len(c)]
                assert min(map(np.min,gaps))>-1e-11 and max(map(np.max,gaps))<12e-9,row
                row['max_ripple_ns']=max(map(np.max,gaps))*1e9
        else:row.update(counter_falls=None,max_ripple_ns=None)
        if release:
            assert len(select)==1 and a>=g and (a-g)*1e9<10,row
            if row['q_before'] is not None:assert [row[s]for s in ('q_before','q_after','q_1st_fall')]==[0,0,1],row
            assert len(clk)==40 or (key in ('interrupt','abort')and j==0 and 16<=len(clk)<40 and cmd==0x300),row
        r.append(row)
    if release:assert len(z)==len(expected),n
    falls=[]
    for j,(lo,hi) in enumerate(intervals(n)):
        p,go,dn,valid=[near_event(k,lo,hi,False)for k in ('pgd','go','done','valid')]
        assert p is not None
        ramp=near_event('brake',lo,hi,True,1.65)
        power=near_event('heatmw',lo,hi,False,.1)
        pgap,pr=steps(p)
        detect=near_event('oh' if key in ('heat','window','quiet')or j==1 else 'oc',lo,hi,False)
        # Check pin activity even where absolute-threshold SPI analysis is inconclusive.
        in_window=(t>=lo)&(t<hi)
        live=in_window&(d['vdd']>=1.70)
        assert np.any(live)
        voltage=d['vdd'][live]
        picks=[len(clk)for a,b,clk,dns,cmd,img in z if lo<=a<hi]
        ticks=events('sck')
        def delay(q):return scale(q,1e6,lo)
        rel=events('valid',False)
        old=rel[(rel>lo-1e-3)&(rel<p)]
        early=1e9*(p-old[0]) if len(old)else 0.
        row=dict(sheet=n,source=tag,event=j+1,edge_ms=lo*1e3,raw_fall_us=delay(detect),
              pg_fall_us=delay(p),pg_bracket_ns=pgap,pg_previous_us=pr,
              go_fall_us=delay(go),go_bracket_ns=steps(go)[0],done_fall_us=delay(dn),done_bracket_ns=steps(dn)[0],
              valid_fall_us=delay(valid),valid_ahead_of_pg_ns=early,valid_bracket_ns=steps(valid)[0],
              brake_rise_us=delay(ramp),brake_bracket_ns=steps(ramp)[0],heater_cut_us=delay(power),heat_bracket_ns=steps(power)[0],
              min_csb_over_vdd_while_live=min(d['csb'][live]/voltage),sck_edges_after_fall_start=sum((ticks>=lo)&(ticks<hi)),
              new_selections=len(picks),sck_in_new_selections=sum(picks),vdd_at_pg=np.interp(p,t,d['vdd']),
              heater_55us_uW=np.interp(lo+55e-6,t,d['heatmw'])*1000)
        if release:
            assert not picks,row
            if key not in ('interrupt','abort'):
                assert not row['sck_edges_after_fall_start'] and max(abs(d['sck'][in_window]))<.09,row
                assert row['min_csb_over_vdd_while_live']>.7,row
        falls.append(row)
    return r,falls
def compare_b():
    a=PREVIEW/'BiasIC_Trip_export.cir'
    b=PREVIEW/'BiasIC_Margin_export.cir'
    u=grid.strip(a.read_text('utf8'))
    y=grid.strip(b.read_text('utf8'))
    # Ignore export path title and the three intentional geometry differences only.
    y=y.replace('BiasIC_Margin','BiasIC_Trip').replace('UvGuardB','UvGuard').replace('UvSenseB','UvSense')
    from trim_rail import SB,S
    for k in ('tc','gc','fc'):
        before=f'L={getattr(SB,k):g}U W=2.5U'
        after=f'L={getattr(S,k):g}U W=2.5U'
        assert y.count(before)==1
        y=y.replace(before,after)
    if u!=y:
        import difflib
        print('\n'.join(x[:140]for x in list(difflib.unified_diff(u.splitlines(),y.splitlines(),n=0))[:14]))
        raise ValueError('Comparison contains more than three resistor changes.')
    return digest(u)
def run(subset=None):
    go=[];falls=[]
    vals=[n for n in jobs if not subset or n in subset]
    for n in vals:
        base=mesh.BEFORE if n==mesh.CASE else grid.DIR/n
        if (base/(n+'_run.raw')).exists():
            a,b=report_sheet(n,raw(n,base),'prototype_coarse')
            go.extend(a);falls.extend(b)
        if n==mesh.CASE:
            mesh.compare()
            for lab,trace in [('prototype_retry_only_200ns',raw(n,mesh.DIR/'retry_only')),('prototype_retry_only_50ns',raw('abort_50ns',mesh.DIR))]:
                a,b=report_sheet(n,trace,lab)
                go.extend(a);falls.extend(b)
        if n in grid.OPTIONS:grid.check(n)
        if n=='BiasIC_Margin':print('Compared A and B',compare_b())
        a,b=report_sheet(n,raw(n),'release',True)
        go.extend(a);falls.extend(b)
        print(n,[(v['up'],round(v['go_bracket_ns'],4)) for v in a],[(round(v['pg_bracket_ns'],4),v['new_selections'])for v in b])
    if not subset:
        import direct_mesh
        for k in ('core','heat'):
            fn=direct_mesh.check(k)
            for tag,d in [('prototype_direct_before',augment(data_file(fn))),('direct_release',loadrun(k))]:
                q,p=report_sheet(CONFIG[k][0],d,tag,tag=='direct_release')
                go.extend(q);falls.extend(p)
        write('results/time_resolution.csv',go)
        write('results/fall_resolution.csv',falls)
    return go,falls
if __name__=='__main__':run(sys.argv[1:])

