"""Isolate VH recovery with the unmodified Qucs-exported monitor, timer, clamp and wrappers.
Only the timer load and reset context are simplified. Compare identical ramps early and late
in elapsed SPICE time. Never count these runs as SPI transactions or full-system locks.
"""
from main_resolution import source_of,OPT0,D,NG,MODEL,digest,raw,edge,write
from pathlib import Path
import os,sys,re,tempfile,time
import numpy as np
import subprocess as sp
R=D/'diagnostics'/'rise_pair'
NAMES='TSMC18_PMOS18 TSMC18_NMOS18 TSMC18_Cmim TSMC18_Rpoly TSMC18_NMOS33 MZMTemp_PNP5 MZMUVLO_MimArray BtInv BtNd2 BtInv4 IcWait2 UvSenseC UvCmp UvBoth UvGuardC UvBrake'.split()
NODES='vdd vh oc oh pgd waitn go brake xguard.bc xguard.bh xguard.ea xguard.tc xguard.th xguard.xboth.slow xguard.xheat.raw xguard.xheat.buf'.split()
def build(start_us,mesh,klu):
    src=source_of('BiasIC_Main')
    assert OPT0 in src and 'VHH vh  0 PWL(0u 0 100u 3.3 320000u 3.3 320025u 2.8 322000u 2.8 322025u 3.3)' in src
    sub={k:z for z,k in re.findall(r'(?ms)^(\.SUBCKT (\S+) .*?^\.ENDS[^\n]*)',src)}
    cells=[sub[s] for s in NAMES]
    assert len(cells)==16
    supply=[x for x in src.splitlines() if x.startswith(('Vdig ','Vuvc ','Vuvh ','XGuard ','XBrake ','.lib ','.temp '))]
    assert len(supply)==7
    vson=' '.join('v('+n+')'for n in NODES)
    text=['* C2 exported analog subcircuits, preregulated VDD, VH recovery',*cells,*supply,
          OPT0.replace('method=gear','klu method=gear') if klu else OPT0,
          'VDD vdd 0 DC 1.8','VHH vh 0 PWL(0 2.8 %du 2.8 %du 3.3)'%(start_us,start_us+25),
          'Vdis valid 0 DC 0','XStart vp pgd waitn go IcWait2','Cload go 0 180f',
          'Rzero capx ctrl 2.7meg','Cint capx 0 1n','Cgate ctrl 0 1p']
    # All tests use the SAME coarse schedule relative to the VH recovery, down to 20 ns
    # near the supply turn-on point and 1 us while the MIM timer charges.
    a=set(range(-3_000_000,500_000_001,1_000_000))
    a.update(range(0,25_000_001,100_000))
    a.update(range(12_000_000,13_000_001,20_000))
    if mesh in ('base','fine'):
        a.update(range(12_300_000,12_700_001,400))
    if mesh=='fine':
        a.update(range(12_380_000,12_550_001,100))
        a.update(range(12_450_000,12_480_001,10))
        a.update(range(12_463_000,12_467_001,2))
    pts=' '.join((f'{(start_us+t//1000000)}.{t%1000000:06d}'.rstrip("0").rstrip(".")+'u '+str(1-i%2)) for i,t in enumerate(sorted(a)))
    text+=['Vpoint detached 0 PWL(0 0 '+pts+')','.control','set filetype=binary','save '+vson,
           'tran 12u %du 0 500u'%(start_us+500),'write subset.raw '+vson,'quit','.endc','.end']
    return '\n'.join(text)+'\n'
