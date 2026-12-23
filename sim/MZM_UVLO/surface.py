"""Probe the trip points with feedback held in the state BEFORE a transition.
Closed-loop measurements are in ramps_u.py. Keep both tests, the DC transfer of
a bistable circuit is path dependent and a DC solver can jump between branches."""
from topu import *
def sweep(d=A,co='tt',temp=27,seed=None,step=.001,full=False,vr=1.8,focused=False):
    s=head(d,co,temp,seed).replace('vd vh bc bh ea tc th bias UvSense','vd vh forc forc ea tc th bias UvSense').replace('UvGuard vd vh oc oh pgd','UvGuard vd vh oc oh pgd forc').replace('XG vdd vh oc oh pgd UvGuard','XG vdd vh oc oh pgd forc UvGuard')
    s+='Vdd vdd 0 %g\nVhh vh 0 3.3\nVf f 0 1\nEforce forc 0 value={v(f)*v(vdd)}\n'%vr
    vec=VEC if full else 'v(oc) v(oh) v(pgd) i(vdd) i(vhh)'
    cmds=[]
    for j in range(2):
        for high in (False,True):
            if high:cmd=f'dc Vhh 2.68 3.38 {step*2:g}'
            else:cmd=f'dc Vdd 1.56 1.9 {step:g}'
            if focused:
                if high:
                    lo,hi=(2.82,3.10) if j else (2.98,3.28)
                    cmd=f'dc Vhh {lo:g} {hi:g} {step*2:g}'
                else:
                    lo,hi=(1.65,max(1.81,vr)) if j else (1.69,1.85)
                    cmd=f'dc Vdd {lo:g} {hi:g} {step:g}'
            cmds.append(f'alter vf={1-j}\n'+cmd+f'\nwrdata o{len(cmds)}.dat '+vec)
    s+='.control\nset wr_singlescale\nset numdgt=16\n'+(f'setseed {seed}\nreset\n' if seed else '')+'\n'.join(cmds)+'\nquit\n.endc\n.end\n'
    stats={}
    mats=run(s,tuple('o%d.dat'%i for i in range(4)),stats=stats)
    if full:return mats
    r={'corner':co,'temp_C':temp,'seed':seed or 0}
    for k,m in zip(('rise','hrise','fall','hfall'),mats):
        h=k.startswith('h')
        t=m[:,0];y=m[:,1+int(h)]
        if len(t)<((.27 if h else .15) if focused else (.65 if h else .32))/(step*(1+int(h))):raise ValueError('incomplete')
        v=edge(t,y-.5*(vr if h else t),0)
        r[k]=float(v[0]) if len(v)==1 else np.nan
        r[k+'_crosses']=len(v)
        if k=='fall':
            r['i18_uA']=np.interp(vr,t,-m[:,4])*1e6
            r['i33_uA']=np.interp(vr,t,-m[:,5])*1e6
            r['p_uW']=vr*r['i18_uA']+3.3*r['i33_uA']
    r['hyst']=r['rise']-r['fall'];r['hhyst']=r['hrise']-r['hfall'];r.update(stats)
    return r
def printrows(rows):
    for r in rows:
        print(r['corner'],r['temp_C'],r['seed'],*[round(r[k],5) for k in ('rise','fall','hrise','hfall','p_uW')],flush=True)
def gen(tag,d=A,n=16):
    rows=pool(lambda x:sweep(d,*x),list(itertools.product(CO,TC))+[('tt',27,i+12260) for i in range(n)],4)
    printrows(rows);write(tag+'.csv',rows)
if __name__=='__main__':gen('p0')

