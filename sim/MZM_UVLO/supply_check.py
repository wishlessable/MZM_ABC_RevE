"""Inspect supply sequencing, branch currents and terminal differences inside the added cells.
VDD and VH are ideal sources, including during the zero-volt intervals. No pad diodes or regulators.
VALID is held at 0 V in this isolated test so the brake never releases. The independent full
loop test derives VALID from the actual SPI interface and is responsible for load/heat timing.
"""
from heater_trim import SC,SB
from ic_edges import *
def collect(d):
    ref={b.name:b for b in bank(d)}
    addtimer(IC)
    rows=[]
    def walk(label,typ,nets):
        if typ in cells:
            desc=cells[typ];source=[(q.kind,q.name,q.pins)for q in desc.parts]
        else:desc=ref[typ];source=[q[:3]for q in desc.parts]
        assert len(desc.ports)==len(nets),(label,typ)
        mapping={**dict(zip(desc.ports,nets)),'0':'0'}
        for kind,n,pins in source:
            pp=tuple(mapping.get(a,label+'.'+a)for a in pins)
            nm=label+'.x'+n.lower()
            if kind in cells or kind in ref:walk(nm,kind,pp)
            elif kind in ('N','P','N3','P3'):
                rows.append((label+'.m'+n.lower(),kind,pp))
    walk('xguard','UvGuard',('vmon','hmon','oc','oh','pgd'))
    walk('xstart','IcWait',('vdd','pgd','waitn','go'))
    walk('xbrake','UvBrake',('hmon','0','ctrl','capx','brake'))
    assert len(rows)==65
    return rows
def pulse(job,deck_only=False):
    label,co,temp,vd=job
    d={'A':S,'B':SB,'C':SC}[label];mos=collect(d)
    nodes=sorted(({a for _,_,pp in mos for a in pp}|set('vdd vh vmon hmon xguard.tc xguard.th xguard.ea waitn pgd go brake capx ctrl'.split()))-{'0'})
    start=310
    supply=pw([(0,0),(start,0),(start+100,vd),(3100,vd),(3200,0),(3600,0)])
    hot=pw([(0,0),(100,3.3),(1500,3.3),(1525,0),(1750,0),(1850,3.3),(3375,3.3),(3475,0)])
    z='Supply order and terminal differences with brake held active\n'+PDK.format(co=co,temp=temp)
    z+=net(['IcWait'])+assembly(d,False,False)
    z+=f'''XBrake hmon 0 ctrl capx brake UvBrake
XStart vdd pgd waitn go IcWait
Cload go 0 180f
Rzero capx ctrl 2.7meg
Cint capx 0 1n
Cgate ctrl 0 1p
Vdd vdd 0 {supply}
Vhh vh 0 {hot}
.options itl4=150 chgtol=2e-14 trtol=1 abstol=1e-10
'''
    z+=ctrl('3600u','1u',' '.join(f'v({k})'for k in nodes)+' i(vdd) i(vhh)')
    if deck_only:return z,nodes,mos
    if (co,temp,vd)==('tt',27,1.8):(D/'sims'/('rail_'+label+'.cir')).write_text(z,encoding='ascii')
    x=simulate(z,'rail_stress',['time']+nodes+['idd','ihh'])
    t=x['time']*1e6;x['0']=np.zeros_like(t)
    assert abs(t[-1]-3600)<1e-4
    def area(a,b):return (t>=a)&(t<=b)
    h=area(170,305);v=area(1620,1745);h1=area(3250,3370)
    def hi(key,y):return max(abs(x[key][y]))
    def mass(key,y):
        a,b=t[y],x[key][y]
        return np.trapz(b,a)/(a[-1]-a[0])
    g=edge(t,x['go'],.5*vd)
    p=edge(t,x['pgd'],.5*vd)
    tx=area(411,1499);lx=area(1852,3099)
    valid=bool(len(g)==len(p)==2 and g[0]>=510 and g[1]>=1950 and min(x['go'][area(1370,1490)])>.9*vd and min(x['go'][area(2960,3080)])>.9*vd and max(hi('go',ix) for ix in (v,h,h1))<.1 and min(x['brake'][h])>3 and min(x['brake'][h1])>3)
    r=dict(design=label,co=co,temp_C=temp,VDD=vd,go_count=len(g),pg_count=len(p),first_go_us=g[0] if len(g)else None,
       second_go_us=g[1] if len(g)>1 else None,pg_vdd_off_max_V=max(hi('pgd',h),hi('pgd',h1)),go_vh_off_max_V=hi('go',v),
       brake_vdd_off_min_V=min(min(x['brake'][h]),min(x['brake'][h1])),
       th_with_core_off_V=mass('xguard.th',h),VDD_sink_when_off_nA=mass('idd',h)*1e9,VH_sink_when_off_nA=mass('ihh',v)*1e9,
       VH_before_core_uA=-mass('ihh',h)*1e6,VDD_before_VH_uA=-mass('idd',v)*1e6,
       core_idle_both_on_uW=-mass('idd',area(1400,1490))*vd*1e6,held_heater_idle_uW=-mass('ihh',area(1400,1490))*3.3e6,passed=valid)
    for cat in ('18','33'):
        for a,b,kind in [(1,2,'vgs'),(1,0,'vgd'),(0,2,'vds'),(1,3,'vgb')]:
            best=(-1,'',-1)
            for dev,typ,pp in mos:
                if (cat=='33')!=typ.endswith('3'):continue
                diff=abs(x[pp[a]]-x[pp[b]])
                j=np.argmax(diff)
                if diff[j]>best[0]:best=(diff[j],dev,t[j])
            key='M'+cat+'_'+kind
            for field,val in zip(('_abs_V','_device','_at_us'),best):r[key+field]=val
    if (co,temp,vd)==('tt',27,1.8):
        group=['vdd','vh','pgd','go','brake','xguard.th','xguard.tc','xguard.ea','idd','ihh']
        save_trace('rail_'+label+'.csv',['time_us']+group,np.column_stack([t]+[x[k] for k in group]))
    return r
if __name__=='__main__':
    jobs=[(lab,'tt',27,1.8)for lab in ('A','B','C')]+[(lab,co,t,1.89)for lab,co,t in itertools.product(('A','B','C'),CO,TC)]
    outrows=execute(pulse,jobs,'results/supply_order',1,3)
    for key in ('VDD_sink_when_off_nA','VH_sink_when_off_nA','th_with_core_off_V','M18_vgs_abs_V','M18_vgd_abs_V','M33_vgs_abs_V'):
        print(key,min(r[key]for r in outrows),max(r[key]for r in outrows))
