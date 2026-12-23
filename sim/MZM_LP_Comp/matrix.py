"""Complete ABC loop with the new feedback network. One TT calibration per ratio."""
from bench import *
import time
SIDE=30
RZ=2.7
CASES=[(3,.5),(8,2),(8,5),(8,.1)]
def runblock(j):
    if j[4:7]==(.5,'tt',27):
        return full(j,dump='Test_'+str(j[2])+'p_'+('%g'%j[3]).replace('.','p')+'ms')
    return full(j)
def stats(block):
    print('pass',sum(r['criteria_met'] for r in block),'/',len(block),flush=True)
    for key,op in [('PM_deg',min),('max_tail_deg',max),('start_ms',max),('restart_ms',max),('peak_heater_mW',max),('flux_transient_abs_deg',max),('dark_to_0p1mW_ms',max),('peak_ctrl_V',max)]:
        good=[a for a in block if a[key] is not None]
        if good:
            r=op(good,key=lambda r:r[key])
            print(key,round(r[key],6),r['corner'],r['temp_C'],r['ratio'],flush=True)
def main():
    allrows=[]
    start=time.time()
    for cp,tau in CASES:
        jobs=[(SIDE,RZ,cp,tau,ratio,co,t,1,1,0) for ratio in TRIMS for co,t in CORNERS]
        block=parallel(runblock,jobs)
        allrows.extend(block)
        write('ABC_grid.csv',allrows)
        print('cp, tau, elapsed',cp,tau,round(time.time()-start,1),flush=True)
        stats(block)
    assert len(allrows)==180
if __name__=='__main__':main()
