"""Editable native Qucs-S symbols, nets, diagrams and guarded local saves."""
from common import *
import shutil,uuid
import native as nat
SNAP=D/'Qucs'
SNAP.mkdir(exist_ok=True)
nat.D=D;nat.SNAP=SNAP
LIB=PR.parent/'user_lib'
TITLE='MZMTemp'
L18=(LIB/'TSMC18').as_posix()
LTH=(LIB/TITLE).as_posix()
ink='#15354c';teal='#00776d';blue='#275790';purple='#674394';orange='#ae4916';pale='#b2c8d3'
def safe(name,body,where=PR):
    live=where/name;snap=SNAP/name
    if live.exists() and live.read_text(encoding='utf-8')!=body:
        if not snap.is_file() or snap.read_bytes()!=live.read_bytes():
            raise FileExistsError('Keep local changes: '+str(live))
    snap.write_text(body,encoding='utf-8')
    if not live.exists() or snap.read_bytes()!=live.read_bytes():shutil.copyfile(snap,live)
def library():
    # Supplemental GUI definition only. The PDK and the existing library stay unchanged.
    original=(LIB/'TSMC18.lib').read_text(encoding='utf-8')
    body=f'<Qucs Library 26.2.0 "{TITLE}">\n\n'
    for k in ['PNP5','PNP5M']:
        flag='1' if k[-1]=='M' else '0'
        body+=f'''<Component {k}>
  <Description>
5 um emitter vertical PNP. C B E, multiplicity m. Local PDK required. mismatchflag {flag}
  </Description>
  <Spice>
.SUBCKT {TITLE}_{k} ref c b e nunit=1
Xcore c b e pnp5_mis multi={{nunit}} mismatchflag={flag}
.ENDS {TITLE}_{k}
  </Spice>
  <Symbol>
    <.ID 35 -24 Q "1=nunit=1=Emitter units=">
    <.PortSym 0 30 1 270 C>
    <.PortSym -30 0 2 0 B>
    <.PortSym 0 -30 3 90 E>
    <Line -30 0 18 0 #083e64 2 1>
    <Line -12 -14 0 28 #083e64 4 1>
    <Line -12 -5 12 -12 #083e64 2 1>
    <Line -12 5 12 12 #083e64 2 1>
    <Line 0 -30 0 13 #083e64 2 1>
    <Line 0 30 0 -13 #083e64 2 1>
    <Line -8 -9 8 -1 #083e64 2 1>
    <Line -8 -9 1 -8 #083e64 2 1>
  </Symbol>
</Component>

'''
    for typ in ['NMOS18','PMOS18','Rpoly']:
        item=re.search(fr'<Component {typ}>.*?</Component>',original,re.S)[0]
        item=item.replace('TSMC18_'+typ,TITLE+'_'+typ+'M').replace('Component '+typ+'>','Component '+typ+'M>')
        if typ=='Rpoly':
            item=item.replace('L=50u W=1u','L=125u W=2.5u').replace('=L=50u','=L=125u').replace('=W=1u','=W=2.5u').replace('w={W}\n','w={W} mismatchflag=1\n')
        else:
            item=item.replace('Mcore d g s b '+typ[0].lower()+'ch W={W} L={L}', 'Xcore d g s b '+typ[0].lower()+'ch_mac W={W} L={L} mismatchflag=1')
        assert 'mismatchflag=1' in item
        body+=item+'\n\n'
    safe(TITLE+'.lib',body,LIB)
def getsrc(name='BiasTrim_Cal',ext='.sch'):
    return (PR/(name+ext)).read_text(encoding='utf-8')
def headers(name,w,h,scale,sub=False,dpl=False):
    return f'''<Qucs Schematic 26.2.0>
<Properties>
  <View=0,0,{w},{h},{scale},0,0>
  <Grid=10,10,{0 if dpl else 1}>
  <DataSet={name}.dat>
  <DataDisplay={name}.{'sch' if dpl else 'dpl'}>
  <OpenDisplay={0 if sub or dpl else 1}>
  <Script={name}.m>
  <RunScript=0>
  <showFrame=0>
  <FrameText0=RoF</FrameText0>
  <FrameText1=MZM</FrameText1>
  <FrameText2=TSMC 180 nm</FrameText2>
  <FrameText3=Thermal</FrameText3>
</Properties>
'''.replace('</FrameText0','').replace('</FrameText1','').replace('</FrameText2','').replace('</FrameText3','')
def emit(l):
    return ''.join('  '+z+'\n' for z in l)
