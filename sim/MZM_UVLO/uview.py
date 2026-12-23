"""Editable Qucs-S project. Do not write to the earlier Boot or temperature projects."""
from integrate import *
import draw_boot as db,gui_top as gt,gui_cases as gc,sim_native as sn
import drawtools as dr
from drawtools import ink,teal,blue,purple,orange,pale,sub_shape,emit
import shutil
PREVIEW=D/'preview'
PROJECT.mkdir(exist_ok=True)
for mod in (db,gt,gc,sn):
    mod.PROJECT=PROJECT;mod.SNAP=SNAP;mod.PREVIEW=PREVIEW;mod.D=D
nat=db.nat;nat.D=PREVIEW;nat.PR=PROJECT;nat.SNAP=SNAP;nat.qucs=db.qcmd
import mim_u
_unmodified_save=db.save
def save(name,body):
    if name.startswith(('Bias','Uv','Ic')) and isinstance(body,str):body=mim_u.adjust(body)
    if name in ('BiasIC_Main.sch','BiasIC_Quiet.sch','BiasIC_Margin.sch','BiasIC_Window.sch') and isinstance(body,str):
        body=body.replace('<Text 780 20 15 #00776d','<Text 935 20 15 #00776d')
    return _unmodified_save(name,body)
db.save=save
def deps():
    for z in sorted((B/'Qucs').iterdir()):
        if (z.name.startswith(('Bt','Temp')) and z.suffix=='.sch') or z.name=='BtExtEE.inc':
            s=z.read_bytes()
            if z.stem=='BtStart':
                s=s.decode('utf-8').replace('pgd 由系统供电监控给出。waitn 接片外 330 pF。','pgd 来自 UvGuard。waitn 接片外 470 pF。').replace('pgd 由系统电源监控器提供。','pgd 由片上 UvGuard 提供。').replace('两路电源稳定后，pgd 上升至核心电压。','两路电源均通过检测后，pgd 拉高。').encode('utf-8')
            save(z.name,s)
