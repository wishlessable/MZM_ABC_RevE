"""Sign-off comparisons for the resized driver and three-flux external trim. Pre-layout simulation only."""
from dynamics import *
import dynamics as dy
import slew
STYLE='Y3_5_0.5_0.7_0.5_0.8'
def wordtable(group='wide'):
    src=read('independent_words.csv' if group=='independent' else group+'_multilight.csv')
    return {(int(z['seed']),float(z['ratio'])):tuple(int(z[k]) for k in ['Kc','Km','Kh']) for z in src}
def validate():
    a0=assembled('wide',mc=True)+CTRL
    q=assembled('wide',mc=True,tuned=True)+CTRL
    assert q==slew.change(a0,STYLE)
    assert {r:ks for (se,r),ks in wordtable('primitive').items()}==NORMS
def tuned_cases():
    cases=[]
    for item in nominal_cases():
        tag=item[-1]
        cases.append((*item[:-1],('Final_'+tag if tag else '')))
    return cases
def mc_cases():
    words=wordtable()
    preds=[(z[1],z[2]) for z in tasks]+[(41123,.475),(41227,.475)]
    cases=[]
    for seed,r in preds:
        ks=words[seed,r]
        for t in ANCHORS:
            for cp,tau in PAIRS[:2]:
                tag=f'Final_{seed}_{cp}p' if seed in [41143,41123] and t==70 else ''
                cases.append(('wide',seed,'tt',t,r,ks,cp,tau,1.8,tag))
    return cases
def ramp(job):
    label,seed,r,t,program,cp,tau=job
    return switchcase(label,seed,r,t,cp,tau,tuned=True,program=program)
def transitions():
    visits=[('Final_'+lb,se,r,t,None,3,.5) for lb,se,r,t in tasks]
    v=wordtable()
    for se,t,tag in [(41123,70,'ML_hot'),(41143,-20,'ML_cold')]:
        for cp,tau in PAIRS[:2]:
            visits.append((f'{tag}_{cp}p',se,.475,t,v[se,.475],cp,tau))
    res=jobs(ramp,visits,3)
    write('final_switch.csv',res)
def edges_fast():
    samples=[(name,STYLE,dt) for dt in [.25] for name,*rest in tasks]
    out=slew.panel(samples,'final_edges.csv',3)
    print(max(q['extra_mV'] for q in out),max(q['peak_LOS_mV'] for q in out),flush=True)
def dynamics_all():
    validate()
    dy.TUNED=True
    dy.series('final_dynamic_grid.csv',tuned_cases(),4)
    dy.series('final_dynamic_mc.csv',mc_cases(),4)
if __name__=='__main__':
    dynamics_all()
