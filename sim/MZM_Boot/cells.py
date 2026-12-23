"""Source of truth for the transistor network and its Qucs-S hierarchy. Units are micrometres."""
from dataclasses import dataclass
from collections import OrderedDict
from coding import TAGS,PERM
cells=OrderedDict()
@dataclass(frozen=True)
class Part:
    kind:str
    name:str
    pins:tuple
    w:float=0
    l:float=0
class Cell:
    def __init__(self,name,ins,outs,title=''):
        self.name=name;self.ins=ins.split();self.outs=outs.split();self.title=title;self.parts=[]
        self.ports=['vp']+self.ins+self.outs
        assert len(set(self.ports))==len(self.ports)
        cells[name]=self
    def add(self,kind,name,pins,w=0,l=0):
        if isinstance(pins,str):pins=pins.split()
        assert not any(j.name.lower()==name.lower() for j in self.parts)
        self.parts.append(Part(kind,name,tuple(pins),w,l))
    def x(self,kind,name,pins):
        if isinstance(pins,str):pins=pins.split()
        assert len(pins)+1==len(cells[kind].ports),(kind,pins,cells[kind].ports)
        self.add(kind,name,['vp']+list(pins))
    def m(self,kind,n,d,g,s,w,l=.36):
        self.add(kind,n,[d,g,s,'vp' if kind=='P' else '0'],w,l)
    def inv(self,n,i,o,wn=1,wp=2,l=.36):
        self.m('P',n+'p',o,i,'vp',wp,l); self.m('N',n+'n',o,i,'0',wn,l)
    def nand(self,n,ins,y,size=1):
        for i,a in enumerate(ins):
            self.m('P',n+'p'+str(i),y,a,'vp',size*2)
            self.m('N',n+'n'+str(i),y if i==0 else 'j'+n+str(i),a,'0' if i==len(ins)-1 else 'j'+n+str(i+1),len(ins)*size)
    def tg(self,n,d,en,enb,y):
        self.m('N',n+'n',y,en,d,1);self.m('P',n+'p',y,enb,d,2)
    def count(self):
        out={'N':0,'P':0,'RP':0,'CM':0,'N3':0}
        for p in self.parts:
            if p.kind in out:out[p.kind]+=1
            else:
                for k,v in cells[p.kind].count().items():out[k]+=v
        return out
    def spice(self,mc=False):
        out=['.subckt '+self.name+' '+' '.join(self.ports)]
        for p in self.parts:
            nodes=' '.join(p.pins)
            if p.kind in ['P','N','N3']:
                mism=mc and p.kind!='N3'
                mod=p.kind[0].lower()+'ch'+('3' if p.kind=='N3' else '_mac' if mism else '')
                line=('X' if mism else 'M')+p.name+' '+nodes+' '+mod+f' W={p.w:g}U L={p.l:g}U'+(' mismatchflag=1' if mism else '')
            elif p.kind=='RP':
                line=f'X{p.name} {nodes} rppolyhri L={p.l:g}U W={p.w:g}U mismatchflag={int(mc)}'
            elif p.kind=='CM':
                line=f'X{p.name} {nodes} mimcap_2p0_sin_3ds lt={p.l:g}U wt={p.w:g}U'
            else:line=f'X{p.name} {nodes} {p.kind}'
            out.append(line)
        return '\n'.join(out+[f'.ends {self.name}'])+'\n'
def net(names,mc=False):
    sub=[]
    def walk(k):
        for p in cells[k].parts:
            if p.kind in cells:walk(p.kind)
        if k not in sub:sub.append(k)
    for k in names:walk(k)
    return '\n'.join(cells[k].spice(mc) for k in sub)
def primitives():
    for n in [2,3,4]:
        ins='a b c d'.split()[:n]
        a=Cell('BtNd'+str(n),' '.join(ins),'y',f'{n} 输入与非')
        a.nand('g',ins,'y')
    for name,wn,wp in [('BtInv',1,2),('BtInv4',4,8),('BtInv20',20,40)]:
        a=Cell(name,'a','y','反相缓冲')
        a.inv('g','a','y',wn,wp)
    a=Cell('BtXor','a b','y','异或')
    a.inv('a','a','an');a.inv('b','b','bn')
    a.tg('l','b','an','a','y');a.tg('h','bn','a','an','y')
    a=Cell('BtLatch','d en eb rn','q qb','传输门静态锁存')
    a.tg('d','d','en','eb','mem')
    a.nand('r',['mem','rn'],'qb')
    a.inv('o','qb','q')
    a.tg('k','q','eb','en','mem')
    a=Cell('BtFlip','d ck cb rn','q qb','主从触发器')
    a.x('BtLatch','ma','d cb ck rn mid mdn')
    a.x('BtLatch','sl','mid ck cb rn q qb')
    a=Cell('BtDiv','ck rn','q qb','下降沿二分频')
    a.x('BtInv','ic','ck cb')
    a.x('BtFlip','d','qb cb ck rn q qb')
