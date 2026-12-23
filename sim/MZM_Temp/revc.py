"""Supply-tracking variant. Only the high-R poly segmentation changes. Code and OTA unchanged.
Trip points no longer indicate temperature without knowledge of the supply."""
from revb import *
from history import main as history_run
from policy_v2 import GROUPS,VAL,source,HSEEDS
from window import area
# The total drawn lengths including the shunts are the same as Rev B.
C=replace(FINAL,top=190,fbw=9,mid=78.5,fbh=8,bot=5132,tap=30)
assert area(C)==area(FINAL)
# Cold ceiling, room floor, room ceiling, hot floor. All are inclusive.
BND={1.71:(-4,-19,38,25),1.8:(6,-9,47,34),1.89:(16,2,57,43)}
def windows(v):
    L,R= (1.71,1.8) if v<=1.8 else (1.8,1.89)
    inter=[a+(v-L)/(R-L)*(b-a) for a,b in zip(BND[L],BND[R])]
    return tuple(round(k,4) for k in inter)
def bands(v):
    l,h,m,d=windows(v)
    return [(-20,l),(h,m),(d,70)]
def begin():
    dy.TUNED=True
    dy.SENSOR_CONFIG=C
def qualify():
    p='v3_'
    if not (D/'v3_sensor_nominal.csv').exists():screen('nominal',[('nominal',[10],'tt',1.8,C)],prefix=p)
    if not (D/'v3_sensor_pvt.csv').exists():screen('pvt',[('pvt',[10],c,v,C) for c in CORNERS for v in BND],4,prefix=p)
    if not (D/'v3_sensor_mc.csv').exists():screen('mc',[('mc',ss,'tt',1.8,C) for ss in ranges(list(range(62100,62228)),4)],4,prefix=p)
    if not (D/'v3_history_limits.csv').exists():history_run(C,p,sorted(set(range(-20,71,5))|set(range(-7,5))|set(range(36,48))|{27}))
def nomtests():
    begin()
    return dy.series('v3_dynamic_grid.csv',[(*j[:-1],j[-1].replace('Final_','RevC_')) for j in tuned_cases()],4)
def mctests():
    begin()
    checks=read('v2_dynamic_mc.csv')+read('v2_dynamic_holdout.csv')
    todo=[]
    for z in checks:
        se,r,t=int(z['seed']),float(z['ratio']),int(z['temp_C'])
        cp,tau=int(z['Cpd_pF']),float(z['tau_ms'])
        ks=tuple(int(z[k]) for k in ('Kcold','Kmid','Khot'))
        todo.append(('wide',se,'tt',t,r,ks,cp,tau,1.8,''))
    return dy.series('v3_dynamic_mc.csv',todo,4)
if __name__=='__main__':qualify()
