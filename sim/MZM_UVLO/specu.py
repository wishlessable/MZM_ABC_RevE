"""Selected transistor dimensions and interface values. Local unit is um."""
from topu import *
from guardkill import hot
S=Dim(ra=800,n=16,rs=200,tc=1630,gc=4780,fc=520,th=2760,gh=1910,fh=340,
      sw=8,rb=1920,iref=12,lt=4,tail=21,iw=48,il=6,nw=32,nl=6,
      factor=.25,fl=.5,pref=3.28/2.625,frac=.075,ql=2200,qs=26.81)
CAP=470
def bank(d=S):return build(d)+[hot()]
def pieces(d=S,mc=False):return ''.join(obj.spice(mc) for obj in bank(d))
def assembly(d=S,mc=False,lm=True,brake=True):
    a=pieces(d,mc)
    a+='''Vuvc vdd vmon 0
Vuvh vh hmon 0
XGuard vmon hmon oc oh pgd UvGuard
'''
    if lm and brake:a+='XBrake hmon valid ctrl capx brake UvBrake\n'
    return a
for p in ('records','traces','Qucs','preview','sims','results'): (D/p).mkdir(exist_ok=True)

