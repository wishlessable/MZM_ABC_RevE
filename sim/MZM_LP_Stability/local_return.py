"""Local TIA loop check by two independent injections at the joined MOS gates.

T = (Y12 + Y21) / (Y11 + Y22), negative-feedback convention, Tian et al.,
Striving for Small-Signal Stability, eq. 20. No control-loop, package or PCB.
Both channels are probed simultaneously as they share only an ideal supply.
"""
import csv
from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import re
import subprocess as sp
import tempfile

import numpy as np

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parent / "MZM_DualTIA" / "Nominal.cir"
NG = Path(r"C:\Users\__WINUSER__\Desktop\design\tools\Qucs-S-26.2.0\bin\ngspice_con.exe")
PDK = Path.home() / "QucsWorkspace/models/TSMC18"
OPTIONS = [(4,10,8), (2,5,8), (2,5,10)]

def circuit(n,p,k,corner,temp,ratio=0.500,Lr=46.87,cpd=3.0):
    body = SOURCE.read_text(encoding="ascii").split(".control")[0]
    body = body.replace(".temp 27", f".temp {temp}").replace("tt_lib", corner+"_lib")
    body = body.replace("ktrim=8", f"ktrim={k}").replace(" AC 1", " AC 0")
    assert body.count("L=46.87U")==1 and body.count(" 3P ")==2 and body.count("I1 pd1 0 DC 2u")==1
    body = body.replace("L=46.87U",f"L={Lr:.2f}U").replace(" 3P ",f" {cpd:g}P ")
    body = body.replace("I1 pd1 0 DC 2u",f"I1 pd1 0 DC {4*ratio:g}u")
    for ch in (0,1):
        for typ,w in (("n",n),("p",p)):
            line = next(l for l in body.splitlines() if l.startswith(f"XM{ch}{typ} "))
            new = re.sub(r"W=\d+u", f"W={w}u", line.replace(f" pd{ch} ", f" gate{ch} "))
            assert new != line
            body = body.replace(line,new)
        body += f"Va{ch} gate{ch} j{ch} DC 0 AC 1\nVb{ch} pd{ch} j{ch} DC 0 AC 0\nIt{ch} 0 j{ch} DC 0 AC 0\n"
    vecs = " ".join(f"v(gate{i}) v(pd{i}) i(va{i}) i(vb{i}) v({o})" for i,o in enumerate(("ref","sense")))
    return body + f""".control
set wr_singlescale
set wr_vecnames
set numdgt=14
op
print v(pd0) v(pd1) v(ref) v(sense) i(vdd)
ac dec 160 10 10g
wrdata series.dat {vecs}
alter @va0[acmag]=0
alter @va1[acmag]=0
alter @it0[acmag]=1e-6
alter @it1[acmag]=1e-6
ac dec 160 10 10g
wrdata shunt.dat {vecs}
quit
.endc
.end
"""

def metrics(freq,L):
    db = 20*np.log10(np.abs(L))
    phase = np.rad2deg(np.unwrap(np.angle(L)))
    crosses = np.flatnonzero((db[1:]>=0) != (db[:-1]>=0))
    assert len(crosses)==1 and db[0] > 0 and db[-1] < 0
    a = crosses[0]
    w = db[a] / (db[a]-db[a+1])
    fc = freq[a] * (freq[a+1]/freq[a])**w
    pm = 180 + phase[a] + w*(phase[a+1]-phase[a])
    return fc/1e6,pm

