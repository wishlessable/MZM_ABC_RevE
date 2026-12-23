"""TSMC18 monitor and thermal response checks. Run in place with local Qucs-S.
No model decks are copied. AC currents are referenced to the true electrical input.
"""
from pathlib import Path
import csv, sys, re, os, tempfile, subprocess as sp, math
from concurrent.futures import ThreadPoolExecutor
import numpy as np

sys.dont_write_bytecode=True
D=Path(__file__).resolve().parent
for sibling in ['MZM_ABC_v1','MZM_TIA_LP','MZM_LP_Stability']:
    sys.path.insert(0,str(D.parent/sibling))
import run as abc
import compare as tia
import local_return as lr
abc.BASE=D
PR=abc.PROJECT
Q=abc.BIN/'qucs-s.exe'
MODEL=abc.MODEL
ORIG=(D.parent/'MZM_LP_Loop/Centered/LP_BiasTrim_centered.cir').read_text(encoding='ascii')
CORNERS=[(c,t) for c in ['tt','ff','ss','fs','sf'] for t in [27,-20,70]]
TRIMS={0.475:2,0.5:8,0.525:13}
def write(name,rows):
    abc.write(name,rows)
def read(name):
    with (D/name).open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def parallel(fn,items,workers=4):
    with ThreadPoolExecutor(max_workers=workers) as pool:
        return list(pool.map(fn,items))
def replace(s,x,y,n=1):
    assert s.count(x)==n,(x,s.count(x))
    return s.replace(x,y)
def mim(s,side):
    s,n=re.subn(r'(?m)^(XCf0 .*?TSMC18_Cmim )Lt=25U Wt=25U',lambda m:m[1]+f'Lt={side:g}U Wt={side:g}U',s)
    assert n==1
    return s
def make(side=25,rz=0,cp=3,tau=0.5,ratio=0.5,corner='tt',temp=27,ci=1,flux=1,drift=0,step=50):
    s=mim(ORIG,side)
    s=replace(s,' 3P ',f' {cp:g}P ',2)
    if rz>0:
        s=replace(s,'Cint 0 ctrl  1N',f'Rz capx ctrl  {rz:g}MEG tc1=0.0 tc2=0.0\nCint 0 capx  {ci:g}N')
    else:
        s=replace(s,'Cint 0 ctrl  1N',f'Cint 0 ctrl  {ci:g}N')
    for a,b in [('tth=500u',f'tth={tau*1e3:g}u'),('ratio=0.5',f'ratio={ratio:g}'),('ktrim=8',f'ktrim={TRIMS[ratio]}'),(' tt_lib',f' {corner}_lib'),('.temp 27',f'.temp {temp}'),('DC 1 PWL',f'DC {flux:g} PWL'),('DC 0 AC 1 PWL',f'DC {drift:g} AC 1 PWL'),('tran 50u 540m 0 50u',f'tran {step:g}u 540m 0 {step:g}u')]:
        s=replace(s,a,b)
    return s
def execute(deck,files):
    with tempfile.TemporaryDirectory(dir=D,prefix='sp_') as path:
        wd=Path(path)
        msg=tia.spice(wd,deck)
        if 'modes selected: hs' not in msg or re.search('skipp.*model|singular matrix|unrecognized',msg,re.I):
            raise ValueError(msg[-780:])
        vals=[np.loadtxt(wd/f,skiprows=1) for f in files]
        assert all(np.isfinite(v).all() for v in vals)
        return vals,msg
def bandwidth(f,z):
    db=20*np.log10(abs(z/z[0]))
    first=np.flatnonzero(db<=-10*np.log10(2))[0]
    band=slice(first-1,first+1)
    hz=10**np.interp(-10*np.log10(2),db[band][::-1],np.log10(f[band][::-1]))
    return hz/1e6,max(db)
def local(args):
    side,cp,ratio,co,tmp=args
    deck=lr.circuit(2,5,TRIMS[ratio],co,tmp,ratio,47.70,cp)
    deck=mim(deck,side)
    (ds,dh),msg=execute(deck,['series.dat','shunt.dat'])
    assert ds.shape==dh.shape==(1441,21) and np.array_equal(ds[:,0],dh[:,0])
    f=ds[:,0]
    d1,d2=[d[:,1::2]+1j*d[:,2::2] for d in (ds,dh)]
    row=dict(Cf0_side_um=side,Cpd_pF=cp,ratio=ratio,K=TRIMS[ratio],corner=co,temp_C=tmp)
    for j,node in enumerate(['ref','sense']):
        a,b,ma,mb,_=d1[:,j*5:j*5+5].T
        c,d,mc,md,z=d2[:,j*5:j*5+5].T
        assert max(abs(a-b-1))<1e-9 and max(abs(ma+mb))<1e-12
        assert max(abs(c-d))<1e-12 and max(abs(mc+md+1e-6))<1e-14
        det=a*d-b*c
        y11,y12,y21,y22=(-ma*d+mc*b)/det,(ma*c-mc*a)/det,(-mb*d+md*b)/det,(mb*c-md*a)/det
        ret=(y12+y21)/(y11+y22)
        assert np.max(abs(1/(y11+y12+y21+y22)-c/1e-6)/abs(c/1e-6))<1e-8
        fc,pm=lr.metrics(f,ret)
        bw,peak=bandwidth(f,z)
        for key,v in [('fc_MHz',fc),('PM_deg',pm),('bw_MHz',bw),('peak_dB',peak),('Z_kohm',abs(z[0])*1e3)]:
            row[node+'_'+key]=v
    return row
