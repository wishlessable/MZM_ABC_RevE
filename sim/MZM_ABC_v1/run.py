"""Local regression of the Qucs-S MZM bias controller. Python 3.9 + NumPy.
Run from any directory. Only exports the saved schematic, never edits the project.
"""
import csv
import os
import re
import subprocess as sp
import tempfile
import uuid
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

import numpy as np

BASE = Path(__file__).resolve().parent
BIN = Path(r'C:\Users\__WINUSER__\Desktop\design\tools\Qucs-S-26.2.0\bin')
WORK = BASE.parents[1] / 'workspace'
PROJECT = WORK / 'MZM_ABC_v1_prj'
MODEL = Path.home() / 'QucsWorkspace/models/TSMC18'
DT = 'utf-8'
FLAGS = getattr(sp, 'CREATE_NO_WINDOW', 0)
CASES = [(c+'_'+str(t), c,t,{}) for c in ('tt','ss','ff','fs','sf') for t in (-20,27,70)]
CHANGES = {
 'gain_minus5pct':{'ratio=0.5':'ratio=0.475'},
 'gain_plus5pct':{'ratio=0.5':'ratio=0.525'},
 'gain_plus5pct_retrim':{'ratio=0.5':'ratio=0.525','L=50.75U':'L=53.3U'},
 'untrimmed': {'L=50.75U':'L=50U'},
 'offset_plus5mV':{'XMdp 0 ap sense':'Vos vp sense 5m\nXMdp 0 ap vp'},
 'offset_minus5mV':{'XMdp 0 ap sense':'Vos vp sense -5m\nXMdp 0 ap vp'},
 'leak_100pA':{'Cint 0 ctrl':'Ileak ctrl 0 100p\nCint 0 ctrl'},
 'leak_1nA':{'Cint 0 ctrl':'Ileak ctrl 0 1n\nCint 0 ctrl'},
 'tau_0p1ms':{'tth=500u':'tth=100u'},
 'tau_2ms':{'tth=500u':'tth=2m'},
 'tau_5ms':{'tth=500u':'tth=5m'},
 'Rheat_150':{'rhval=200':'rhval=150'},
 'Rheat_250':{'rhval=200':'rhval=250'},
 'Ppi_35mW':{'ppi=50m':'ppi=35m'},
 'lower_supplies':{'DC 1.8 PWL(0 0 100u 1.8)':'DC 1.71 PWL(0 0 100u 1.71)','DC 3.3 PWL(0 0 100u 3.3)':'DC 3.135 PWL(0 0 100u 3.135)'},
 'phase_minus0p5':{'v(therm)+v(drift)':'v(therm)+v(drift)-0.5'},
 'phase_plus2':{'v(therm)+v(drift)':'v(therm)+v(drift)+2'},
 'fine_step':{'tran 50u 540m 0 50u':'tran 10u 540m 0 10u'}
}
CASES += [(name,'tt',27,mod) for name,mod in CHANGES.items()]
def invoke(exe,args,work):
 r=sp.run([str(BIN/exe)]+args,cwd=work,stdout=sp.PIPE,stderr=sp.STDOUT,
          timeout=35,creationflags=FLAGS)
 msg=r.stdout.decode(DT,'replace').replace('\r','\n')
 if r.returncode: raise RuntimeError(msg[-1100:])
 return msg