primitives()

def sequencing():
    a=Cell('BtCounter','clk go','q0 q1 q2 q3 q4 q5 b3 b4 b5','六位串行进位计数')
    for i in range(6):
        pre='clk' if i==0 else 'q'+str(i-1)
        a.x('BtDiv','d'+str(i),[pre,'go',f'q{i}',f'b{i}'])
    a=Cell('BtTiming','go clk q0 q1 q2 q3 q5 b3 b4 b5','run tx gate word done','读命令与停止条件')
    # Only counter states 6 and 7 drive MOSI high -> 03h / 00h.
    a.x('BtNd3','top','b5 b4 b3 upb')
    a.x('BtInv','lo','upb first')
    a.x('BtNd3','nd','first q2 q1 txn')
    a.x('BtInv','tx','txn tx')
    a.x('BtNd2','w','q5 q3 wordb')
    a.x('BtInv','word','wordb word')
    a.x('BtNd2','f','q0 word doneb')
    a.x('BtInv','done','doneb done')
    a.x('BtNd2','r','go doneb rn')
    a.x('BtInv','run','rn run')
    a.x('BtNd2','sc','wordb clk gbar')
    a.x('BtInv4','ck','gbar gate')
    a=Cell('BtTx','run tx gate','csb si sck ck cb','SPI 总线驱动和片内时钟')
    a.x('BtInv','a0','run idle')
    for i,src,dst in [('a','idle','csb'),('b','tx','si'),('c','gate','sck')]:
        a.x('BtInv4',i+'1',src+' int'+i)
        a.x('BtInv20',i+'2','int'+i+' '+dst)
    a.x('BtInv4','id','gate ig')
    a.x('BtInv20','ic','ig ck')
    a.x('BtInv20','ib','ck cb')
    a=Cell('BtMaster','pgd waitn','go rc ck cb si sck csb word done','上电、时钟与串行读取')
    a.x('BtStart','pwr','pgd waitn go')
    a.x('BtOsc','osc','run clk rc')
    a.x('BtCounter','cnt','clk go q0 q1 q2 q3 q4 q5 b3 b4 b5')
    a.x('BtTiming','fsm','go clk q0 q1 q2 q3 q5 b3 b4 b5 run tx gate word done')
    a.x('BtTx','io','run tx gate csb si sck ck cb')
