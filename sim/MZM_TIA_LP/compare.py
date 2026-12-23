"""Dual monitor TIA, TSMC18. Run with python compare.py in this directory.
Input is a snapshot generated with Qucs-S -n --ngspice -i DualTIA.sch -o <file>.
All SPICE runs use the locally installed models. No model parameters are copied.
"""
import csv, math, os, re, subprocess as sp, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np

D = Path(__file__).resolve().parent
BIN = Path(r'C:\Users\__WINUSER__\Desktop\design\tools\Qucs-S-26.2.0\bin')
NG = BIN/'ngspice_con.exe'
PR = D.parents[1]/'workspace/MZM_ABC_v1_prj'
MODEL = PR.parent/'models/TSMC18'
src = (D/'DualTIA_Qucs.cir').read_text(encoding='utf8').split('.control')[0].splitlines()
assert src[0].startswith('* Qucs') and src[1].endswith('ngspice_mathfunc.inc"')
# No mathfunc.inc macros are invoked by this design.
base = 'DualTIA | local comparison from Qucs-S\n'+'\n'.join(src[2:])+'\n'
res = {n.lower():(p,m) for n,p,m in re.findall(r'^X(R\w+) 0 (\S+) (\S+) TSMC18_Rpoly',base,re.M)}
assert len(res)==7
names=['ref','sense']
variants={'Base':(4,10,8,46.87), 'Half':(2,5,8,46.87), 'Half10':(2,5,10,46.87),
          'Center':(2,5,8,47.70)}
def build(tag,corner='tt',temp=27):
    n,p,k,length=variants[tag]
    body=base.replace('tt_lib',corner+'_lib').replace('.temp 27','.temp '+str(temp))
    for mos,w in [('n',n),('p',p)]:
        body,count=re.subn('(?m)^(XM[01]'+mos+r' .*?W=)[\d.]+U L=1U',lambda m:m[1]+str(w)+'U L=1U',body)
        assert count==2
    body=body.replace('ktrim=8','ktrim='+str(k)).replace('L=46.87U','L='+format(length,'.2f')+'U')
    return body

def write(file,rows):
    with (D/file).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

def spice(wd,deck):
    (wd/'.spiceinit').write_text('set ngbehavior=hs\nset num_threads=1\nset sourcepath = ( . '+os.path.relpath(MODEL,wd).replace('\\','/')+' )\n',encoding='ascii')
    (wd/'bench.cir').write_text(deck,encoding='ascii')
    s=sp.run([str(NG),'-b','bench.cir'],cwd=wd,capture_output=True,timeout=90,creationflags=sp.CREATE_NO_WINDOW)
    msg=(s.stdout+s.stderr).decode('utf-8','replace').replace('\r','')
    if s.returncode or re.search('warning|error|invalid|unknown|aborted|failed|fatal|not found',msg,re.I):
        raise RuntimeError(msg[-1800:])
    return msg

def cmd(noiseonly=False):
    s='.control\nset wr_vecnames\nset wr_singlescale\nset numdgt=12\nop\n'
    s+='print v(pd0) v(pd1) v(ref) v(sense) v(_net0) v(t0) v(t1) v(t2) v(t3) i(vdd)\n'
    s+=''.join('print @b.x'+n+'.xcore.brend1[i]\n' for n in res)
    s+='destroy all\nac dec 160 10 1g\nwrdata ac.txt mag(v(ref)) mag(v(sense))\ndestroy all\n'
    for j,node in enumerate(names):
        s+=f'''alter @ipd{1-j}[acmag]=0
alter @ipd{j}[acmag]=1
noise v({node}) Ipd{j} dec 100 10 100k 1
print onoise_total inoise_total
setplot noise1
wrdata n{j}.txt inoise_spectrum onoise_spectrum
'''
        if j==0:
            s+='display\n'
        s+='destroy all\n'
    if not noiseonly:
        s+='tran 2n 2.2u 0 2n\nwrdata step.txt v(ref) v(sense)\n'
    return s+'quit\n.endc\n.end\n'

