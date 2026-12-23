"""MOS level dual-threshold local temperature detector. Densely biased PNP leg
drives the ratio ladder. Comparator outputs directly bypass short feedback elements.
All drawn dimensions in um. Node temp never appears in the device equations here.
"""
from common import *
from dataclasses import dataclass,replace,asdict
@dataclass(frozen=True)
class Config:
    bias:float=500
    top:float=218
    fbw:float=9
    mid:float=67
    fbh:float=11
    bot:float=2400
    multi:int=16
    sw:float=10
    ip:float=48
    il:float=8
    in_:float=32
    nl:float=8
    tail:float=6
    rb:float=900
    preN:float=.8
    preP:float=.8
    preL:float=2
    swL:float=.36
    current:float=12
    scale_bias:float=1
    tap:float=0
CFG=Config()
def sensor(cfg=CFG,openfb=False,inject=False):
    parts=[]
    def r(name,x,y,l,w=2.5):parts.append(('R',name,(x,y),l,w))
    def q(name,e,n):parts.append(('Q',name,('0','0',e),n,0))
    def m(ch,name,d,g,s,w,l):parts.append((ch,name,(d,g,s,'vdd' if ch=='P' else '0'),w,l))
    r('TRa','vdd','ea',cfg.bias)
    r('TRb','vdd','et' if cfg.tap else 'eb',cfg.bias-cfg.tap)
    q('TQa','ea',1);q('TQb','eb',cfg.multi)
    r('TRtop','ea','ax',cfg.top)
    r('TRfw','ax','tw',cfg.fbw)
    r('TRmid','tw','bx',cfg.mid)
    r('TRfh','bx','th',cfg.fbh)
    r('TRbot','th','0',cfg.bot)
    m('N','TSw','ax','fw' if openfb else 'warm','tw',cfg.sw,cfg.swL)
    m('N','TSh','bx','fh' if openfb else 'hot','th',cfg.sw,cfg.swL)
    m('P','TBp','tpg','tpg','vdd',cfg.current,4)
    r('TRg','tpg','0',cfg.rb)
    for suff,flag,inp in [('w','warm','tw'),('h','hot','th')]:
        def pair(ch,key,d,g,s,w,l):m(ch,'T'+suff+key,d,g,s,w,l)
        ns='ts'+suff
        nr='tr'+suff
        amp='to'+suff
        bn='tb'+suff
        pair('P','t',ns,'tpg','vdd',cfg.tail,8)
        pair('P','a',nr,inp,ns,cfg.ip,cfg.il)
        pair('P','b',amp,'te' if inject else ('et' if cfg.tap else 'eb'),ns,cfg.ip,cfg.il)
        pair('N','d',nr,nr,'0',cfg.in_,cfg.nl)
        pair('N','m',amp,nr,'0',cfg.in_,cfg.nl)
        pair('P','u',bn,amp,'vdd',cfg.preP,cfg.preL)
        pair('N','l',bn,amp,'0',cfg.preN,cfg.preL)
        pair('P','p',flag,bn,'vdd',3,.6)
        pair('N','n',flag,bn,'0',1.5,.6)
    if cfg.tap:r('TRtap','et','eb',cfg.tap)
    return parts
def render(parts,mc=False):
    lines=[]
    for kind,name,pins,x,y in parts:
        pins=' '.join(pins)
        if kind in ('P','N'):
            text=f'X{name} {pins} {kind.lower()}ch_mac W={x:g}U L={y:g}U mismatchflag=1' if mc else f'M{name} {pins} {kind.lower()}ch W={x:g}U L={y:g}U'
        elif kind=='R':text=f'X{name} {pins} rppolyhri L={x:g}U W={y:g}U mismatchflag={int(mc)}'
        elif kind=='Q':text=f'X{name} {pins} pnp5_mis multi={int(x)} mismatchflag={int(mc)}'
        else:raise KeyError(kind)
        lines.append(text)
    return '\n'.join(lines)+'\n'
def bare(cfg=CFG,co='tt',temp=27,vdd=1.8,mc=False,openfb=False,inject=False,cap=0.5):
    s='Temperature flags / local PDK\n'+pdk(co,temp)+f'VDD vdd 0 {vdd}\n'
    s+=render(sensor(cfg,openfb,inject),mc)
    if openfb:s+='Vfw fw 0 0\nVfh fh 0 0\n'
    if inject:s+='Vtest te '+('et' if cfg.tap else 'eb')+' 0\n'
    if cap:s+=f'Clw warm 0 {cap:g}p\nClh hot 0 {cap:g}p\n'
    return s
CTRL='.control\nset wr_singlescale\nset numdgt=12\n'
VEC='v(ea) v(eb) v(tw) v(th) v(warm) v(hot) v(tow) v(toh) i(vdd)'
def twoway(cfg=CFG,vdd=1.8,co='tt',mc=False,seeds=(10100,),step=1,openfb=False,low=-30,high=85):
    s=bare(cfg,co,27,vdd,mc,openfb)+CTRL
    up=f'dc temp {low} {high} {step}'
    dn=f'dc temp {high} {low} -{step}'
    if openfb:
        cmds=[(f'alter vfw={w*vdd}\nalter vfh={h*vdd}\n'+up,VEC) for w,h in ((0,0),(1,0),(1,1))]
    else:cmds=[(up,VEC),(dn,VEC)]
    return batch(s,cmds,seeds)
def edges(x,y,threshold=.9):
    a=y-threshold
    ids=np.flatnonzero((a[:-1]<0)!=(a[1:]<0))
    return np.array([x[j]+(x[j+1]-x[j])*a[j]/(a[j]-a[j+1]) for j in ids])
def pick(z,vdd=1.8):
    return [np.round(edges(z[:,0],z[:,i],vdd/2),3).tolist() for i in (5,6)]
if __name__=='__main__':
    for openfb in [True,False]:
        st=time.time()
        try:
            (records,),m=twoway(openfb=openfb)
            print('openfb',openfb,round(time.time()-st,2),m.count('stepping completed'),[pick(z) for z in records])
            for i,r in enumerate(records):
                print(i,'max power',max(-r[:,-1])*1.8e6)
                if not i: print(np.round(r[[10,30,33,36,57,76,79,82,100]],6))
        except Exception as exc:print(str(exc)[:800])
