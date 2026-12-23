"""Unloaded equilibrium thresholds at both feedback states. No ideal voltage reference in the DUT."""
from specu import *
from surface import sweep
from gridu import execute
def single(x):
    co,temp,vr,seed,step=x
    sig=digest(head(S,co,temp,seed)+str(x)+Path(__file__).with_name('surface.py').read_text('utf8'))[:15]
    p=D/'records'/('dc_'+sig+'.json')
    if p.exists():return json.loads(p.read_text('utf8'))
    a=sweep(S,co,temp,seed,step=step,vr=vr,focused=True)
    a.update(VDD_held=vr,core_step_mV=step*1000)
    a['passed']=bool(1.7<a['fall']<a['rise']<1.8 and a['hyst']>.015 and 2.8<a['hfall']<a['hrise']<3.2 and a['hhyst']>.075 and all(a[n+'_crosses']==1 for n in ['rise','fall','hrise','hfall']))
    p.write_text(json.dumps(a),'utf8')
    return a
def experiments(kind):
    if kind=='corners':return [(co,t,v,None,.00025) for v in (1.8,1.89) for co in CO for t in (-20,0,27,50,70)]
    if kind=='local':return [('tt',27,1.8,seed,.0005) for seed in range(41500,41756)]
    if kind=='tails':return [(co,t,1.8,seed,.0005) for co,t in (('ff',-20),('fs',70),('ss',-20),('ss',70)) for seed in range(41756,41820)]
    if kind=='fine':return [('tt',27,1.8,None,.00005),('ff',-20,1.8,None,.00005),('fs',70,1.8,None,.00005)]
    raise KeyError(kind)
if __name__=='__main__':
    for kind in sys.argv[1:]:
        rows=execute(single,experiments(kind),'dc_'+kind,1,10)
        for a in ('rise','fall','hrise','hfall','hyst','hhyst','p_uW'):
            v=np.array([x[a] for x in rows])
            print(kind,a,*(round(y,7) for y in (v.min(),v.mean(),v.max(),v.std())),flush=True)

