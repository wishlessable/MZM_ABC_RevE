"""Physical validation of a divider revision. Keep the original separate and paired with the same seeds."""
from fitcore import *
from staticu import experiments
def candidate(up=1.758,dn=1.737):
    return solve(read('fitcore_bias.csv'),up,dn)
def probe(d,co,temp,seed=None,step=.0005,save=True):
    # Hold only core feedback for the two DC sweeps. VH=3.3 V and high-side comparator feedback untouched.
    src=head(d,co,temp,seed)
    src=src.replace('vd vh bc bh ea tc th bias UvSense','vd vh forc bh ea tc th bias UvSense')
    src=src.replace('UvGuard vd vh oc oh pgd','UvGuard vd vh oc oh pgd forc')
    src=src.replace('XG vdd vh oc oh pgd UvGuard','XG vdd vh oc oh pgd forc UvGuard')
    assert 'XG vdd vh oc oh pgd forc UvGuard' in src
    src+='Vdd vdd 0 1.80\nVhh vh 0 3.3\nVsel sel 0 1\nEforce forc 0 value={v(sel)*v(vdd)}\n.control\nset wr_singlescale\nset numdgt=16\n'
    if seed:src+=f'setseed {seed}\nreset\n'
    for e,lo,hi in [(1,1.720,1.809),(0,1.697,1.772)]:
        src+=f'alter vsel={e}\ndc Vdd {lo:.4f} {hi:.4f} {step:g}\nwrdata out{e}.dat v(oc) v(oh) v(pgd)\n'
    src+='quit\n.endc\n.end\n'
    file=D/'records'/('divider_'+digest(src)[:16]+'.json')
    if save and file.is_file():return json.loads(file.read_text('utf8'))
    res=dict(co=co,temp_C=temp,seed=seed or 0,tc=d.tc,gc=d.gc,fc=d.fc,step_mV=step*1000)
    stat={}
    mats=run(src,['out1.dat','out0.dat'],stats=stat,timeout=450)
    for name,m in zip(('rise','fall'),mats):
        x,ok,vh,pg=m.T
        cuts=edge(x,ok-.5*x,0)
        if len(cuts)!=1:raise ValueError((co,temp,seed,d,name,ok[0],ok[-1]))
        assert np.min(vh/x)>.85
        res[name]=float(cuts[0])
    res.update(stat);res['hyst_mV']=1e3*(res['rise']-res['fall'])
    res['rise_margin_mV']=1e3*(1.80-res['rise'])
    res['fall_margin_mV']=1e3*(res['fall']-1.70)
    res['passed']=bool(res['hyst_mV']>15 and res['rise']<1.8 and res['fall']>1.70)
    if save:file.write_text(json.dumps(res),encoding='utf8')
    return res
def first(d):
    pts=[('tt',t,None)for t in TC]+[('ff',-20,41802),('ff',-20,None),('fs',70,None),('ss',-20,None),('ss',70,None)]
    y=[]
    for co,t,se in pts:
        r=probe(d,co,t,se,step=.00025)
        print(co,t,se,'up',round(r['rise'],6),'down',round(r['fall'],6),'hyst',round(r['hyst_mV'],3),flush=True)
        y.append(r)
    write('divider_trial.csv',y)
if __name__=='__main__':first(candidate(*map(float,sys.argv[1:])))