def solve(start_us,mesh,klu,check=False,*,alternate=None,location=None,label=None,limit=240):
    key='Rise_%s_%d_%s'%('KLU' if klu else 'SP',start_us//1000,mesh)
    s=build(start_us,mesh,klu)
    where=R
    if alternate is not None:
        assert alternate!=s and location!=R and location.parent==R.parent and label and label.isalnum()
        key=label+'_'+key
        where=location
        s=alternate
    where.mkdir(exist_ok=True,parents=True)
    fp=where/(key+'.cir');lg=where/(key+'.log');rp=where/(key+'_run.raw')
    if fp.exists():
        assert fp.read_text('ascii')==s
    else:
        assert not check
        fp.write_text(s,'ascii')
    if not lg.exists():
        assert not check and not rp.exists()
        with tempfile.TemporaryDirectory(dir=D,prefix='rise_') as work:
            w=Path(work);mp=os.path.relpath(MODEL,w).replace('\\','/')
            assert mp.isascii()
            (w/'.spiceinit').write_text('set ngbehavior=hs\nset filetype=binary\nset num_threads=1\nset sourcepath = ( . '+mp+' )\n','ascii')
            (w/'run.cir').write_text(s,'ascii')
            try:
                p=sp.run([str(NG),'-b','run.cir'],cwd=w,timeout=limit,capture_output=True,creationflags=sp.CREATE_NO_WINDOW)
                msg=(p.stdout+p.stderr).decode('utf8','replace')
                if not p.returncode and 'ngspice-47 done' in msg and not re.search(r'error|warning|abort|too small|failed|fatal',msg.replace('Note: Voltage based truncation error correction selected',''),re.I):
                    rp.write_bytes((w/'subset.raw').read_bytes())
            except sp.TimeoutExpired as x:
                msg=((x.stdout or b'')+(x.stderr or b'')).decode('utf8','replace')+f'\nTime limit reached at {limit} seconds.'
            lg.write_text(msg,'utf8')
    m=lg.read_text('utf8')
    assert ('Using KLU' if klu else 'Using SPARSE 1.3') in m
    q=dict(run=key,solver='KLU' if klu else 'SPARSE',t0_ms=start_us/1000,marker=mesh,
           source_sha=digest(s),status=None,points=None,oh_us=None,pgd_us=None,go_us=None,oc_min_V=None,oc_min_t_ns=None,
           oh_at_VH_V=None,detected=None,OH_delta_system_ns=None,PGD_delta_system_ns=None,GO_delta_system_ns=None,delayed_rise_count=None)
    if not rp.is_file():
        q['status']='solver stopped'if 'timestep too small'in m.lower()else 'time limit'if 'Time limit reached'in m else 'other error'
        if q['status']=='other error':raise RuntimeError(m[-950:])
        return q
    data=raw(key,where)
    a=metrics(data,start_us)
    for sign in ['oh','pgd','go']:
        q[sign+'_us']=a[sign+'_us']
    q.update(status='complete',points=len(data['time_s']),oc_min_V=a['oc_min_V'],oc_min_t_ns=a['oc_min_t_ns'],
             oh_at_VH_V=a['oh_at_VH_V'],delayed_rise_count=a['delayed_rise_count'],detected=a['detected'])
    return q
def metrics(d,start_us):
    t=(d['time_s']-start_us*1e-6)*1e6
    w=(t>=-20)&(t<=499.999)
    t=t[w]
    x={k:d[k][w]for k in ['oc','oh','pgd','go','vdd','vh']}
    assert (t[0]<0 and t[-1]>480 and min(x['oc'])>1.20 and min(x['vdd'])>1.7999 and max(x['vdd'])<1.8001)
    assert max(abs(x['vh']-(2.8+.5*np.clip(t/25,0,1))))<1e-7
    r={}
    for name in ('oh','pgd','go'):
        u=edge(t,x[name],.90)
        assert len(u)==1 and len(edge(t,x[name],.90,False))==0,(name,len(u))
        r[name+'_us']=u[0]
    oh=r['oh_us'];ix=np.flatnonzero((t>oh-.003)&(t<oh+.012))
    assert len(ix)>0
    mm=ix[np.argmin(x['oc'][ix])]
    r.update(oc_min_V=x['oc'][mm],oc_min_t_ns=(t[mm]-oh)*1000,oh_at_VH_V=np.interp(oh,t,x['vh']),delayed_rise_count=len(edge(t,x['go'],.90)),
          detected=bool(0<oh<r['pgd_us']<25 and 125<r['go_us']<490))
    return r
def against_system():
    from main_resolution import DEST,PREVIEW
    rows=[]
    for name,p in [('BiasIC_Main',PREVIEW),('Main_base5',DEST)]:
        d=raw(name,p)
        q=metrics(d,322000)
        rows.append(dict(name=name,**q))
    write('results/rise_system.csv',rows);return rows[0]
def report(check=False,pilot=False):
    base=against_system()
    print('system',base,flush=True);rows=[]
    for mesh in (('coarse',)if pilot else ('coarse','base','fine')):
        for start in (2000,322000):
            for klu in (False,True):
                a=solve(start,mesh,klu,check)
                if a['status']=='complete':
                    for k in ['oh','pgd','go']:a[k.upper()+'_delta_system_ns']=1000*(a[k+'_us']-base[k+'_us'])
                rows.append(a)
                print(a['run'],a['status'],a['points'],a['oh_us'],a['pgd_us'],a['go_us'],a['oc_min_V'],flush=True)
            assert build(start,mesh,True).replace('.options klu ','.options ')==build(start,mesh,False)
            if not check:write('diagnostics/rise_pair/progress.csv',rows)
    if not pilot:
        write('results/rise_pair.csv',rows)
    return rows
if __name__=='__main__':report('--check'in sys.argv,'--pilot'in sys.argv)

