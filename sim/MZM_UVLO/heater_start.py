"""Startup sequence at the heater-rail low end. Supervisor only; no forced feedback.
Ramp to each level from below, hold between steps. Read the decision before each next step.
"""
from gridu import *
from trim_rail import SB
def eval_order(job,step='1.25u',options=''):
    tag,dco,t,v,seed,ordr=job
    assert tag in ['A','B','C']
    if tag=='C':
        from heater_trim import SC
        cfg=SC
    else:cfg=S if tag=='A' else SB
    td=180 if ordr=='heater_first'else 0
    th=180 if ordr=='core_first'else 0
    dd=pw([(0,0)]+([(td,0)]if td else [])+[(td+100,v)])
    heat=pw([(0,0)]+([(th,0)]if th else [])+[(th+100,3.135),(525,3.135),(590,3.20),(835,3.20),(935,3.30),(1180,3.30)])
    s=head(cfg,dco,t,seed)
    if options:s+='.options '+options+'\n'
    s+=f'Vdd vdd 0 {dd}\nVhh vh 0 {heat}\n'
    s+=ctrl('1180u',step,VEC,seed)
    q=simulate(s,'heater_start',['t']+VN+['id','ih'])
    tm=q['t']*1e6
    assert abs(tm[-1]-1180)<1e-6
    rise=edge(tm,q['pgd'],v*.5)
    fall=edge(tm,q['pgd'],v*.5,False)
    r=dict(circuit=tag,co=dco,temp_C=t,VDD=v,maxstep=step,options=options,seed=seed or 0,order=ordr,VDD_start_us=td,VH_start_us=th,pg_rises=len(rise),pg_falls=len(fall),
        first_enable_us=rise[0]if len(rise)else None,enable_VH=np.interp(rise[0],tm,q['vh'])if len(rise)else None,
        enable_VDD=np.interp(rise[0],tm,q['vdd'])if len(rise)else None)
    for h,lo,hi in [('3135',420,525),('3200',730,835),('3300',1075,1180)]:
        m=(tm>=lo)&(tm<=hi)
        assert m.any() and min(q['oc'][m])>.95*v
        assert np.max(np.abs(q['vh'][m]-float(h)/1000))<1e-6
        r['pg_'+h]=bool(min(q['pgd'][m])>=.95*v)
        r['oh_'+h]=bool(min(q['oh'][m])>=.95*v)
        assert r['pg_'+h]==r['oh_'+h]
    r['passed']=r['pg_3300'] and len(rise)==1 and not len(fall)
    return r
def jobs():
    # High VDD, fast cold corner. All local samples observed at three heater voltages.
    for s in range(41756,41820):yield ('A','ff',-20,1.89,s,'core_first')
    for tag,co,t,v,order in itertools.product(('A','B'),CO,TC,(1.8,1.89),('core_first','both','heater_first')):
        yield (tag,co,t,v,None,order)
def robust(job):
    import gridu
    solver=gridu.run
    def limited(*args,**kwargs):
        kwargs['timeout']=110
        return solver(*args,**kwargs)
    # The caller uses one worker. Restore the original solver after every deck.
    gridu.run=limited
    try:
        for step,opt in [('1.25u','itl4=150 reltol=3e-5 abstol=2e-11 chgtol=2e-14'),('0.5u','itl4=150 abstol=1e-10 chgtol=2e-14'),('0.25u','itl4=150 reltol=1e-4 abstol=1e-10 trtol=1')]:
            try:return eval_order(job,step,opt)
            except sp.TimeoutExpired as ex:
                print('Will independently retry',job,step,(ex.stdout or b'')[-75:],flush=True)
        raise RuntimeError(('All three time limits exceeded',job))
    finally:gridu.run=solver
def main():
    rid=list(jobs())
    rows=execute(robust,rid,'heater_order',1,8)
    assert len(rows)==244
    worst=max(rows[:64],key=lambda x:x['first_enable_us'])
    print('Worst after first reaching VDD',worst,flush=True)
    # A second ramp order and B are also simulated for the worst observed A sample.
    w=worst['seed']
    extra=[(q,'ff',-20,v,w,o)for q,v,o in itertools.product(('A','B'),(1.8,1.89),('core_first','both','heater_first'))]
    execute(robust,extra,'heater_order_tail',1,4)
if __name__=='__main__':main()

