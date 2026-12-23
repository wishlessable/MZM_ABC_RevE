"""Transistor and passive elements of the dual supply supervisor. Geometry in um."""
from envu import *
import mim_u
@dataclass(frozen=True)
class Dim:
    ra:float=400
    n:int=16
    rs:float=100
    tc:float=810.3
    gc:float=2375.5
    fc:float=285
    th:float=1368
    gh:float=950.8
    fh:float=170.2
    sw:float=8
    rb:float=1600
    iref:float=12
    lt:float=4
    tail:float=18
    iw:float=48
    il:float=6
    nw:float=32
    nl:float=6
    factor:float=.25
    fl:float=1
    pref:float=1
    frac:float=0
    ql:float=0
    qs:float=38
A0=Dim()
A=A0
class Sheet:
    def __init__(self,name,inp,out):
        self.name=name;self.ins=inp.split();self.outs=out.split()
        self.ports=['vd']+self.ins+self.outs
        self.parts=[]
    def add(self,k,n,p,w=0,l=0):
        assert n.lower() not in [y[1].lower() for y in self.parts]
        self.parts.append((k,n,tuple(p.split() if isinstance(p,str) else p),w,l))
    def r(self,n,a,b,l,w=2.5):self.add('R',n,(a,b),l,w)
    def q(self,n,e,m):self.add('Q',n,('0','0',e),m)
    def p(self,n,d,g,s,w,l=.36):self.add('P',n,(d,g,s,'vd'),w,l)
    def n(self,n,d,g,s,w,l=.36):self.add('N',n,(d,g,s,'0'),w,l)
    def inv(self,n,i,o,w=1,wp=None,l=.36):
        self.p(n+'P',o,i,'vd',wp if wp else w*2,l);self.n(n+'N',o,i,'0',w,l)
    def spice(self,mc=False):
        s='.subckt '+self.name+' '+' '.join(self.ports)+'\n'
        for p in self.parts:
            k,name,pins,w,l=p
            if k in ['P','N','Q','R']:s+=render([p],mc)
            elif k=='CM':s+=f'X{name} {" ".join(pins)} '+mim_u.component(name,w,l)+'\n'
            elif k in ['N3','P3']:s+=f'M{name} {" ".join(pins)} {k[0].lower()}ch3 W={w:g}u L={l:g}u\n'
            else:s+=f'X{name} {" ".join(pins)} {k}\n'
        return s+f'.ends {self.name}\n'
def build(d=A):
    a=Sheet('UvSense','vh bc bh','ea tc th bias')
    a.r('RA','vd','ea',d.ra);a.q('QA','ea',1)
    for end,p,top,g,h in [('c','vd',d.tc,d.gc,d.fc),('h','vh',d.th,d.gh,d.fh)]:
        t='t'+end;e='e'+end;x='x'+end
        a.r('Rt'+end,p,t,top)
        a.r('Rs'+end,t,e,d.rs);a.q('Q'+end,e,d.n)
        a.r('Rg'+end,t,x,g);a.r('Rf'+end,x,'0',h)
        a.n('Sw'+end,x,'b'+end,'0',d.sw)
    a.p('Bias','bias','bias','vd',d.iref,d.lt);a.r('Rb','bias','0',d.rb)
    b=Sheet('UvCmp','bias ea t','ok bad')
    b.p('Tail','src','bias','vd',d.tail,d.lt)
    b.p('Sns','left','t','src',d.iw,d.il);b.p('Ref','z','ea','src',d.iw,d.il)
    b.n('Dio','left','left','0',d.nw,d.nl);b.n('Mir','z','left','0',d.nw*(1-d.frac),d.nl)
    if d.frac:b.n('Loc','z','z','0',d.nw*d.frac,d.nl)
    b.p('Up','raw','bias','vd',d.tail*d.factor*.5*d.pref,d.lt)
    b.n('Down','raw','z','0',d.nw*d.factor*d.fl,d.nl*d.fl)
    b.inv('B1','raw','buf');b.inv('B2','buf','bad');b.inv('B3','bad','ok')
    c=Sheet('UvBoth','oc oh','pgd')
    c.p('C','x','oc','vd',2);c.p('H','x','oh','vd',2)
    c.n('K','x','oc','y',2);c.n('L','y','oh','0',2);c.inv('Buf','x','rawok' if d.ql else 'pgd',1 if d.ql else 4)
    if d.ql:
        c.r('Rd','rawok','slow',d.ql)
        c.add('CM','Cd','slow 0',d.qs,d.qs)
        c.n('Zap','slow','x','0',4)
        c.inv('Pre','slow','bar',.8,1.6,1.2);c.inv('Out','bar','pgd',4)
    g=Sheet('UvGuard','vh','oc oh pgd')
    g.add('UvSense','Sense','vd vh bc bh ea tc th bias')
    g.add('UvCmp','Core','vd bias ea tc oc bc')
    g.add('UvCmp','Heat','vd bias ea th oh bh')
    g.add('UvBoth','Both','vd oc oh pgd')
    return [a,b,c,g]
