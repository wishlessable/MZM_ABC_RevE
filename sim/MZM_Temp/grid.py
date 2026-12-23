"""Compute actual closed-loop DD current and phase using a separate SPICE operating point per temperature.
The electronics get fixed code inputs here. Temperature flags are independently measured and replayed
in evaluate.py, then cross-checked on the physically interconnected transistor netlist.
"""
from common import *
import hashlib
TEMPS=np.arange(-20,71,5)
def lut(group='wide',ts=ANCHORS):
    src=[[x for x in read(f'{group}_{t}_cal.csv')] for t in ts]
    rows=[]
    for j,triplet in enumerate(zip(*src)):
        assert len(set((q['seed'],q['ratio']) for q in triplet))==1
        seed,ratio=int(triplet[0]['seed']),float(triplet[0]['ratio'])
        assert all(q['in_span']=='True' for q in triplet)
        codes=tuple(int(q['code']) for q in triplet)
        rows.append((seed,ratio,codes))
    return rows
def point_file(seed,ratio,k,step=5,grp='wide'):
    tag=f'{grp}_{seed}_{int(ratio*1000)}_{k}_{step}'
    return D/'cache'/'phase'/(tag+'.npz')
def sim(task):
    entries,grp,step=task
    ss=entries[0][0]
    assert all(x[0]==ss for x in entries)
    paths=[point_file(seed,r,k,step,grp) for seed,r,k in entries]
    if all(p.exists() for p in paths):return
    cmds=[]
    for seed,r,k in entries:
        for light,phi in CONDITIONS:
            cmds.append((f'alter vcode = {k}\nalter vratio = {r}\nalter vfactor = {light}\nalter voff = {phi}\ndc temp -20 70 {step:g}','v(phi) v(sense) v(ref) v(ctrl) v(los) i(vdd)'))
    s=deckcal(grp)
    (cells,),m=batch(s,cmds,[ss],200)
    for j,(seed,r,k) in enumerate(entries):
        data=np.stack(cells[5*j:5*j+5])
        assert np.allclose(data[:,:,0],np.arange(-20,70.001,step)) and np.max(data[:,:,5])<.10
        assert np.max(abs(np.degrees(data[:,:,1])-90))<8
        assert np.min(data[:,:,4])>.9 and np.max(data[:,:,4])<1.45
        np.savez_compressed(paths[j],data=data,columns=['temp_C','phi_rad','sense_V','ref_V','ctrl_V','los_V','Idd_A'])
def fetch(seed,r,k,step=5,group='wide'):
    with np.load(point_file(seed,r,k,step,group),allow_pickle=False) as data:
        return data['data']
def grid(entries,group='wide',step=5,workers=4):
    (D/'cache'/'phase').mkdir(parents=True,exist_ok=True)
    need={}
    for seed,r,codes in entries:
        for k in dict.fromkeys(codes):
            if not point_file(seed,r,k,step,group).exists():
                need.setdefault(seed,[]).append((seed,r,k))
    parts=[(chunk,group,step) for ss in need.values() for chunk in ranges(ss,3)]
    print('jobs',group,len(parts),flush=True)
    start=time.time()
    for j in range(0,len(parts),20):
        jobs(sim,parts[j:j+20],workers)
        print(j+len(parts[j:j+20]),'of',len(parts),'in',round(time.time()-start,1),'s',flush=True)
def all_grid():
    grid(lut(ts=[27]),workers=4)
    grid(lut(),workers=4)
    grid(lut('primitive'),group='primitive')
if __name__=='__main__':all_grid()