CELLS={b.name:b for b in bank()}
def shape(k):
    b=CELLS[k]
    n=len(b.ins)+1;w=240 if k in ('UvGuard','UvSense','UvGuardB','UvSenseB','UvGuardF','UvGuardC','UvSenseC') else 200
    h=max(160,40*(max(n,len(b.ports)-n)-1)+100)
    def side(ls,sign):return [(sign*(w//2+30),-20*(len(ls)-1)+40*i,v) for i,v in enumerate(ls)]
    l=side(b.ports[:n],-1);r=side(b.ports[n:],1)
    color=dict(UvCmp=blue,UvBoth=purple,UvBrake=orange).get(k,teal)
    return sub_shape(k,l,r,w,h,color),w,h,l+r
class UPage(db.Page):
    def init(self,x,y):
        super().init(x,y)
        self.c[-1]=self.c[-1].replace('MZM_ABC_Boot_prj','MZM_ABC_UVLO_prj')
    def inst(self,kind,name,x,y,wire_names=None,length=96):
        if kind not in CELLS:return super().inst(kind,name,x,y,wire_names)
        sy,w,h,p=shape(kind)
        self.c.append(f'<Sub X{name} 1 {x} {y} {-w//2+10} {h//2+4} 0 0 "{kind}.sch" 0>')
        if wire_names is None:wire_names=CELLS[kind].ports
        assert len(wire_names)==len(p)
        for (a,b,_),net in zip(p,wire_names):
            self.tie(x+a,y+b,net,'L' if a<0 else 'R',length)
    def footer(self,y,note=''):
        self.rule(20,y,self.w-40)
        self.txt(23,y+11,note or '端口    /    vd 接 1.8 V，衬底与地按图连接。器件几何尺寸单位 µm。',12,blue)
        for i,k in enumerate(CELLS[self.n].ports):
            self.port(i+1,84+((self.w-90)//len(CELLS[self.n].ports))*i,y+95,k)
            self.c[-1]=self.c[-1].replace('-46 -14','-58 -14')
    def part(self,name):
        a=[p for p in CELLS[self.n].parts if p[1]==name];assert len(a)==1,name
        self.used.append(name)
        return a[0]
    def end(self):
        assert len(set(self.used))==len(self.used)
        assert set(self.used)=={p[1] for p in CELLS[self.n].parts},(self.n,self.used)
        self.save()
    def rr(self,name,x,y,vertical=True):
        k,n,p,l,w=self.part(name);assert k=='R'
        self.resistor(n,x,y,l,w,vertical)
        if vertical:self.c[-1]=self.c[-1].replace(' 0 1 "'+dr.L18,' 0 3 "'+dr.L18)
    def qq(self,name,x,y):
        k,n,p,m,_=self.part(name)
        self.lib('PNP5',n,x,y,[str(int(m))],0,0,'39 -23')
        self.wire(x-30,y,x-54,y);self.wire(x-54,y,x-54,y+55);self.wire(x-54,y+55,x,y+55)
        self.wire(x,y+30,x,y+55);self.tie(x,y+55,'0','D',18)
        self.txt(x+40,y+5,'× '+str(int(m)),11,teal)
    def mm(self,name,x,y,gate=True,rail=False):
        k,n,(d,g,s,b),w,l=self.part(name);pm=k=='P'
        assert k in ('N','P','N3')
        self.lib({'N':'NMOS18','P':'PMOS18','N3':'NMOS33'}[k],'M'+n,x,y,[micron(w),micron(l)],int(pm),0,'60 -23')
        self.txt(x+60,y+5,f'{w:g} / {l:g}',10,blue if not pm else teal)
        if gate:self.tie(x-30,y,g,'L',58 if name.startswith('Sw') else 90)
        if s==b:
            sy=y+(-55 if pm else 55)
            self.wire(x+20,y,x+42,y);self.wire(x+42,y,x+42,sy)
            self.wire(x,sy,x+42,sy);self.wire(x,y+(-30 if pm else 30),x,sy)
            if rail:self.tie(x,sy,b,'U' if pm else 'D',42 if pm else 23)
        elif not pm:
            assert b=='0'
            self.wire(x+20,y,x+46,y);self.wire(x+46,y,x+46,y+44);self.ground(x+46,y+44)
        else:
            assert b=='vd' and pm
            self.wire(x+20,y,x+40,y);self.wire(x+40,y,x+40,y-54,b,(x+54,y-71,28))
    def invpair(self,p,n,x,y,space=174):
        self.mm(p,x,y,rail=True)
        self.mm(n,x,y+space,rail=True)
        m=y+space//2
        self.wire(x,y+30,x,m)
        self.wire(x,m,x,y+space-30)
        out=next(j[2][0] for j in CELLS[self.n].parts if j[1]==p)
        self.tie(x,m,out,'R',90)
def newcell(k,title,sub,w=2020,h=1130,meta='TSMC18    /    1.8 V'):
    z=UPage(k,w,h,round(min(960/w,690/h),3),sub=True)
    z.sy=shape(k)[0];z.used=[];z.bar(title,sub,meta)
    return z
def sense():
    z=newcell('UvSense','01    电源取样与迟滞反馈','两臂共用 ea。比较输入 tc、th 由高阻多晶硅与 PNP 产生。bc 或 bh 为高时，对应开关旁路底端电阻。',2180,1140,'TSMC18    /    双电源')
    z.box(22,133,542,808,'A    参考支路与尾电流偏置')
    z.rr('RA',144,315);z.tie(144,285,'vd','U',65)
    z.wire(144,345,144,490);z.tie(144,490,'ea','R',97)
    z.wire(144,490,144,677);z.qq('QA',144,707)
    z.mm('Bias',392,315,gate=False,rail=True)
    z.wire(362,315,328,315);z.wire(328,315,328,490);z.wire(328,490,392,490)
    z.wire(392,345,392,490);z.tie(392,490,'bias','R',108)
    z.rr('Rb',392,707);z.wire(392,490,392,677);z.tie(392,737,'0','D',44)
    z.txt(49,844,'QA 为单元管，比较支路并联 16 个单元。',12)
    z.txt(49,890,'PNP 的基极和集电极均接地。',12,teal)
    for i,(e,sup) in enumerate([('c','vd'),('h','vh')]):
        x=586+797*i; z.box(x,133,775,808,('B    1.8 V 核心取样' if not i else 'C    3.3 V 加热电源取样'),blue if not i else orange)
        a=x+135;b=x+408;c=x+600
        z.rr('Rt'+e,b,258);z.tie(b,228,sup,'U',34)
        z.wire(b,288,b,369);z.wire(a,369,b,369);z.tie(b,369,'t'+e,'R',86)
        z.rr('Rs'+e,a,495);z.wire(a,369,a,465)
        z.wire(a,525,a,677,'e'+e,(a+15,586,73));z.qq('Q'+e,a,707)
        z.rr('Rg'+e,b,495);z.wire(b,369,b,465);z.wire(b,525,b,605)
        z.rr('Rf'+e,b,707);z.wire(b,605,b,677);z.tie(b,737,'0','D',44)
        z.wire(b,605,c,605,'x'+e,(b+65,572,102));z.wire(c,605,c,677)
        z.mm('Sw'+e,c,707,rail=True)
        z.txt(x+32,844,'低电平时保留 Rf'+e+'，供电回落到较低门限才复位。',12)
        z.txt(x+32,890,('bc 由核心比较器返回。' if not i else 'bh 由加热电源比较器返回。'),12,blue if not i else orange)
    z.footer(978,'端口    /    电阻标注 L / W，MOS 标注 W / L，单位 µm。vh 通过 Rth 取样，比较器工作在 1.8 V 电源域。');z.end()
def compare():
    z=newcell('UvCmp','02    连续时间比较器','t 高于 ea 时，输出 ok 为高。bad 驱动取样网络的迟滞开关。两路比较器采用相同尺寸。',2260,1140)
    z.box(20,133,1034,803,'A    PMOS 差分输入与 NMOS 电流镜')
    z.mm('Tail',429,293,rail=True);z.wire(429,323,429,390)
    z.wire(207,390,429,390,'src',(298,359,110));z.wire(429,390,612,390)
    for k,x in [('Sns',207),('Ref',612)]:
        z.mm(k,x,482);z.wire(x,390,x,452)
        z.wire(x,512,x,609);z.wire(x,609,x,690)
    z.mm('Dio',207,720,gate=False,rail=True);z.wire(177,720,126,720);z.wire(126,609,126,720);z.wire(126,609,207,609)
    z.tie(207,609,'left','R',128);z.mm('Mir',612,720,rail=True)
    z.wire(612,609,878,609,'z',(739,579,133));z.wire(878,609,878,690)
    z.mm('Loc',878,720,gate=False,rail=True);z.wire(848,720,813,720);z.wire(813,652,813,720);z.wire(813,652,878,652)
    # Split the drain at the physical junction, as required by Qucs wire connectivity.
    z.lines=[v for v in z.lines if not v.startswith('<878 609 878 690 ')];z.wire(878,609,878,652);z.wire(878,652,878,690)
    z.txt(48,857,'MLoc 限制 z 的摆幅，缩短掉压时的翻转时间。',12,teal)
    z.box(1076,133,1160,803,'B    二级放大与互补输出',blue)
    z.invpair('Up','Down',1286,312,368)
    for j,(k,x) in enumerate([('B1',1594),('B2',1976),('B3',1976)]):
        if j==0:z.invpair(k+'P',k+'N',x,312,368)
        else:z.invpair(k+'P',k+'N',x,271+(j-1)*377,142)
    z.txt(1109,856,'bad 控制取样支路，ok 送入双路放行逻辑。',12,blue)
    z.footer(971,'端口    /    输入对共源接 src，PMOS 衬底接 vd。MOS 标注 W / L，单位 µm。');z.end()

def both():
    z=newcell('UvBoth','03    双路放行与快速复位','oc 与 oh 同时为高时，Rd 给片上 Cd 充电。任一路失效，MZap 放掉电荷，pgd 随之拉低。',2280,1150)
    z.box(20,131,877,804,'A    双输入与门')
    z.mm('C',167,321,rail=True);z.mm('H',442,321,rail=True)
    z.wire(167,351,167,429);z.wire(167,429,442,429,'x',(298,398,135));z.wire(442,351,442,429)
    z.mm('K',167,554,rail=False);z.wire(167,429,167,524)
    z.mm('L',167,720,rail=True);z.wire(167,584,167,690,'y',(187,614,46))
    z.invpair('BufP','BufN',727,321,399)
    z.txt(51,852,'两路均通过时，x 为低，rawok 为高。',12,teal)
    z.box(919,131,699,804,'B    延迟放行与主动放电',blue)
    z.rr('Rd',1094,351,False);z.tie(1064,351,'rawok','L',98)
    z.wire(1124,351,1274,351,'slow',(1165,317,72));z.wire(1274,351,1443,351)
    z.mm('Zap',1443,665,rail=True);z.wire(1443,351,1443,635)
    _,n,_,w,l=z.part('Cd');z.lib('Cmim',n,1274,553,[micron(l),micron(w)],0,3,'21 -23')
    z.wire(1274,351,1274,523);z.tie(1274,583,'0','D',62)
    z.txt(1301,559,'38 × 38',10,teal)
    z.txt(956,849,'Cd 只用于短时确认，读码等待由下一级完成。',12,blue)
    z.box(1640,131,616,804,'C    恢复逻辑电平',purple)
    z.invpair('PreP','PreN',1806,321,399);z.invpair('OutP','OutN',2095,321,399)
    z.txt(1670,849,'pgd 低电平时，计时支路复位。',12,purple)
    z.footer(979,'端口    /    Rd 标注 L / W，Cd 标注两边长度，MOS 标注 W / L，单位 µm。');z.end()
def brake():
    z=newcell('UvBrake','04    加热支路独立关断','vd 接加热电源。valid 失效后，两个高阻电阻把 brake 拉高，分别对控制栅和积分电容放电。',1830,1090,'TSMC18    /    3.3 V')
    z.box(24,128,632,743,'A    3.3 V 域上拉与许可输入',orange)
    z.rr('Rtop',266,307);z.tie(266,277,'vd','U',65)
    z.rr('Rlow',266,461);z.wire(266,337,266,431,'split',(288,366,43))
    z.wire(266,491,266,555);z.tie(266,555,'brake','R',165)
    z.mm('Allow',266,691,rail=True);z.wire(266,555,266,661)
    z.box(676,128,565,743,'B    双节点钳位',teal)
    for name,x,node in [('Gate',837,'ctrl'),('Cap',1104,'capx')]:
        z.mm(name,x,541,rail=True);z.tie(x,511,node,'U',178)
    z.txt(708,724,'ctrl 驱动功率管。capx 接 1 nF 积分电容。',12)
    z.txt(708,784,'原有 safe 放电支路仍保留。',12,teal)
    z.box(1262,128,546,743,'C    供电状态',blue)
    for i,(line,sz,c) in enumerate([
        ('valid 高',15,teal),('MAllow 导通，拉低 brake。',12,ink),('反馈环决定实际加热功率。',12,ink),
        ('valid 低或核心断电',15,orange),('只要加热电源仍在，brake 就能拉高。',12,ink),('MGate 与 MCap 分别钳位两处。',12,ink),
        ('加热电源断开',15,blue),('此支路失去供电，核心侧 safe 接管。',12,ink)]):
        z.txt(1294,222+72*i,line,sz,c)
    z.footer(918,'端口    /    vd 接 3.3 V。三只 NMOS 均为 3.3 V 器件。valid 只接 MAllow 的栅极。尺寸单位 µm。');z.end()
def guard():
    z=newcell('UvGuard','双路电源监测    /    UvGuard','两路共用参考支路。oc、oh 是未延时的比较结果，pgd 是送给上电加载器的电源有效信号。',2010,1140,'TSMC18    /    双电源')
    z.box(24,143,599,792,'01    取样与反馈')
    z.box(645,143,639,792,'02    核心与加热电源判断',blue)
    z.box(1306,143,680,792,'03    延时放行，快速复位',purple)
    for name,x,y in [('Sense',323,454),('Core',959,365),('Heat',959,734),('Both',1647,454)]:
        k,n,p,_,_=z.part(name);z.inst(k,n,x,y,p)
    for x,start,lines,col in [(60,703,['vd 接 1.8 V 核心电源，vh 接 3.3 V 加热电源。','ea 与 bias 供两个比较器共用。','bc、bh 分别控制两臂迟滞。'],teal),(1341,703,['供电异常时，pgd 拉低并清空计时节点。','恢复后重新计时，再读取三个温区码。','加热许可与关断在上层图中处理。'],purple)]:
        for i,s in enumerate(lines):z.txt(x,start+61*i,s,12,col if not i else ink)
    z.txt(689,545,'上路比较 tc 与 ea，下路比较 th 与 ea。',12,blue)
    z.footer(978,'端口    /    oc 与 oh 高有效。pgd 低有效复位。外部只提供两路电源，无外部复位脉冲。');z.end()
def makecells(render=False):
    deps()
    for f in (sense,compare,both,brake,guard):f()
    if render:
        for k in CELLS:nat.render(k,'.sch')
if __name__=='__main__':makecells(True)

