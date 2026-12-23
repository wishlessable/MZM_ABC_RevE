"""Option C: retain SB for the core and change three lengths in the heater rail.
Test against the pre-declared engineering targets: startup at VH=3.135 and at least
90 mV of VH hysteresis at the tested points, falling threshold between 2.8 and 3.05 V.
Only the isolated DC crossing calculation forces the *heater* feedback switch.
"""
from trim_rail import *
SC=replace(SB,th=2800,gh=2150,fh=310)
def at(d,co,temp,vr=1.80,seed=None,step=.0005):
    z=head(d,co,temp,seed)
    for a,b in [('vd vh bc bh ea tc th bias UvSense','vd vh bc forced ea tc th bias UvSense'),
                ('UvGuard vd vh oc oh pgd','UvGuard vd vh oc oh pgd forced'),
                ('XG vdd vh oc oh pgd UvGuard','XG vdd vh oc oh pgd forced UvGuard')]:
        assert z.count(a)==1
        z=z.replace(a,b)
    z+=f'Vdd vdd 0 {vr:g}\nVhh vh 0 3.3\nVsel sel 0 1\nEforce forced 0 value={{v(sel)*v(vdd)}}\n.control\nset wr_singlescale\nset numdgt=16\n'
    if seed:z+=f'setseed {seed}\nreset\n'
    for j,lo,hi in [(1,2.940,3.230),(0,2.850,3.100)]:
        z+=f'alter vsel={j}\ndc Vhh {lo:g} {hi:g} {step:g}\nwrdata out{j}.dat v(oc) v(oh) v(pgd)\n'
    z+='quit\n.endc\n.end\n'
    file=D/'records'/('heater_'+digest(z)[:16]+'.json')
    if file.is_file():return json.loads(file.read_text('utf8'))
    r=dict(design='C' if d==SC else 'B' if d==SB else 'A',corner=co,temp_C=temp,seed=seed or 0,VDD=vr,step_mV=step*1000,Rth=d.th,Rgh=d.gh,Rfh=d.fh)
    stats={}
    parts=run(z,['out1.dat','out0.dat'],stats=stats,timeout=450)
    for i,(mode,arr)in enumerate(zip(('rise','fall'),parts)):
        vh,oc,oh,pg=arr.T
        assert len(vh)>=(.285 if not i else .245)/step
        pts=edge(vh,oh,vr*.5)
        assert len(pts)==1,(mode,r,oh[0],oh[-1])
        assert min(oc)>.85*vr,(mode,r,min(oc))
        r[mode]=float(pts[0])
    r.update(stats)
    r['hyst_mV']=1000*(r['rise']-r['fall'])
    r['margin_mV']=1000*(3.135-r['rise'])
    r['passed']=bool(r['margin_mV']>0 and r['hyst_mV']>=90 and 2.8<r['fall']<3.05)
    file.write_text(json.dumps(r),'utf-8')
    return r
def check_simple(x):
    co,t,v,s=x
    return at(SC,co,t,v,s,.001 if s else .0005)
def jobs_c(key):
    if key=='trial':return [('tt',27,1.8,None),('ff',-20,1.89,41813),('ff',-20,1.89,41798),('fs',70,1.782,41799),('ff',-20,1.89,None),('fs',70,1.782,None)]
    if key=='corners':return [(co,t,v,None)for co,t,v in itertools.product(CO,(-20,0,27,50,70),(1.782,1.80,1.89))]
    if key=='local':return [('tt',27,1.80,m)for m in range(41500,41756)]
    if key=='tails':return [(c,t,v,m)for c,t,v in [('ff',-20,1.89),('fs',70,1.782),('ss',-20,1.89),('ss',70,1.782)]for m in range(41756,41820)]
    if key=='fine':
        rows=sum((read('heatC_'+k+'.csv')for k in ('corners','local','tails')),[])
        points=[]
        for k,z in [('rise',max),('fall',min),('hyst_mV',min)]:
            q=z(rows,key=lambda y:float(y[k]))
            points.append((q['corner'],int(q['temp_C']),float(q['VDD']),int(q['seed'])or None))
        return points
    raise KeyError(key)
def drill(x):return at(SC,*x,step=.0001)
if __name__=='__main__':
    for key in sys.argv[1:]:
        a=execute(drill if key=='fine'else check_simple,jobs_c(key),'heatC_'+key,1,1 if key in ('trial','fine')else 10)
        print(key,'max VH rise',max(x['rise']for x in a),'min VH fall',min(x['fall']for x in a),'min hyst',min(x['hyst_mV']for x in a),flush=True)
