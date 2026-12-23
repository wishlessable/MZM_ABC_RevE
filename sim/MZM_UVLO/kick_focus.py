"""Resolve the MStop falling edge using nested local, isolated PWL breakpoint grids.
Only independent timestamps are inserted. The monitored devices and operating rails are unchanged.
Compare multiple step limits from the same starting surface. No interpolation replaces a sampled peak.
"""
from kick import *
def marker(ticks):
    points=sorted(ticks)
    assert points[0]>0
    return 'Vedgeprobe kgrid 0 PWL(0 0 '+' '.join(str(p)+'p '+str(1-i%2)for i,p in enumerate(points))+')\n'
def series(job=BASE,kind='fine',which=1,width=0,cap=0,levels=(3000,300,30,5,2),outname='reference',first_only=False,first_stop=None):
    assert which in (1,2)
    z,nodes,mos=pulse(job,True)
    z=edit(z,kind,width,cap)
    name='results/kick_focus_'+outname+'.csv'
    tick=set();rows=[]
    def one(ticks,dt,i):
        if not ticks:
            s=z
            # A single first-edge diagnostic ends before the second supply
            # transition. No post-window failure is interpreted as a measurement.
            if first_only or (which==1 and kind=='tight'and cap):s=s.replace(' 3600u 0 ',' 1480u 0 ')
        else:
            s=z.replace('.control\n',marker(ticks)+'.control\n')
            if which==1:s=s.replace(' 3600u 0 ',' 1480u 0 ')
            else:s=s.replace(' 3600u 0 ',' 3090u 0 ')
            if which==1:s=s.replace(' 1480u 0 ',' 950u 0 ') if job==BASE and (width==0 or width>=.4) else s
            assert s.count('Vedgeprobe')==1
        if first_stop is not None:
            assert which==1 and first_only and 830<=first_stop<=1480 and s.count(' 1480u 0 ')==1
            s=s.replace(' 1480u 0 ',f' {first_stop}u 0 ')
        x=simulate(s,'rail_stress',['time']+nodes+['idd','ihh'])
        if first_stop is not None:assert abs(x['time'][-1]*1e6-first_stop)<1e-6
        t=x['time']*1e12;V=job[3];v=x['pgd'];g=x['xstart.gob'];ft=x['xstart.foot']
        sel=edge(t,g,.5*V,False);go=edge(t,x['go'],.5*V)
        assert len(go)>=which and len(sel)>=which,(go,sel)
        center=sel[which-1];y=go[which-1]
        a=np.searchsorted(t,center)
        lo=min(a-1,np.searchsorted(t,center-3000));hi=max(a+1,np.searchsorted(t,center+5000))
        ix=lo+np.argmax((v-ft)[lo:hi]);m=np.searchsorted(t,y)
        def half(layer):
            b=edge(t,g,V*layer,False)
            return b[which-1] if len(b)>=which else np.nan
        # Summarize the largest time interval at each electrical crossing, in ps.
        w=(t>center-5000)&(t<center+5000)
        r=dict(variant=job[0],co=job[1],temp_C=job[2],VDD=job[3],release_no=which,kind=kind,stop_width_um=width or 2,foot_mim_um=cap,
            iteration=i,grid_ps=dt,marks=len(tick),GOB_fall_us=center*1e-6,GO_rise_us=y*1e-6,
            bracket_GOB_ps=t[a]-t[a-1],bracket_GO_ps=t[m]-t[m-1],
            gob_slew_90_10_ps=half(.1)-half(.9),peak_relative_ps=t[ix]-center,step_to_peak_ps=t[ix]-t[ix-1],step_after_ps=t[ix+1]-t[ix],
            foot_min_V=min(ft[lo:hi]),VGS_peak_V=(v-ft)[ix],VGD_peak_V=max((v-x['xstart.gated'])[lo:hi]),samples_local=int(w.sum()),
            file=digest(s)[:16])
        if len(rows)>0:r['center_change_ps']=center-rows[-1]['GOB_fall_us']*1e6
        else:r['center_change_ps']=None
        if dt<=30 and dt>0:
            cols=['vdd','pgd','xstart.gob','xstart.foot','xstart.gated','go','xstart.late','xstart.pdown','waitn']
            matrix=np.column_stack([(t[w]-center)*.001]+[x[k][w]for k in cols]+[(v-ft)[w]])
            save_trace('focus_'+r['file']+'.csv',['from_gob_ns']+cols+['men_gs'],matrix)
        print(outname,i,dt,'ps','t',round(center*1e-6,8),'interval',round(r['bracket_GOB_ps'],2),'ps','MEn Vgs',round(r['VGS_peak_V'],7),'min foot',round(r['foot_min_V'],7),'n',r['samples_local'],flush=True)
        rows.append(r)
        write(name,rows)
        return center
    c=one(tick,0,0)
    for i,dt in enumerate(levels,1):
        # The wide parent window remains in place to prevent changes to early history.
        span={12000:1920000,1200:76000,100:6500,10:1800,3000:1700000,300:80000,30:10000,5:2200,2:1050,1:800}[dt]
        for attempt in range(4):
            base=int(round(c/dt))*dt
            tick.update(range(base-(span//dt)*dt,base+span+1,dt))
            c=one(tick,dt,len(rows))
            if abs(c-base)<.65*span and rows[-1]['bracket_GOB_ps']<=dt*1.05 and rows[-1]['bracket_GO_ps']<=dt*1.05:break
        else:raise RuntimeError((outname,dt,c,rows[-1]))
    return rows
def scenario(key):
    return dict(c2=(BASE,'fine',1,.4,5),c2retry=(BASE,'fine',2,.4,5),c2tight=(BASE,'tight',1,.4,5),c2tt=(('C','tt',27,1.8),'fine',1,.4,5),ref=(BASE,'fine',1,0,0),retry=(BASE,'fine',2,0,0),bucket=(BASE,'fine',1,0,4),
                small=(BASE,'fine',1,.4,0),smallcap=(BASE,'fine',1,.4,4),tight=(BASE,'tight',1,0,0),
                tightcap=(BASE,'tight',1,0,4),tt=(('A','tt',27,1.8),'fine',1,0,0),
                edge=(('A','ss',27,1.89),'fine',1,0,0))[key]
if __name__=='__main__':
    for k in sys.argv[1:]:series(*scenario(k),outname=k)