def circuit(d=A,mc=False):
    return ''.join(o.spice(mc) for o in build(d))
def head(d=A,co='tt',temp=27,seed=None):
    return "Dual supply supervisor\n"+PDK.format(co=co,temp=temp)+circuit(d,mc=bool(seed))+'''XG vdd vh oc oh pgd UvGuard
Cl pgd 0 170f
'''
VN='vdd vh oc oh pgd xg.ea xg.tc xg.th xg.xcore.left xg.xcore.z xg.xcore.raw xg.xheat.raw'.split()
VEC=' '.join('v('+v+')' for v in VN)+' i(vdd) i(vhh)'
def ramps(v=1.8,h=3.3,r=100,delay=0):
    return f'Vdd vdd 0 {pw([(0,0),(r,v)])}\nVhh vh 0 {pw([(0,0)]+([(delay,0)] if delay else [])+[(r+delay,h)])}\n'
def runtr(s,stop,step='.25u',vec=VEC,vn=VN,seed=None,**kw):
    return dict(zip(['t']+vn+['id','ih'],run(head(seed=seed,**kw)+s+ctrl(stop,step,vec,seed),stats={}).T))
def trsw(d,tag='pgd',vl=.85):
    cuts=[(v*1e6,np.interp(v,d['t'],d['vdd']),np.interp(v,d['t'],d['vh']),sign) for sign in (0,1) for v in edge(d['t'],d[tag],vl,sign)]
    return sorted(cuts)
def dcscan(d=A,co='tt',temp=27,seed=None,H=False,step=.001,bidi=True,stats=None):
    s=head(d,co,temp,seed)+'Vdd vdd 0 1.80\nVhh vh 0 3.3\n'
    k,a,b=('Vhh',2.68,3.30) if H else ('Vdd',1.59,1.88)
    f=f'dc {k} {a:g} {b:g} {step:g}';r=f'dc {k} {b:g} {a:g} -{step:g}'
    y=dc(f,VEC,seed).replace('quit\n',f'{r}\nwrdata fall.dat {VEC}\nquit\n')
    return [dict(zip(['v']+VN+['id','ih'],m.T)) for m in run(s+y,outputs=('wave.dat','fall.dat'),stats={} if stats is None else stats)]
def limits(*args,**kw):
    aa=dcscan(*args,**kw)
    return [float(edge(a['v'],a['pgd'],.9,1-j)[0]) if len(edge(a['v'],a['pgd'],.9,1-j))==1 else None for j,a in enumerate(aa)]
if __name__=='__main__':
    print(limits(),limits(H=True))
    y=runtr(ramps(),'160u')
    for n in ['oc','oh','pgd']:print(n,trsw(y,n))
    for t in (25,50,70,85,95,99,105,150):
        print(t,*[round(np.interp(t*1e-6,y['t'],y[k]),4) for k in VN])
    print('supply currents uA',-1e6*y['id'][-1],-1e6*y['ih'][-1])

