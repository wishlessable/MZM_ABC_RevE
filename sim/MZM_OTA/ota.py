"""Monitor bias OTA and closed loop. Local engine and local PDK; no model files written.
All seed changes occur *before reset*, which re-evaluates the 1.8 V MOS macros.
"""
from pathlib import Path
import os,sys,csv,re,math,time,tempfile,subprocess as sp
from concurrent.futures import ThreadPoolExecutor
import numpy as np
sys.dont_write_bytecode=True
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'MZM_LP_Comp'))
import bench as b
ABC=D.parent/'MZM_LP_Comp'
REF=(ABC/'Test_3p_0p5ms.cir').read_text(encoding='ascii')
PR=b.PR
NG=b.abc.BIN/'ngspice_con.exe'
MODEL=b.MODEL
Q=b.Q
# Positive input is sense. W and L on the schematic are in um.
DIFF=('Mdp','Mdn')
LOAD=('Mlp','Mln')
TOP=('Mon','Mop')
BOT=('Mdi','Mout')
CASC=('Mcp','Mcn','Mcm','Mco')
BIAS=('Mpb','Mref','Mtail')
AMP=DIFF+LOAD+TOP+BOT+CASC+BIAS
FRONT=('M0p','M0n','M1p','M1n')
GROUPS={'off':(),'pair':DIFF,'load':LOAD,'top':TOP,'bottom':BOT,'cascode':CASC,'bias':BIAS,'ota':AMP,'front':FRONT,'both':AMP+FRONT}
assert len(set(AMP))==15
SIZES={'Base':{},'Mirror':{x:2 for x in TOP+BOT},'PairMirror':{x:2 for x in TOP+BOT+DIFF},
       'Matched':{x:2 for x in TOP+BOT+DIFF+LOAD},'Light':{x:1.5 for x in TOP+BOT+DIFF+LOAD}}
POINTS=[(1,0),(1,.35),(1,-.25),(.75,-.25),(1.15,-.25)]
VOUT=1.203295
VCM=1.046947
def write(name,rows):
    with (D/name).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
def read(name):
    with (D/name).open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def mapjobs(fun,jobs,workers=4):
    with ThreadPoolExecutor(workers) as p:return list(p.map(fun,jobs))
def one(s,a,c):return b.replace(s,a,c)
def run(deck,outputs,timeout=100):
    with tempfile.TemporaryDirectory(dir=D,prefix='tmp_') as dr:
        wd=Path(dr)
        (wd/'.spiceinit').write_text('set ngbehavior=hs\nset num_threads=1\nset sourcepath = ( . '+os.path.relpath(MODEL,wd).replace('\\','/')+' )\n',encoding='ascii')
        (wd/'amp.cir').write_text(deck,encoding='ascii')
        s=sp.run([str(NG),'-b','amp.cir'],cwd=wd,capture_output=True,timeout=timeout,creationflags=sp.CREATE_NO_WINDOW)
        msg=(s.stdout+s.stderr).decode('utf8','replace').replace('\r','')
        alerts=[a for a in msg.splitlines() if re.search('warning|error|invalid|unknown|aborted|failed|fatal|not found|singular matrix|timestep too small',a,re.I)]
        if s.returncode or alerts or 'modes selected: hs' not in msg:raise RuntimeError((str(alerts[:4])+msg[-700:])[:1600])
        result=[np.loadtxt(wd/name,ndmin=2) for name in outputs]
        assert all(np.isfinite(a).all() for a in result)
        return result,msg
def modline(line,version,group):
    m=re.match(r'^X(M\S+) 0 (\S+) (\S+) (\S+) (\S+) TSMC18_([NP])MOS18 W=([0-9.]+)U L=([0-9.]+)U$',line.strip())
    if not m:return line
    dev,d,g,s,bulk,ch,w,l=m.groups()
    if dev not in AMP+FRONT:return line
    mul=SIZES[version].get(dev,1)
    w,l=float(w)*mul,float(l)*mul
    assert l<=20 and w<=100
    geom=f'W={w:g}U L={l:g}U'
    base=dev+' '+d+' '+g+' '+s+' '+bulk
    if group!='primitive' and (dev in AMP or (dev in FRONT and group in ('front','both','off19'))):
        flag=int(dev in GROUPS.get(group,()))
        return 'X'+base+' '+ch.lower()+'ch_mac '+geom+f' mismatchflag={flag}'
    return f'X{dev} 0 {d} {g} {s} {bulk} TSMC18_{ch}MOS18 '+geom
def vary(s,version,group='primitive'):
    assert group in list(GROUPS)+['primitive','off19']
    lines=[modline(v,version,group) for v in s.splitlines()]
    for dev in AMP:assert sum(v.startswith('X'+dev+' ') for v in lines)==1
    return '\n'.join(lines)+'\n'
def full(version='Base',group='primitive',cp=3,tau=.5,ratio=.5,co='tt',temp=27,step=50):
    return vary(b.make(30,2.7,cp,tau,ratio,co,temp,1,1,0,step=step),version,group)