def meta(job):
    side,rz,cp,tau,ratio,co,tmp,ci,flux,drift=job
    return dict(Cf0_side_um=side,Rz_Mohm=rz,Cpd_pF=cp,tau_ms=tau,ratio=ratio,K=TRIMS[ratio],corner=co,temp_C=tmp,Cint_nF=ci,flux=flux,drift_rad=drift)
def ac(job,par=0):
    deck=make(*job).split('destroy all')[0]+'quit\n.endc\n.end\n'
    if par>0:deck=replace(deck,'Rz capx ctrl',f'Cpad ctrl 0 {par:g}p\nRz capx ctrl')
    (a,),_=execute(deck,['freq.dat'])
    freq,db,ph=a.T
    assert len(freq)==481 and abs(freq[-1]-1e7)<1
    idx=np.flatnonzero((db[:-1]>=0)!=(db[1:]>=0))
    i=idx[0]
    f=db[i]/(db[i]-db[i+1])
    fc=freq[i]*(freq[i+1]/freq[i])**f
    p=np.rad2deg(np.unwrap(np.deg2rad(ph)))
    pm=180+p[i]+f*(p[i+1]-p[i])
    loop=10**(db/20)*np.exp(1j*np.deg2rad(ph))
    return dict(**meta(job),ug_Hz=fc,PM_deg=pm,crossings=len(idx),min_distance=min(abs(1+loop)),low_dB=db[0])
def full(job,step=50,dump=None,extra=None):
    s=make(*job,step=step)
    if extra:
        for a,b in extra.items():s=replace(s,a,b)
    (a,d),msg=execute(s,['freq.dat','time.dat'])
    row=abc.measure('lpcomp',job[5],job[6],d,a)
    del row['case'],row['corner'],row['temp_C']
    row['worst_active_deg']=max(abs(d[(d[:,0]>.26015)&(d[:,0]<.36),1]))
    row['peak_ctrl_V']=max(d[:,4])
    if dump:
        (D/(dump+'.cir')).write_text(s,encoding='ascii')
        (D/(dump+'.log')).write_text(msg,encoding='utf-8')
        np.savetxt(D/(dump+'_AC.csv'),a,header='f_Hz,gain_dB,phase_deg',comments='',fmt='%.12g',delimiter=',')
        np.savetxt(D/(dump+'_Time.csv'),d,header='time_s,error_deg,Pheat_mW,err_mV,ctrl_V,flux_pu,los_V,ref_V,sense_V,drift_rad,Idd_A,Ihh_A,hd_V,vh_V,vdd_V,pd0_V,pd1_V',comments='',fmt='%.12g',delimiter=',')
    return dict(**meta(job),max_step_us=step,**row)

def explore():
    # The local 2-terminal MIM model covers sides up to 30 um.
    jobs=[(s,cp,ratio,c,t) for s in [25,26,27,28,29,30] for cp in [3,8,12] for ratio,c,t in [(.5,'tt',27),(.475,'ff',70),(.5,'ff',70),(.525,'ff',70)]]
    checks=parallel(local,jobs)
    write('MIM_scan.csv',checks)
    for s in [25,26,27,28,29,30]:
        a=[x for x in checks if x['Cf0_side_um']==s]
        print(s,'min PM ref/sense, TT BW ref, max peak ref @3/8/12',[(round(min(r['ref_PM_deg'] for r in a if r['Cpd_pF']==cp),2),round(min(r['sense_PM_deg'] for r in a if r['Cpd_pF']==cp),2),round(next(r['ref_bw_MHz'] for r in a if r['Cpd_pF']==cp and r['corner']=='tt'),3),round(max(r['ref_peak_dB'] for r in a if r['Cpd_pF']==cp),2)) for cp in [3,8,12]],flush=True)
    values=[0,.68,1,1.5,1.8,2,2.2,2.4,2.7,3.3,3.9,4.7]
    jobs=[(28,rz,8,tau,ratio,c,t,1,1,0) for rz in values for tau in [.1,.5,2,5] for ratio,c,t in [(.5,'tt',27),(.475,'ff',70),(.525,'ss',-20),(.525,'ff',-20)]]
    rows=parallel(ac,jobs);write('Rz_scan.csv',rows)
    for rz in values:
        a=[x for x in rows if x['Rz_Mohm']==rz]
        print(rz,'PMmin, fc range @.1/.5/2/5ms',[(round(min(r['PM_deg'] for r in a if r['tau_ms']==tau),1),round(min(r['ug_Hz'] for r in a if r['tau_ms']==tau),1),round(max(r['ug_Hz'] for r in a if r['tau_ms']==tau),1)) for tau in [.1,.5,2,5]],flush=True)
if __name__=='__main__':explore()
