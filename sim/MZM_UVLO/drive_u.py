"""C2 output kick investigation. Resize only the logic responsible for the transitions.
The timer NAND in this test has a single instance. No changes to shared SPI gates.
The exploratory cuts and the confirmed corner pairs are different datasets.
"""
import guard_edge as old
from guard_edge import inputs,observe,marker,width
from envu import *
from itertools import product
TEST=D/'diagnostics'/'drive'
def resize(s,a,b,c,n=None,pbuf=2,nbuf=1):
    # a is final comparator PMOS width, b is NAND width in UvBoth, c is local timer NAND width
    # n is the final comparator NMOS width. It is unchanged unless requested explicitly.
    original=s
    assert len(re.findall(r'(?mi)^X\S+ .* BtNd2$',s))==1
    assert 'Xrn vp late pgd gob BtNd2' in s
    for group,devs,w in [('UvCmp',['MB3P'],a),('UvBoth',['MC','MH','MK','ML'],b),
                         ('BtNd2',['Mgp0','Mgp1','Mgn0','Mgn1'],c),('UvCmp',['MB3N'],1 if n is None else n),
                         ('UvBoth',['MBufP'],pbuf),('UvBoth',['MBufN'],nbuf)]:
        assert .4<=w<=20
        for part in devs:
            reg=r'(?m)^('+part+r' .*? W=)'+('1' if part in ('MB3N','MBufN') else '2')+r'U( L=0.36U)$'
            s,k=re.subn(reg,lambda m:m[1]+f'{w:g}U'+m[2],s)
            assert k==1,(part,k)
    assert re.sub('W=[0-9.]+U','W=VU',original)==re.sub('W=[0-9.]+U','W=VU',s)
    return s
def tc(co,t,vc=1.89,vh=3.3,kind='medium'):
    return (co+str(t).replace('-','n')+'v'+str(round(vc*100)),co,t,vc,vh,0,kind)
def circuit(code,job):
    z,ns,mos=inputs(*job)
    s=resize(z,*code)
    assert len(ns)==len(set(ns))
    return s,ns,mos
def point(code,job,check=False,ticks=(),k=0,extra=False):
    s,ns,mos=circuit(code,job)
    if ticks:s=s.replace('.control\n',marker(ticks)+'.control\n')
    old.HEREOUT=TEST
    q,centers=observe(s,ns,mos,k,check,False)
    path=TEST/(q['source_id']+'.npz')
    with np.load(path) as f:y=f['data']
    x=dict(zip(['time']+ns+['idd','ihh'],y.T));t=x['time']*1.e6
    x['0']=np.zeros_like(t)
    v=job[3];pre=(t>1100)&(t<1199);stop=(t>1200)
    assert pre.sum()>2 and min(x['pgd'][pre])>.95*v
    for name in ('pgd','go'):
        assert len(edge(t,x[name],v/2))==len(edge(t,x[name],v/2,False))==1
    assert len(edge(t,x['oh'],v/2))==len(edge(t,x['oh'],v/2,False))==1
    go=edge(t,x['go'],v/2)[0];pg=edge(t,x['pgd'],v/2)[0]
    e=edge(t,x['xstart.gob'],v/2,False)[0]
    assert 100<go-pg and -.02<(go-e)<.02
    i=(t>e-.004)&(t<e+.012)
    vgs=x['pgd']-x['xstart.foot']
    p18=-(x['vdd']*x['idd']+x['vh']*x['ihh'])*1e6
    mpeak=[(np.max(abs(x[pin[i]][stop]-x[pin[j]][stop])),n,ty) for n,f,pin in mos if not f.endswith('3')for i,j,ty in [(0,2,'ds'),(1,0,'gd'),(1,2,'gs'),(1,3,'gb')]]
    pmax,nmax,term=max(mpeak)
    allmax=max((np.max(abs(x[pin[i]]-x[pin[j]])),n,ty) for n,f,pin in mos if not f.endswith('3') for i,j,ty in [(0,2,'ds'),(1,0,'gd'),(1,2,'gs'),(1,3,'gb')])
    w=(t>1200)&(t<1229)
    details=dict(co=job[1],temp_C=job[2],VDD=v,VH=job[4],solver=job[-1],P_um=code[0],Both_um=code[1],Timer_um=code[2],N_um=code[3] if len(code)>=4 else 1,
                 pgd_rise_us=pg,go_rise_us=go,timer_us=go-pg,men_sampled_V=(np.max(vgs[i]) if np.any(i) else None),gob_us=e,static_uW=float(np.mean(p18[pre])),
                 late_over_mV=(q['late_peak_V']-v)*1000,max_fall_V=pmax,device_fall=nmax,term_fall=term,peak_V=allmax[0],
                 device_peak=allmax[1],term_peak=allmax[2],falling_oc_min_V=np.min(x['oc'][w]),hash_src=digest(s))
    if len(code)>4:details.update(Pbuffer_um=code[4],Nbuffer_um=code[5])
    if extra:
        return dict(**details,**q),centers,x,mos
    return dict(**details,**q),centers