def instrument(s):
    # A zero-volt ammeter isolates the 15-device supply and a second reads the
    # output current. In lock mode the test conductance is exactly zero.
    lines=[]
    for l in s.split('.control')[0].splitlines():
        if any(l.startswith('X'+n+' ') for n in AMP):
            l=re.sub(r'\bvdd\b','vpa',l)
            l=l.replace(' ap sense ns ',' ap ip ns ').replace(' an ref ns ',' an im ns ')
            l=l.replace(' ctrl pg ',' aout pg ').replace(' ctrl nb ',' aout nb ')
        if l.startswith(('B0 ','B1 ')):l=l.replace('v(flux)','v(flux)*v(factor)')
        if l.startswith('Bphase '):l+=' + v(dshift)'
        lines.append(l)
    return '\n'.join(lines)+f'''
Vamps vdd vpa 0
Vread aout ctrl 0
Vmode mode 0 0
Vdtest dtest 0 0
Vcm cm 0 {VCM}
Vhold hold 0 {VOUT}
Vfactor factor 0 1
Vshift dshift 0 0
Bxp ip 0 V=(1-v(mode))*v(sense)+v(mode)*(v(cm)+v(dtest)/2)
Bxn im 0 V=(1-v(mode))*v(ref)+v(mode)*(v(cm)-v(dtest)/2)
Bclamp ctrl 0 I=v(mode)*(v(ctrl)-v(hold))
'''
def xfer(a):
    # Signed input null is sense minus ref at zero output current.
    x,y=a[:,:2].T
    ids=np.flatnonzero((y[1:]>=0)&(y[:-1]<0))
    assert len(ids)==1 and np.all(np.diff(x)>0),(len(ids),min(y),max(y))
    i=ids[0]
    z=x[i]-y[i]*(x[i+1]-x[i])/(y[i+1]-y[i])
    k=np.argmin(abs(x-z))
    assert 2<=k<len(x)-2
    p=np.polyfit(1e3*(x[k-2:k+3]-z),y[k-2:k+3]*1e9,3)
    gm=p[2]
    assert gm>0
    return z*1000,gm
def mcdeck(version,group,seeds,cmdpre='',allpoints=True):
    deck=instrument(full(version,group))
    ctrl=['.control','set wr_singlescale','set numdgt=13']
    outputs=[]
    for i,seed in enumerate(seeds):
        ctrl+=['setseed '+str(seed),'reset']
        if cmdpre:ctrl+=cmdpre.splitlines()
        pts=POINTS if allpoints else POINTS[:1]
        for j,(flux,drift) in enumerate(pts):
            filename=f'l{i}_{j}.dat'
            ctrl+=[f'alter vfactor = {flux:g}',f'alter vshift = {drift:g}','op',f'wrdata {filename} v(phi) v(ref) v(sense) v(ctrl) i(vamps) i(vread)','destroy all']
            if j==0:
                # Center the precise null sweep on the actual unforced locked voltage.
                # Independent I=0 interpolation, NOT the closed-loop voltage, gives Vos.
                ctrl[-1:-1]=['let left=v(sense)-v(ref)-0.0005','let right=v(sense)-v(ref)+0.00051','set lval=$&left','set rval=$&right']
            outputs.append(filename)
        ctrl+=['alter vfactor = 1','alter vshift = 0','alter vmode = 1','dc Vdtest $lval $rval 0.25m',f'wrdata v{i}.dat i(vread) i(vamps) v(ctrl)','destroy all']
        outputs.append(f'v{i}.dat')
    return deck+'\n'.join(ctrl)+'\nquit\n.endc\n.end\n',outputs
def samples(job):
    version,group,seeds,allpoints=job
    deck,files=mcdeck(version,group,seeds,allpoints=allpoints)
    data,log=run(deck,files)
    pts=POINTS if allpoints else POINTS[:1]
    m=len(pts)+1
    rows=[]
    for i,seed in enumerate(seeds):
        v=data[(i+1)*m-1]
        assert v.shape==(5,4) and max(abs(v[:,3]-VOUT))<1e-6
        vos,gm=xfer(v)
        dc=np.vstack(data[i*m:(i+1)*m-1])
        assert dc.shape==(len(pts),7)
        phi,ref,sense,ctrl,iv,out=dc[:,1:].T
        errors=np.degrees(phi)-90
        row=dict(version=version,block=group,seed=seed,Vos_mV=vos,Gm_uS=gm,Power_uW=1.8e6*iv[0],Vctrl_V=ctrl[0],
                 lock_input_mV=(sense[0]-ref[0])*1000,lock_err_deg=errors[0],max_abs_deg=max(abs(errors)),within_1deg=bool(max(abs(errors))<=1))
        row.update(dict(zip(['nom_deg','plus_deg','minus_deg','flux075_deg','flux115_deg'],errors)))
        rows.append(row)
    return rows
def stats(rows):
    s=dict(version=rows[0]['version'],group=rows[0]['block'],N=len(rows),pass_count=sum(int(r['within_1deg'] in [True,'True']) for r in rows))
    for k in ['Vos_mV','Gm_uS','Power_uW','lock_err_deg','max_abs_deg']:
        x=np.array([float(r[k]) for r in rows])
        for suffix,v in [('mean',x.mean()),('sd',np.std(x,ddof=1) if len(x)>1 else 0),('p95abs',np.percentile(abs(x),95)),('maxabs',abs(x).max())]:
            s[k+'_'+suffix]=v
    return s
if __name__=='__main__':
    for g in ['primitive','off','ota','both']:
        start=time.time()
        res=samples(('Base',g,[27510,27511,27512,27510],True))
        print(g,'elapsed',time.time()-start, 'reproduce',res[0]==res[-1])
        print(res[0]);print(res[1]['Vos_mV'],res[2]['Vos_mV'])
        assert res[0]==res[-1]