def export(circuit='BiasLock'):
 fn='abc_export_'+uuid.uuid4().hex[:10]+'.cir'
 path=PROJECT/fn
 try:
  invoke('qucs-s.exe',['-n','--ngspice','-i',circuit+'.sch','-o',fn],PROJECT)
  net=path.read_text(encoding=DT)
 finally:
  path.unlink(missing_ok=True)
 assert len(re.findall(r'^XM',net,re.M))== (27 if circuit=='BiasLock' else 35)
 # Drop only the auto-generated math helper (none of these functions is used).
 net=re.sub(r'(?im)^\.include .*ngspice_mathfunc\.inc.*$', '',net)
 net='ABC v1 | exported Qucs-S circuit, supplied with hs mode\n'+net.split('\n',1)[1]
 net=net.replace('write custom#loop#.plot lgdb angle','wrdata freq.dat lgdb angle')
 net=re.sub(r'write custom#lock#.*','wrdata time.dat errdeg heater verr v(ctrl) v(flux) v(los) v(ref) v(sense) v(drift) i(vdd) i(vhh) v(hd) v(vh) v(vdd) v(pd0) v(pd1)',net)
 net=net.replace('.control','.control\nset numdgt=12\nset wr_singlescale\nset wr_vecnames')
 assert 'wrdata time.dat' in net and 'wrdata freq.dat' in net
 return net

def write(name,rows):
 with (BASE/name).open('w',newline='',encoding='utf-8-sig') as f:
  writer=csv.DictWriter(f,fieldnames=list(rows[0]))
  writer.writeheader()
  writer.writerows(rows)

def measure(tag,c,temp,d,a):
 t,e,p,ev,gate,flux,los,ref,sig,drift,idd,ih,hd,vh,vdd,pd0,pd1=d.T
 f,db,ph=a.T
 t=t*1e3
 assert np.isfinite(d).all() and np.isfinite(a).all()
 assert abs(t[-1]-540)<1e-5 and abs(f[-1]/1e7-1)<1e-5 and len(d)>10000
 assert np.all(np.diff(f)>0) and np.all(np.diff(t)>0)
 # Last out-of-band point + 1, at least 5 ms of subsequent dwell required.
 def dwell(v,start,end,threshold):
  ids=np.where((t>=start)&(t<end))[0]
  bad=ids[np.abs(v[ids])>threshold]
  j=bad[-1]+1 if len(bad) else ids[0]
  return round(t[j]-start,5) if j<len(t) and t[j]<=end-5 else None
 def sample(at):return np.searchsorted(t,at)
 def window(x,start,end):return x[(t>=start)&(t<end)]
 cross=np.flatnonzero((db[:-1]>=0)&(db[1:]<0))
 ug=pm=None
 if len(cross):
  k=cross[0]
  frac=db[k]/(db[k]-db[k+1])
  ug=f[k]*(f[k+1]/f[k])**frac
  pm=180+ph[k]+frac*(ph[k+1]-ph[k])
 i=sample(150)
 # Error here is relative to the requested falling branch, not phase modulo pi.
 stops=[160,210,260,310,360,540]
 maxerr=max(np.max(np.abs(window(e,end-5,end))) for end in stops)
 times=[dwell(e,left,right,1) for left,right in [(0,160),(160,210),(210,260),(380,540)]]
 shut=dwell(p,360,380,0.1)
 dark=np.max(window(p,365,380))
 passed=bool(all(x is not None for x in times) and maxerr<=1 and shut is not None and
             np.min(window(los,365,380))>1.4 and pm is not None and pm>=60 and
             len(cross)==1 and max(abs(window(e,260,360)))<=1)
 row=dict(case=tag,corner=c,temp_C=temp,criteria_met=passed,
          ug_Hz=ug,PM_deg=pm,downcrossings=len(cross),start_ms=times[0],
          plus_step_ms=times[1],minus_step_ms=times[2],dark_to_0p1mW_ms=shut,
          restart_ms=times[3],max_tail_deg=maxerr,initial_deg=e[i],
          second_deg=e[sample(205)],third_deg=e[sample(255)],
          flux075_deg=e[sample(305)],flux115_deg=e[sample(355)],
          flux_transient_abs_deg=max(abs(window(e,260,360))),end_deg=e[-1],
          peak_heater_mW=max(p),max_dark_mW=dark,gate_V=gate[i],Vref_V=ref[i],
          Vsense_V=sig[i],MPD0node_V=pd0[i],MPD1node_V=pd1[i],
          IdduA=-1e6*idd[i],core_mW=-1e3*idd[i]*vdd[i],Ih_mA=-1e3*ih[i],
          heater_mW=p[i],driver_mW=-1e3*hd[i]*ih[i],
          total_mW=-1e3*(idd[i]*vdd[i]+ih[i]*vh[i]),
          peak_driver_mW=max(-1e3*hd*ih),peak_current_mA=max(-1e3*ih))
 if tag in ('tt_27','tt_27_trim_8'):
  prefix='Trim' if tag.endswith('_8') else ''
  np.savetxt(BASE/(prefix+'Nominal.csv'),np.column_stack([t,d[:,1:]]),delimiter=',',fmt='%.11g',
    header='time_ms,error_deg,Pheat_mW,err_mV,ctrl_V,flux_pu,los_V,ref_V,sense_V,drift_rad,Idd_A,Ihh_A,hd_V,vh_V,vdd_V,pd0_V,pd1_V',comments='')
  np.savetxt(BASE/(prefix+'Loop.csv'),a,delimiter=',',fmt='%.11g',header='f_Hz,gain_dB,phase_deg',comments='')
  marks=[150,205,255,305,355,375,535]
  write(prefix+'Events.csv',[dict(time_ms=at,flux_pu=flux[j],drift_rad=drift[j],ref_V=ref[j],sense_V=sig[j],
             ctrl_V=gate[j],heater_mW=p[j],error_deg=e[j] if flux[j]>0 else '',los_V=los[j])
             for at in marks for j in [sample(at)]])
 return row