def measure(args):
    n,p,k,corner,temp=args[:5]
    ckt=circuit(*args)
    centered = args[5:]==(.5,47.70,3.0)
    nominal = (len(args)==5 or centered) and (corner,temp)==("tt",27)
    with tempfile.TemporaryDirectory(dir=HERE) as tmp:
        wd = Path(tmp)
        src = os.path.relpath(PDK,wd).replace("\\","/")
        (wd/".spiceinit").write_text(f"set ngbehavior=hs\nset num_threads=1\nset sourcepath = ( . {src} )\n",encoding="ascii")
        (wd/"probe.cir").write_text(ckt,encoding="ascii")
        pr=sp.run([str(NG),"-b","probe.cir"],cwd=wd,creationflags=sp.CREATE_NO_WINDOW,capture_output=True,timeout=30)
        msg=(pr.stdout+pr.stderr).decode("utf8","replace")
        if pr.returncode or re.search(r"warning|error|invalid|unknown|aborted|failed|fatal",msg,re.I):
            raise RuntimeError(msg[-1600:])
        d1,d2=(np.loadtxt(wd/name,skiprows=1) for name in ("series.dat","shunt.dat"))
        assert d1.shape==d2.shape==(1441,21) and np.array_equal(d1[:,0],d2[:,0])
    tag=f"W{n}_{p}_K{k}"+("_Center" if centered else "")
    if nominal:
        (HERE/(tag+".cir")).write_text(ckt,encoding="ascii")
        (HERE/(tag+".log")).write_text(msg,encoding="utf8")
    f=d1[:,0]
    s,h=[d[:,1::2]+1j*d[:,2::2] for d in (d1,d2)]
    rows=[]
    curves=[f]
    labels=["Frequency_Hz"]
    for i,ch in enumerate(("ref","sense")):
        a,b,ma,mb,_=s[:,i*5:i*5+5].T
        c,d,mc,md,z=h[:,i*5:i*5+5].T
        # Series injection: Va-Vb=1 V, ia+ib=0. Shunt: Va=Vb, ia+ib=1 uA.
        assert np.max(np.abs(a-b-1))<1e-9 and np.max(np.abs(ma+mb))<1e-12
        assert np.max(np.abs(c-d))<1e-12 and np.max(np.abs(mc+md+1e-6))<1e-14
        # Source currents have opposite orientation to currents entering the two-port.
        det=a*d-b*c
        y11=(-ma*d+mc*b)/det
        y12=(ma*c-mc*a)/det
        y21=(-mb*d+md*b)/det
        y22=(mb*c-md*a)/det
        L=(y12+y21)/(y11+y22)
        series=-b/a
        assert np.max(np.abs(1/(y11+y12+y21+y22)-c/1e-6)/np.abs(c/1e-6))<1e-8
        fc,pm=metrics(f,L)
        fs,ps=metrics(f,series)
        rows.append(dict(Wn_um=n,Wp_um=p,K=k,corner=corner,temp_C=temp,channel=ch,
                         Z10Hz_kohm=abs(z[0])*1e3,T10Hz_dB=20*np.log10(abs(L[0])),
                         fc_MHz=fc,PM_deg=pm,series_fc_MHz=fs,series_PM_deg=ps,
                         min_distance_to_minus1=min(abs(1+L)),crossings=1))
        curves.extend((20*np.log10(abs(L)),np.rad2deg(np.unwrap(np.angle(L))),
                       20*np.log10(abs(series)),np.rad2deg(np.unwrap(np.angle(series))),abs(z)*1e3))
        labels.extend(ch+"_"+x for x in ("T_dB","T_deg","series_dB","series_deg","Z_kohm"))
    if nominal:
        np.savetxt(HERE/(tag+"_AC.csv"),np.column_stack(curves),delimiter=",",fmt="%.10g",
                   header=",".join(labels),comments="")
    return rows

def run():
    jobs=[(*s,c,t) for s in OPTIONS for c in ("tt","ss","ff","fs","sf") for t in (27,-20,70)]
    with ThreadPoolExecutor(3) as pool:
        rows=[r for pair in pool.map(measure,jobs) for r in pair]
    with (HERE/"LocalPM.csv").open("w",encoding="utf-8-sig",newline="") as f:
        out=csv.DictWriter(f,fieldnames=list(rows[0]))
        out.writeheader()
        out.writerows(rows)
    for n,p,k in OPTIONS:
        for path in ("ref","sense"):
            rs=[r for r in rows if (r["Wn_um"],r["Wp_um"],r["K"],r["channel"])==(n,p,k,path)]
            print(rs[0])
            print("PM range", min(r["PM_deg"] for r in rs),max(r["PM_deg"] for r in rs))
    print("Max PM diff, series method",max(abs(r["PM_deg"]-r["series_PM_deg"]) for r in rows))

if __name__=="__main__":
    run()