def storage():
    a=Cell('BtByte','sd ck cb rn','d0 d1 d2 d3 p0 p1 p2 p3','八位串入并出寄存器')
    names=a.outs
    for i,q in enumerate(names):
        a.x('BtFlip','bit'+str(i),[names[i-1] if i else 'sd','ck','cb','rn',q,'nb'+str(i)])
    a=Cell('BtCheck','d0 d1 d2 d3 p0 p1 p2 p3','s0 s1 s2 s3','四个校验方程')
    a.x('BtXor','lo','d0 d1 lo')
    a.x('BtXor','hi','d2 d3 hi')
    for i in range(4):
        a.x('BtXor',f'pa{i}',[f'p{i}',f'd{PERM[i]^1}',f'u{i}'])
        a.x('BtXor',f'pb{i}',[f'u{i}','hi' if PERM[i]<2 else 'lo',f's{i}'])
    a=Cell('BtTag','s0 s1 s2 s3 t0 t1 t2 t3','ok','温区标签核对')
    for i in range(4):
        a.x('BtXor',f't{i}',[f's{i}',f't{i}',f'bad{i}'])
        a.x('BtInv',f'b{i}',[f'bad{i}',f'ok{i}'])
    a.x('BtNd4','and','ok0 ok1 ok2 ok3 no')
    a.x('BtInv','out','no ok')
    a=Cell('BtMask','d0 d1 d2 d3 load','o0 o1 o2 o3','装载前输出中码 8')
    for i in range(3):
        a.x('BtNd2',f'ad{i}',[f'd{i}','load',f'ib{i}'])
        a.x('BtInv',f'nb{i}',[f'ib{i}',f'o{i}'])
    a.x('BtInv','i3','d3 n3')
    a.x('BtNd2','a3','n3 load o3')
    a=Cell('BtBank','sd ck cb rn load t0 t1 t2 t3','sout good o0 o1 o2 o3','一档温区寄存器与校验')
    a.x('BtByte','mem','sd ck cb rn d0 d1 d2 d3 p0 p1 p2 sout')
    a.x('BtCheck','cal','d0 d1 d2 d3 p0 p1 p2 sout s0 s1 s2 s3')
    a.x('BtTag','cmp','s0 s1 s2 s3 t0 t1 t2 t3 good')
    a.x('BtMask','buf','d0 d1 d2 d3 load o0 o1 o2 o3')
    a=Cell('BtApprove','go word done goodc goodm goodh','load valid safe fault','校验、提交与加热许可')
    a.x('BtNd3','a','goodc goodm goodh bad')
    a.x('BtInv','b','bad match')
    a.x('BtNd3','c','go word match hold')
    a.x('BtInv4','d','hold load')
    a.x('BtNd2','e','done load nv')
    a.x('BtInv4','f','nv valid')
    a.x('BtInv4','g','valid safe')
    a.x('BtNd3','h','go done bad nb')
    a.x('BtInv','i','nb fault')
    a=Cell('BtStore','so ck cb go word done','valid safe fault load goodc goodm goodh cold0 cold1 cold2 cold3 norm0 norm1 norm2 norm3 high0 high1 high2 high3','三个温区的静态保持与校验')
    a.x('BtInv','s0','so son');a.x('BtInv','s1','son din')
    a.x('BtInv20','pr','go clr');a.x('BtInv20','rl','clr rn')
    # MSB first. High temperature is shifted in last. Each address has its own fixed tag.
    for j in range(3):
        s1=['mout','hout','din'][j];s2=['cout','mout','hout'][j]
        name=['cold','norm','high'][j]
        mask=['vp' if (TAGS[j]>>b)&1 else '0' for b in range(4)]
        a.x('BtBank','m'+str(j),[s1,'ck','cb','rn','load',*mask,s2,'good'+'cmh'[j],*[name+str(b) for b in range(4)]])
    a.x('BtApprove','dec','go word done goodc goodm goodh load valid safe fault')
    a=Cell('BtBoot','pgd waitn so','csb sck si go rc word done load valid safe fault goodc goodm goodh cold0 cold1 cold2 cold3 norm0 norm1 norm2 norm3 high0 high1 high2 high3','SPI 自主加载与静态修调码')
    a.x('BtMaster','master','pgd waitn go rc ck cb si sck csb word done')
    a.x('BtStore','store','so ck cb go word done '+' '.join(cells['BtStore'].outs))


def ring(length=1050,side=20):
    """Three distributed RC nodes keep the counter clock separate from a regenerative threshold."""
    a=Cell('BtOsc','run','clk rc','三级 RC 时钟与自停')
    a.x('BtInv','a','rc x1')
    a.x('BtInv','b','c1 x2')
    a.x('BtNd2','c','c2 run x3')
    for j,(src,dst) in enumerate((('x1','c1'),('x2','c2'),('x3','rc'))):
        a.add('RP','R'+str(j),[src,dst],2.5,length)
        a.add('CM','C'+str(j),[dst,'0'],side,side)
    a.x('BtNd2','clk','x1 run genb')
    a.x('BtInv4','bf','genb clk')


def delay():
    # The RC node drives a feedforward buffer. Enabling the counter must not depend
    # on a regenerative input changing inside the active master-slave latch.
    a=Cell('BtStart','pgd waitn','go','电源放行与延时')
    a.x('BtInv','ip','pgd pdown')
    a.add('RP','Ra','pgd join',2.5,1150);a.add('RP','Rb','join waitn',2.5,1150)
    a.m('N','dr','waitn','pdown','0',12,.36)
    a.x('BtInv','st','waitn waitb')
    a.x('BtInv','in','waitb late')
    a.x('BtNd2','rn','late pgd gob')
    a.x('BtInv4','go','gob go')


# The shipping subcircuits must be selected even when this module is imported by itself.
ring()
delay()
sequencing()
storage()

