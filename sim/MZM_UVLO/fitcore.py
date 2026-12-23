"""Characterize the matching point of the physical comparator, then fit the three core poly lengths.
The open-loop test is used for sizing only. Every candidate must be reinserted without any test sources.
"""
from ic_edges import *
def match(co,t,vs):
    # Remove only the upper & lower core divider arms. Sweep the sense node with respect
    # to EA. Current through Rsc and the real 16-unit PNP remains in the measured port.
    z=head(S,co,t)
    z=re.sub('(?m)^(?:XRtc |XRgc |XRfc |MSwc ).*\n','',z)
    z=z.replace('XRsc tc ec','ESelect delta 0 ea 0 1\nVtest tc delta 0\nXRsc tc ec')
    z+=f'Vdd vdd 0 {vs:g}\nVhh vh 0 3.3\nVcal cal 0 1\nXCal cal 0 rppolyhri L=1000U W=2.5U mismatchflag=0\n'
    # One DC sweep on the independent series source in the sense subcircuit.
    v='v(oc) v(xg.ea) v(xg.tc) i(v.xg.xsense.vtest) i(vcal)'
    z+=dc('dc v.xg.xsense.vtest -0.010 0.024 0.000025',v)
    p=D/'records'/('port_'+digest(z)[:12]+'.npz')
    if not p.is_file():
        m=run(z,stats={});np.savez_compressed(p,a=m)
    else:
        with np.load(p)as q:m=q['a']
    eps,oc,ea,tap,ix,ir=m.T
    e=edge(eps,oc,vs/2);assert len(e)==1,(co,t,min(oc),max(oc))
    val=lambda x:float(np.interp(e[0],eps,x))
    va=val(tap);isense=-val(ix);ref=-val(ir)
    assert 0<isense<1e-4 and 0<ref<1e-4
    print(co,t,vs,'trip',round(va,7),'diff uV',round(e[0]*1e6,3),'Id uA',round(isense*1e6,4),flush=True)
    return dict(corner=co,T=t,v=vs,tap=va,ea=val(ea),offset=e[0],isense_A=isense,ref_A=ref,j=isense/ref)
def solve(a,up=1.758,dn=1.737):
    mat=[];yy=[]
    for t in TC:
        b=sorted([r for r in a if int(r['T'])==t and r['corner']=='tt'],key=lambda r:float(r['v']))
        for h,vs in enumerate((up,dn)):
            interp=lambda k:np.interp(vs,[float(r['v'])for r in b],[float(r[k])for r in b])
            x=interp('tap')
            mat.append([vs-x,-x if not h else 0,-x if h else 0]);yy.append(interp('j'))
    sol=np.linalg.lstsq(mat,yy,rcond=None)[0]
    lengths=1000/sol
    prop=replace(S,tc=round(lengths[0],1),gc=round(lengths[1],1),fc=round(lengths[2]-lengths[1],1))
    assert min(prop.tc,prop.gc,prop.fc)>0
    print(up,dn,'Ltc Lgc Lfc',prop.tc,prop.gc,prop.fc,'resid mV',(np.round((np.dot(mat,sol)-yy)/sol[0]*1e3,2)).tolist(),flush=True)
    return prop
def tune():
    a=[match('tt',t,v)for t,v in itertools.product(TC,(1.735,1.762))]
    write('fitcore_bias.csv',a)
    for target in [1.755,1.758,1.760,1.762]:solve(a,target)
if __name__=='__main__':tune()