def val(msg,v):
    return float(re.search('(?m)^'+re.escape(v)+r'\s*=\s*(\S+)',msg)[1])

def aux_sources(msg):
    # The expanded ngspice HSPICE-mode Rpoly branches are B sources. Verify this
    # and add independent thermal current noise without loading the feedback.
    if re.search(r'(?im)^\s*onoise\S*\.xr(?:f)?\d\.',msg):
        raise ValueError('Rpoly already produces noise. Avoid double counting.')
    aux='* Sensitivity test: thermal noise only, Rpoly at DC V/I\n'
    for n,(a,b) in res.items():
        r=(val(msg,'v('+a+')')-val(msg,'v('+b+')'))/val(msg,'@b.x'+n+'.xcore.brend1[i]')
        assert 100<r<2e5
        # A 1k source resistor drives an ideal, infinite-input-impedance VCCS.
        # 4kT*1000 * gain^2 = 4kT/R; zero current for DC, AC and TRAN.
        aux+=f'Raux{n} aux{n} 0 1k\nGaux{n} {a} {b} aux{n} 0 {1/math.sqrt(1000*r):.13g}\n'
    return aux

def check_noise(wd,msg):
    rr={}
    tables=[]
    for j,node in enumerate(names):
        f,i,o=np.loadtxt(wd/f'n{j}.txt',skiprows=1).T
        assert len(f)==401 and np.all(np.diff(f)>0) and np.isclose(f[0],10) and np.isclose(f[-1],1e5)
        tables += [f,i*1e12,o*1e9] if not j else [i*1e12,o*1e9]
        for var,a,scale,unit in [('i',i,1e12,'pA'),('o',o,1e6,'uV')]:
            rms=scale*float(re.findall('(?m)^'+var+r'noise_total\s*=\s*(\S+)',msg)[j])
            assert abs(scale*np.sqrt(np.trapz(a*a,f))/rms-1)<0.0002
            rr[node+'_'+var+'n_'+unit]=rms
            band=(f<=1000.001)
            rr[node+'_'+var+'n_1k_'+unit]=scale*np.sqrt(np.trapz(a[band]**2,f[band]))
        rr[node+'_in_100Hz_pA_rtHz']=i[100]*1e12
    rr['diff_rms_uV']=math.hypot(rr['ref_on_uV'],rr['sense_on_uV'])
    return rr,np.column_stack(tables)

