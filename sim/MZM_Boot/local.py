"""Use the existing local PDK, without altering it or the previous simulation directory."""
from pathlib import Path
import sys,os,csv,math,re,subprocess as sp,hashlib,tempfile,time,itertools,json
import numpy as np
from concurrent.futures import ThreadPoolExecutor,as_completed
sys.dont_write_bytecode=True
D=Path(__file__).resolve().parent
TEMP=D.parent/'MZM_Temp'
sys.path.insert(0,str(TEMP))
import common as lib
PR,MODEL,NG,Q=lib.PR,lib.MODEL,lib.NG,lib.Q
SNAP=D/'Qucs'
def run(deck,outputs=('wave.dat',),timeout=180,verbose=False,addfiles=None,stats=None):
    with tempfile.TemporaryDirectory(dir=D,prefix='ng_') as dr:
        wd=Path(dr)
        (wd/'.spiceinit').write_text('set ngbehavior=hs\nset num_threads=1\nset sourcepath = ( . '+os.path.relpath(MODEL,wd).replace('\\','/')+' )\n',encoding='ascii')
        (wd/'boot.cir').write_text(deck,encoding='ascii')
        if addfiles:
            for f,txt in addfiles.items():(wd/f).write_text(txt,encoding='ascii')
        s=sp.run([str(NG),'-b','boot.cir'],cwd=wd,capture_output=True,timeout=timeout,creationflags=sp.CREATE_NO_WINDOW)
        msg=(s.stdout+s.stderr).decode('utf8','replace').replace('\r','')
        if verbose:print(msg[:1400],msg[-320:])
        alerts=[a for a in msg.splitlines() if re.search('warning|error|invalid|unknown|aborted|failed|fatal|not found|singular matrix|timestep too small',a,re.I)]
        if stats is not None:
            n1=msg.count("Warning: Dynamic gmin stepping failed")
            n2=msg.count('Note: True gmin stepping completed')
            stats['dynamic_gmin']=msg.count('Note: Dynamic gmin stepping completed')
            stats['fallback_gmin']=n2
            if n2>=n1 and n2>0:
                alerts=[v for v in alerts if v.strip()!='Warning: Dynamic gmin stepping failed']
        if s.returncode or alerts or 'modes selected: hs' not in msg:raise RuntimeError(str(alerts[:4])+msg[-940:])
        result=[np.loadtxt(wd/name,ndmin=2) for name in outputs]
        assert all(np.isfinite(a).all() for a in result)
        return result[0] if len(outputs)==1 else result
def write(path,rows):
    path=D/path
    rows=list(rows)
    assert len(rows)>0
    with path.open('w',encoding='utf-8-sig',newline='') as out:
        csvw=csv.DictWriter(out,fieldnames=list(rows[0]))
        csvw.writeheader();csvw.writerows(rows)
def read(path):
    with (D/path).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def edge(t,y,thr=.5,up=True):
    indices=np.flatnonzero((y[:-1]<thr)&(y[1:]>=thr) if up else (y[:-1]>=thr)&(y[1:]<thr))
    return t[indices]+(thr-y[indices])*(t[indices+1]-t[indices])/(y[indices+1]-y[indices])
PDK=""".lib 'cmn018_assp_v1d3_usage.l' {co}_lib
.temp {temp}
.options method=gear maxord=2 reltol=1e-4 abstol=1e-11 vntol=1e-6
"""
def control(tstop='1m',step='1u',vec='v(vdd)',seed=None):
    reset=f'setseed {seed}\nreset\n' if seed else ''
    return f'''.control
set wr_singlescale
set numdgt=12
{reset}tran {step} {tstop} 0 {step} uic
wrdata wave.dat {vec}
quit
.endc
.end
'''
def digest(data):return hashlib.sha256(data if isinstance(data,bytes) else data.encode()).hexdigest()
def micron(x):return f'{x:g}u'
def us(t):return f'{t:.10g}u'
def save_trace(name,cols,x):
    np.savetxt(D/'traces'/name,x,delimiter=',',header=','.join(cols),comments='',fmt='%.11g')

