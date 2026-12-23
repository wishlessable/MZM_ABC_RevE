"""External heater scan, readout and calibration for the existing 4-bit MZM loop.
No model files are changed. All real-valued fit inputs are accessible to a fixture.
"""
from pathlib import Path
import sys,os,re,csv,time,math
import numpy as np
from choose_code import fit,select
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'MZM_OTA'))
import ota as a
b=a.b
a.D=D
PR=a.PR
parallel=a.mapjobs
write=a.write
read=a.read
one=a.one
run=a.run
RATIOS=(.475,.5,.525)
BASE=(2.1,3.9,7.5,14.7)
VERS={'LP':(1,47.70,BASE),'S15':(1.5,47.70,BASE),'S20':(2,47.70,BASE),'S25':(2.5,47.70,BASE)}
VERS['S20R']=(2,46.90,(2.5,4.7,9.1,17.9))
PSET=['nom','plus','minus','light075','light115']
def resize(s,ver):
    sc,rf0,legs=VERS[ver]
    for name in a.FRONT:
        line=next(l for l in s.splitlines() if l.startswith('X'+name+' '))
        w=sc*(2 if name.endswith('n') else 5)
        s=one(s,line,re.sub(r'(?i)W=[0-9.]+U L=[0-9.]+U',f'W={w:g}U L={sc:g}U',line))
    s=one(s,'L=47.70U',f'L={rf0:.2f}U')
    for i,q in enumerate(legs):
        s=one(s,f'L={BASE[i]:g}U W=4U',f'L={q:g}U W=4U')
    return s
def design(ver,group='both',ratio=.5,corner='tt',temp=27,cp=3,tau=.5,step=50):
    deck=a.full('Matched','both' if group=='wide' else group,cp,tau,ratio,corner,temp,step)
    if group=='wide':
        # Also include the 8 trim switches, 6 LOS inverters and 7 high-R poly devices.
        deck,n=re.subn(r'(?m)^X(M\w+) 0 (\S+ \S+ \S+ \S+) TSMC18_([NP])MOS18 (W=\S+ L=\S+)$',
          lambda x:'X'+x[1]+' '+x[2]+' '+x[3].lower()+'ch_mac '+x[4]+' mismatchflag=1',deck)
        assert n==14 and deck.count('ch_mac ')==33
        deck,n=re.subn(r'(?m)^X(R\w+) 0 (\S+ \S+) TSMC18_Rpoly (L=\S+ W=\S+)$',r'X\1 \2 rppolyhri \3 mismatchflag=1',deck)
        assert n==7
    return resize(deck,ver)
def equipment(deck):
    # External fixture at ctrl (100 ohm) connected only in CAL, then removed.
    s=deck.split('.control')[0]
    s=re.sub('(?m)^Bpb.*$',lambda m:m[0].replace('ktrim','v(code)'),s)
    s=s.replace('v(flux)','v(flux)*v(factor)').replace('v(therm)+v(drift)','v(therm)+v(drift)+v(shift)')
    # DC Newton starting guesses only. These do not prescribe the solution.
    return s.replace('reltol=1e-4 abstol=1e-12 vntol=1e-6','reltol=1e-6 abstol=1e-14 vntol=1e-8')+'''.nodeset v(ctrl)=1.2 v(pd0)=.82 v(pd1)=.83 v(ref)=1.05 v(sense)=1.05 v(hd)=1 v(therm)=1.5 v(vb)=.5 v(pg)=1.1 v(los)=0 v(bn)=.54 v(ap)=.95 v(an)=.95
Vcode code 0 8
Vfactor factor 0 1
Voff shift 0 0
Vset drive 0 1
Vtest cal 0 0
Bforce ctrl 0 I=v(cal)*(v(ctrl)-v(drive))/100
.control
set wr_singlescale
set numdgt=13
'''
def batch(deck,cmds,seeds):
    ctrl=[];ff=[]
    for j,seed in enumerate(seeds):
        ctrl.extend(['setseed '+str(seed),'reset'])
        for cmd,vec in cmds:
            name=f'r{len(ff)}.dat'
            ctrl.extend([cmd,f'wrdata {name} {vec}','destroy all'])
            ff.append(name)
    arr,_=run(deck+'\n'.join(ctrl)+'\nquit\n.endc\n.end\n',ff)
    return [arr[j:j+len(cmds)] for j in range(0,len(ff),len(cmds))]
if __name__=='__main__':
    for v in VERS:
        s=equipment(design(v,'primitive'))
        (z,r),=batch(s,[('alter vtest=1\ndc Vset 0.90 1.25 .005','v(vh,hd) i(vhh) v(sense)'),('alter vtest=0\ndc Vcode 0 15 1','v(sense) v(phi) v(ref) i(vdd)')],[27510])
        f=fit(-1000*z[:,1]*z[:,2],z[:,3])
        print(v,f,'selected',select(f,r[:,1]),'phase center',np.degrees(r[8,2])-90,'power uW',-1.8e6*r[8,4],flush=True)
