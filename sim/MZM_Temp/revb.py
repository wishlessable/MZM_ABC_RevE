"""Final revision. Same detector area; only ladder segmentation and drive sizes are changed."""
from release import *
from grid import fetch
def setv2():
    dy.TUNED=True
    dy.SENSOR_CONFIG=FINAL
def program(g):
    return {(int(z['seed']),float(z['ratio'])):tuple(int(z[k]) for k in ['Kc','Km','Kh']) for z in read('wide_multilight.csv' if g=='training' else g+'_words.csv')}
def cycle(job):
    tag,seed,r,t,ks,cp,tt=job
    vin=.020 if t>40 else -.014
    return switchcase(tag,seed,r,t,cp,tt,at=vin,tuned=True,program=ks,cfg=FINAL)
def movements():
    trials=[('RevB_'+name,se,r,t,None,3,.5) for name,se,r,t in tasks]
    for cp,tau in PAIRS[:2]:
        for se,t,n,g in [(41123,70,'ML_hot','training'),(41143,-20,'ML_cold','training'),(51818,70,'Verify','independent')]:
            trials.append((f'RevB_{n}_{cp}p',se,.475,t,program(g)[se,.475],cp,tau))
    results=[]
    for chunk in ranges(trials,3):
        results+=jobs(cycle,chunk,3);write('v2_switch.csv',results)
def nominal():
    setv2()
    visit=[(*item[:-1],item[-1].replace('Final_','RevB_')) for item in tuned_cases()]
    return dy.series('v2_dynamic_grid.csv',visit,4)
def mctests():
    setv2()
    visit=[(*item[:-1],item[-1].replace('Final_','RevB_')) for item in mc_cases()]
    ext=[(51818,.475),(51818,.525),(51777,.5)]
    for se,r in ext:
        for t in ANCHORS:
            for cp,tau in PAIRS[:2]:
                name=f'RevB_{se}_{cp}p' if t==70 and se==51818 and r==.475 else ''
                visit.append(('wide',se,'tt',t,r,program('independent')[se,r],cp,tau,1.8,name))
    return dy.series('v2_dynamic_mc.csv',visit,4)
if __name__=='__main__':nominal();mctests()