def pilot(check=False):
    TEST.mkdir(exist_ok=True,parents=True)
    rows=[]
    for code in [(2,2,2),(2,.6,2),(6,2,2),(6,.6,2),(2,.6,.6),(6,.6,.6),(4,1,1),(6,.4,.4),(10,.4,.4),(6,.6,.6,3)]:
        q,cs=point(code,tc('tt',-20),check)
        # Place a 10 ps pitch over the same falling transition for width screening.
        u=round(cs[0]/10)*10
        ticks=list(range(u-4000,u+12001,10))
        r,cs=point(code,tc('tt',-20),check,ticks,10)
        print(code,*[round(r[key],5)for key in ['OC_excess_mV','OC_halfwidth_ps','late_over_mV','max_fall_V','peak_V','go_from_oh_ns','go_rise_us','static_uW']],r['device_fall'],r['device_peak'],flush=True)
        rows.append(r)
        if not check:write('diagnostics/drive/pilot.csv',rows)
    write('results/drive_pilot.csv',rows)
    return rows
if __name__=='__main__'and 'pilot'in sys.argv:pilot('--check'in sys.argv)


def buf(check=False):
    # Sweep the immediate buffer on rawok. Screen on an identical 10 ps time lattice.
    # Do not optimise the foundry ratings here, compare the full terminal set.
    rows=[]
    for bp,bn in [(2,1),(4,1),(6,.6),(6,1),(6,2),(2,.4),(1,.5),(.6,.4),(2,2),(1,2),(.4,2),(4,4)]:
        code=(4,.4,.6,1,bp,bn)
        z,ns,mos=circuit(code,tc('tt',-20))
        ticks=list(range(1218247000,1218270001,10))
        r,cs,x,_=point(code,tc('tt',-20),check,ticks,10,True)
        t=x['time']*1.e6;ix=t>=1200;v=1.89
        r.update(rawok_hi_mV=(max(x['xguard.xboth.rawok'][ix])-v)*1e3,rawok_lo_mV=min(x['xguard.xboth.rawok'][ix])*1e3,
                 ox_hi_mV=(max(x['xguard.xboth.x'][ix])-v)*1.e3)
        r['MOS_area_change_um2']=.36*(2*(4-2)+4*(.4-2)+4*(.6-2)+bp+bn-3)
        print(bp,bn,*[round(r[key],4)for key in ['OC_excess_mV','rawok_hi_mV','rawok_lo_mV','max_fall_V','peak_V','go_from_oh_ns','go_rise_us','MOS_area_change_um2']],r['device_fall'],r['device_peak'],flush=True)
        rows.append(r)
        if not check:write('diagnostics/drive/buf.csv',rows)
    write('results/drive_buffer.csv',rows)
    return rows
if __name__=='__main__'and 'buf'in sys.argv:buf('--check'in sys.argv)