def run(case,net):
 name,c,tmp,params=case
 deck=net.replace(' tt_lib',' '+c+'_lib').replace('.temp 27','.temp '+str(tmp))
 for a,b in params.items():
  if deck.count(a)!=1:raise RuntimeError('Check change in schematic: '+a)
  deck=deck.replace(a,b)
 with tempfile.TemporaryDirectory(dir=BASE,prefix='run_') as path:
  dr=Path(path)
  src=os.path.relpath(MODEL,dr).replace('\\','/')
  (dr/'.spiceinit').write_text('set ngbehavior=hs\nset num_threads=1\nset sourcepath = ( . '+src+' )\n',encoding='ascii')
  (dr/'bench.cir').write_text(deck,encoding='ascii')
  msg=invoke('ngspice_con.exe',['-b','bench.cir'],dr)
  alerts=[l for l in msg.splitlines() if re.search('warning|error|invalid|unknown|skipp.*model|not found|fatal|timestep too small|aborted|singular matrix|failed|unrecognized',l,re.I)]
  if alerts or 'modes selected: hs' not in msg or 'TEMP = %.6f'%tmp not in msg:
   raise RuntimeError(name+' '+str(alerts[:5])+' '+msg[-350:])
  a=np.loadtxt(dr/'freq.dat',skiprows=1)
  d=np.loadtxt(dr/'time.dat',skiprows=1)
  return measure(name,c,tmp,d,a),msg

def main():
 net=export()
 (BASE/'BiasLock_export.cir').write_text(net,encoding='ascii')
 rows=[];log=[];problems=[]
 with ThreadPoolExecutor(max_workers=4) as ex:
  jobs={case[0]:ex.submit(run,case,net) for case in CASES}
  for tag,job in jobs.items():
   try:
    r,msg=job.result()
    rows.append(r)
    log.append('['+tag+']\n'+msg)
    print(tag,r['criteria_met'],r['PM_deg'],r['max_tail_deg'],flush=True)
   except Exception as exc:
    problems.append(tag+': '+str(exc));print(problems[-1],flush=True)
 (BASE/'run.log').write_text('\n'.join(log+problems),encoding=DT)
 if problems:raise RuntimeError('Review run.log. Incomplete sweep, summary not updated.')
 write('Corners.csv',rows[:15]);write('Sensitivity.csv',rows[15:])
 print('Corners passing:',sum(r['criteria_met'] for r in rows[:15]),'/ 15',flush=True)
if __name__=='__main__': main()