def sim(job):
    tag,corner,temp=job
    nominal=(corner=='tt' and temp==27)
    body=build(tag,corner,temp)
    wave=re.sub(r'(?m)^(Ipd[01] .*? DC (\d+)u AC 1)$',lambda m:m[1]+' PULSE('+m[2]+'u '+str(float(m[2])*1.1)+'u 0.2u 1n 1n 5u 10u)',body)
    assert wave.count('PULSE(')==2
    with tempfile.TemporaryDirectory(dir=D,prefix='job_') as path:
        wd=Path(path)
        msg=spice(wd,wave+cmd(not nominal))
        raw,nt=check_noise(wd,msg)
        ac=np.loadtxt(wd/'ac.txt',skiprows=1)
        step=np.loadtxt(wd/'step.txt',skiprows=1) if nominal else None
        assert ac.shape==(1281,3) and np.all(np.isfinite(ac)) and (not nominal or step[-1,0]>=2.199e-6)
        aux=aux_sources(msg)
        msg2=spice(wd,body+aux+cmd(True))
        assert 'onoise_raux' in msg2
        corrected,ntc=check_noise(wd,msg2)
        assert np.allclose(np.loadtxt(wd/'ac.txt',skiprows=1),ac,rtol=1e-7)
        assert np.all(ntc[:,1:]>=nt[:,1:])
        row=dict(version=tag,WN_um=variants[tag][0],WP_um=variants[tag][1],K=variants[tag][2],Rf0_L_um=variants[tag][3],
                 corner=corner,temp_C=temp,Idd_uA=-val(msg,'i(vdd)')*1e6,Power_uW=-val(msg,'i(vdd)')*1.8e6)
        for n in ('pd0','ref','pd1','sense'):
            row[n+'_V']=val(msg,'v('+n+')')
        row['error_mV']=1e3*(row['sense_V']-row['ref_V'])
        for j,node in enumerate(names):
            f=ac[:,0]
            z=ac[:,j+1]
            g=20*np.log10(z/z[0])
            a=np.flatnonzero(g<-10*np.log10(2))[0]
            bw=10**np.interp(-10*np.log10(2),g[a-1:a+1][::-1],np.log10(f[a-1:a+1][::-1]))
            row[node+'_Z_kohm']=z[0]/1e3
            row[node+'_bw_MHz']=bw/1e6
            row[node+'_peak_dB']=max(g)
            if not nominal:
                for metric in ('_overshoot_pct','_undershoot_pct','_settle_1pct_ns'):
                    row[node+metric]=''
                continue
            t=(step[:,0]-2e-7)*1e9
            v=step[:,j+1]
            v0=np.mean(v[t<-20])
            v1=np.mean(v[t>1800])
            assert v1>v0 and np.ptp(v[t>1800])<(v1-v0)*1e-4
            y=(v-v0)/(v1-v0)
            row[node+'_overshoot_pct']=100*max(0,np.max(y)-1)
            row[node+'_undershoot_pct']=100*max(0,-np.min(y))
            row[node+'_settle_1pct_ns']=t[np.flatnonzero(abs(y-1)>0.01)[-1]+1]
        row.update({'raw_'+k:v for k,v in raw.items()})
        row.update({'est_'+k:v for k,v in corrected.items()})
        if nominal:
            folder=D/tag
            folder.mkdir(exist_ok=True)
            (folder/'Native.cir').write_text(wave+cmd(),encoding='ascii')
            (folder/'Thermal.cir').write_text(body+aux+cmd(True),encoding='ascii')
            for fname,data,h in [('AC',ac,'f_Hz,Zref_ohm,Zsense_ohm'),('Step',step,'time_s,ref_V,sense_V'),
                                 ('Noise',np.column_stack((nt,ntc[:,1:])),'f_Hz,raw_ref_pA_rtHz,raw_ref_nV_rtHz,raw_sense_pA_rtHz,raw_sense_nV_rtHz,est_ref_pA_rtHz,est_ref_nV_rtHz,est_sense_pA_rtHz,est_sense_nV_rtHz')]:
                np.savetxt(folder/(fname+'.csv'),data,header=h,comments='',fmt='%.12g',delimiter=',')
            for name,m in [('Native',msg),('Thermal',msg2)]:
                (folder/(name+'.log')).write_text(m,encoding='utf8')
        return row

if __name__=='__main__':
    jobs=[(v,c,t) for c in ('tt','ss','ff','fs','sf') for t in (27,-20,70) for v in variants]
    with ThreadPoolExecutor(4) as pool:
        rows=[]
        for i,x in enumerate(pool.map(sim,jobs)):
            rows.append(x)
            if i==3: write('Nominal.csv',rows)
            if (i+1)%4==0: print(i+1,'cases checked',flush=True)
    nom=[x for x in rows if x['corner']=='tt' and x['temp_C']==27]
    write('All.csv',rows)
    write('Nominal.csv',nom)
    for r in nom:
        print(r['version'],[round(r[k],5) for k in ('Power_uW','error_mV','ref_Z_kohm','sense_Z_kohm','ref_bw_MHz','sense_bw_MHz','raw_ref_in_pA','raw_sense_in_pA','est_ref_in_pA','est_sense_in_pA','ref_settle_1pct_ns','sense_settle_1pct_ns')])