def template(n,header,sy,c,w,d,t):
    s=header
    for k,v in zip(['Symbol','Components','Wires','Diagrams','Paintings'],[sy,c,w,d,t]):
        s+=f'<{k}>\n'+emit(v)+f'</{k}>\n'
    return s
def sub_shape(name,left,right,width,height,color=teal,tag=''):
    pp=left+right
    assert all((x%10==0 and y%10==0) for x,y,k in pp)
    a,b=width//2,height//2
    z=[f'<.ID {-a+10} {b+6} X>',f'<Rectangle {-a} {-b} {width} {height} {color} 3 1 #ffffff 1 0>']
    z.append(f'<Text {-a+13} {-b+7} 12 {color} 0 "{name}">')
    if tag:z.append(f'<Text {-a+13} {b-30} 10 {color} 0 "{tag}">')
    for j,(x,y,k) in enumerate(pp,1):
        sign=1 if x<0 else -1
        xpos=-a+9 if x<0 else a-10-10*len(k)
        z.append(f'<.PortSym {x} {y} {j} {0 if x<0 else 180}>')
        z.append(f'<Line {x} {y} {sign*(abs(x)-a)} 0 {color} 2 1>')
        z.append(f'<Text {xpos} {y-12} 10 {ink} 0 "{k}">')
    return z
class Sheet:
    def __init__(self,name,w=2280,h=1540,scale=.41,sub=False,dpl=False):
        self.n=name;self.w=w;self.h=h;self.s=scale;self.sub=sub;self.dpl=dpl
        self.sy=[];self.c=[];self.lines=[];self.t=[];self.plots=[]
    def dump(self):
        return template(self.n,headers(self.n,self.w,self.h,self.s,self.sub,self.dpl),self.sy,self.c,self.lines,self.plots,self.t)
    def save(self):
        safe(self.n+('.dpl' if self.dpl else '.sch'),self.dump())
    def txt(self,x,y,v,size=12,cl=ink):
        assert '"' not in v
        self.t.append(f'<Text {x} {y} {size} {cl} 0 "{v}">')
    def box(self,x,y,w,h,title='',color=teal):
        self.t.append(f'<Rectangle {x} {y} {w} {h} {pale} 2 1 #ffffff 1 0>')
        if title:self.txt(x+19,y+10,title,15,color)
    def rule(self,x,y,w):
        self.t.append(f'<Line {x} {y} {w} 0 {pale} 2 1>')
    def wire(self,x,y,a,b,net='',pos=None):
        assert (x==a)^(y==b),(x,y,a,b)
        if a<x or b<y:x,y,a,b=a,b,x,y
        tx,ty,mark=(pos if pos else (x+4,y-29,(a-x+b-y)//2)) if net else (0,0,0)
        self.lines.append(f'<{x} {y} {a} {b} "{net}" {tx} {ty} {mark} "">')
    def tie(self,x,y,v,direction='L',length=80):
        if v=='0':
            self.wire(x,y,x,y+length);self.ground(x,y+length);return
        if direction=='L':self.wire(x-length,y,x,y,v)
        if direction=='R':self.wire(x,y,x+length,y,v,(x+8,y-29,length//2))
        if direction=='U':self.wire(x,y,x,y-length,v,(x+9,y-length-6,length//2))
        if direction=='D':self.wire(x,y,x,y+length,v,(x+9,y+length-16,length//2))
    def ground(self,x,y):
        self.c.append(f'<GND * 1 {x} {y} 0 0 0 0>')
    def lib(self,typ,n,x,y,dims,mir=0,rot=0,offset='52 -25'):
        src=LTH if typ.startswith('PNP') or typ.endswith('M') else L18
        vals=' '.join('"'+str(z)+'" 0' for z in dims)
        self.c.append(f'<Lib {n} 1 {x} {y} {offset} {mir} {rot} "{src}" 0 "{typ}" 0 {vals}>')
    def mos(self,n,x,y,p,w,l,body=True,mc=False,color=teal,vdd='vsen'):
        self.lib(('P' if p else 'N')+'MOS18'+('M' if mc else ''),n,x,y,[f'{w:g}u',f'{l:g}u'],int(p))
        self.txt(x+52,y+2,f'{w:g} / {l:g}',10,color)
        if body:
            self.wire(x+20,y,x+40,y)
            self.wire(x+40,y,x+40,y+(-50 if p else 50))
            self.wire(x,y+(-50 if p else 50),x+40,y+(-50 if p else 50))
            self.wire(x,y+(-30 if p else 30),x,y+(-50 if p else 50))
        else:
            self.wire(x+20,y,x+35,y)
            if p:self.wire(x+35,y,x+35,y-60,vdd,(x+48,y-73,30))
            else:self.wire(x+35,y,x+35,y+40);self.ground(x+35,y+40)
    def resistor(self,n,x,y,l,w=2.5,vertical=False,mc=False):
        self.lib('Rpoly'+('M' if mc else ''),n,x,y,[f'{l:g}u',f'{w:g}u'],0,1 if vertical else 0,'26 -27' if vertical else '-25 -40')
        self.txt(x+26 if vertical else x-43,y+4 if vertical else y+13,f'{l:g} / {w:g}',10,blue)
    def voltage(self,n,x,y,expr):
        self.c.append(f'<S4Q_V {n} 1 {x} {y} 19 -15 0 1 "{expr}" 0 "" 0 "" 0 "" 0 "" 0>')
    def cap(self,n,x,y,expr):
        self.c.append(f'<C {n} 1 {x} {y} 18 -20 0 1 "{expr}" 1 "" 0 "neutral" 0>')
    def port(self,i,x,y,net):
        self.c.append(f'<Port P{i} 1 {x} {y} -46 -14 0 0 "{i}" 1 "analog" 0 "v" 0 "" 0>')
        self.tie(x,y,net,'R',90)
    def instance(self,n,file,x,y,pp,values,off):
        self.c.append(f'<Sub {n} 1 {x} {y} {off[0]} {off[1]} 0 0 "{file}.sch" 0>')
        assert len(pp)==len(values)
        for (a,b,k),v in zip(pp,values):
            self.tie(x+a,y+b,v,'L' if a<0 else 'R',90)
    def spice(self,n,x,y,lines):
        assert len(lines)<=5 and all('"' not in s for s in lines)
        tail=' '.join(f'"{q}" 0' for q in list(lines)+['']*(5-len(lines)))
        self.c.append(f'<SpiceModel {n} 1 {x} {y} -34 21 0 0 {tail}>')
    def init(self,x,y):
        z=next(q.strip() for q in getsrc().splitlines() if '<SPICEINIT ' in q)
        self.c.append(z.replace('80 1840',f'{x} {y}').replace('set ngbehavior=hs','set ngbehavior=hs\\nset num_threads=1'))
    def sim(self,x,y,cmd,files):
        cmd=cmd.strip().replace('\n','\\n')
        assert '"' not in cmd
        names=';'.join('custom#'+k+'#.plot' for k in files)
        self.c.append(f'<.CUSTOMSIM RUN 1 {x} {y} 0 46 0 0 "{cmd}" 0 "" 0 "{names}" 0>')
    def chart(self,x,y,w,h,xr,yr,xt,yt,curves,lg=False):
        style='10' if lg else '00'
        a=f'<Rect {x} {y} {w} {h} 3 #d6e1e8 1 {style} 0 {xr} 0 {yr} 1 -1 1 1 315 0 225 1 0 0 "{xt}" "{yt}" "">'
        for i,item in enumerate(curves):
            key,color,*opts=item
            a+=f'\n    <"ngspice/{key}" {color} {3 if i==0 else 2} 3 0 {opts[0] if opts else 0} 0>'
        self.plots.append(a+'\n  </Rect>')
