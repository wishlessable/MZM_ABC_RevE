"""Generate native Qucs-S subcircuits for all active-device blocks. No changes to the old project."""
from measure import *
from eeprom import chip
import drawtools as dr
import shutil,uuid
from drawtools import ink,teal,blue,purple,orange,pale,emit,sub_shape
from cells import cells
default_design()
PROJECT=PR.parent/'MZM_ABC_Boot_prj'
PROJECT.mkdir(exist_ok=True)
SNAP.mkdir(exist_ok=True)
PREVIEW=D/'preview';PREVIEW.mkdir(exist_ok=True)
nat=dr.nat
nat.D=PREVIEW;nat.PR=PROJECT;nat.SNAP=SNAP
def save(name,body):
    live=PROJECT/name;back=SNAP/name
    data=body if isinstance(body,bytes) else body.encode('utf8')
    if live.is_file() and live.read_bytes()!=data:
        if not back.is_file() or back.read_bytes()!=live.read_bytes():raise FileExistsError('Local edits retained in '+str(live))
    if not back.exists() or back.read_bytes()!=data:back.write_bytes(data)
    if not live.exists() or live.read_bytes()!=data:shutil.copyfile(back,live)
def qcmd(*params):
    p=sp.run([str(Q),*params],cwd=PROJECT,creationflags=sp.CREATE_NO_WINDOW,capture_output=True,timeout=4800)
    msg=(p.stdout+p.stderr).decode('utf8','replace')
    if p.returncode or re.search(r'failed|error|aborted|fatal',msg,re.I):raise RuntimeError(msg[-1900:])
    return msg
nat.qucs=qcmd
class Page(dr.Sheet):
    def save(self):save(self.n+('.dpl' if self.dpl else '.sch'),self.dump())
    def init(self,x,y):
        src=next(q.strip() for q in dr.getsrc('BiasTrim_Track').splitlines() if '<SPICEINIT ' in q)
        src=src.replace('80 1840',f'{x} {y}').replace('../models/TSMC18 )','../models/TSMC18 ../../../../QucsWorkspace/MZM_ABC_Boot_prj ../../../../../QucsWorkspace/MZM_ABC_Boot_prj )')
        self.c.append(src)
    def R(self,name,x,y,value):
        self.c.append(f'<R {name} 1 {x} {y} 18 -19 0 1 "{value}" 1 "26.85" 0 "0.0" 0 "0.0" 0 "26.85" 0 "european" 0>')
    def inst(self,kind,name,x,y,wire_names=None):
        sym,w,h,pins=symbol(kind)
        if wire_names is None:wire_names=cells[kind].ports
        assert len(wire_names)==len(pins)
        self.c.append(f'<Sub X{name} 1 {x} {y} {-w//2+10} {h//2+4} 0 0 "{kind}.sch" 0>')
        for (a,b,_),v in zip(pins,wire_names):
            if v!='0':self.tie(x+a,y+b,v,'L' if a<0 else 'R',100)
            else:
                xx=x+a+(-90 if a<0 else 90)
                self.wire(xx,y+b,x+a,y+b)
                self.ground(xx,y+b)
    def bar(self,txt,sub,meta='TSMC18    /    1.8 V'):
        self.txt(24,9,txt,20)
        self.txt(self.w-312,17,meta,13,teal)
        self.rule(20,55,self.w-40)
        if sub:self.txt(25,74,sub,13,blue)
    def portrow(self,cell,begin):
        self.rule(20,begin,self.w-40)
        self.txt(22,begin+10,'端口    /    标号与上层符号一致，vp 为数字电源，衬底接相应电源轨',12,blue)
        cols=max(2,(self.w-50)//210)
        for i,n in enumerate(cell.ports):
            self.port(i+1,88+(i%cols)*210,begin+97+82*(i//cols),n)
            self.c[-1]=self.c[-1].replace(' -46 -14 ',' -59 -14 ')
    def mosdraw(self,p,x,y,inline=False):
        d,g,s,b=p.pins
        pm=p.kind=='P'
        assert b==('vp' if pm else '0')
        self.lib('PMOS18' if pm else 'NMOS18','M'+p.name,x,y,[micron(p.w),micron(p.l)],int(pm),0,'65 -22')
        self.txt(x+65,y+4,f'{p.w:g} / {p.l:g}',10,teal if pm else blue)
        if inline:
            self.tie(x-30,y,g,'L',80)
            if s==b:
                yy=y+(-48 if pm else 48)
                self.wire(x+20,y,x+38,y);self.wire(x+38,y,x+38,yy)
                self.wire(x,yy,x+38,yy);self.wire(x,y+(-30 if pm else 30),x,yy)
                self.tie(x,yy,b,'L' if pm else 'D',75 if pm else 20)
            else:
                self.wire(x+20,y,x+42,y)
                if pm:self.wire(x+42,y,x+42,y-60,b,(x+55,y-75,28))
                else:self.wire(x+42,y,x+42,y+43);self.ground(x+42,y+43)
        else:
            self.tie(x-30,y,g,'L',97)
            self.wire(x+20,y,x+42,y)
            if pm:self.wire(x+42,y,x+42,y-55,b,(x+56,y-73,20))
            else:self.wire(x+42,y,x+42,y+42);self.ground(x+42,y+42)
            for yy,nd in ((y-30,s if pm else d),(y+30,d if pm else s)):
                if nd=='0':self.tie(x,yy,nd,'D',48)
                else:
                    ny=yy+(-50 if yy<y else 50)
                    self.wire(x,yy,x,ny);self.tie(x,ny,nd,'L',82)
    def passive(self,p,x,y):
        n=p.name;u,v=p.pins
        self.lib('Rpoly' if p.kind=='RP' else 'Cmim',n,x,y,[micron(p.l),micron(p.w)],0,0,'-20 -49')
        self.tie(x-30,y,u,'L',95)
        if v=='0':self.wire(x+30,y,x+110,y);self.ground(x+110,y)
        else:self.tie(x+30,y,v,'R',95)
        self.txt(x-59,y+33,('L / W    ' if p.kind=='RP' else 'MIM    ')+f'{p.l:g} / {p.w:g}',11,teal)
def symbol(key):
    a=cells[key]
    leftcount={'BtBoot':15,'BtStore':14}.get(key,1+len(a.ins))
    names=a.ports
    k=max(leftcount,len(names)-leftcount)
    w=240 if k>6 else 200
    h=max(140,(k-1)*40+100)
    def side(seq,sign):
        return [(sign*(w//2+30),-20*(len(seq)-1)+40*i,n) for i,n in enumerate(seq)]
    l=side(names[:leftcount],-1);r=side(names[leftcount:],1)
    c=purple if key in ('BtBank','BtStore','BtByte','BtFlip','BtLatch') else blue if key in ('BtCheck','BtXor','BtTag','BtMask') else teal
    return sub_shape(key,l,r,w,h,c),w,h,l+r
guides={
'BtInv':'基础缓冲，尺寸为 W / L，单位 µm。输出 y 取输入 a 的反相。',
'BtInv4':'内部驱动级，尺寸为 W / L，单位 µm。输出 y 取输入 a 的反相。',
'BtInv20':'时钟与总线末级，尺寸为 W / L，单位 µm。未包括焊盘、ESD 及键合线。',
'BtXor':'输入 a 选择 b 或其反相。两个反相器产生互补输入，两个传输门共用 y 节点。',
'BtLatch':'en 为高时采样 d，eb 为高时闭合反馈。rn 低有效。复位优先于使能。',
'BtFlip':'主级在 ck 低时透明，从级在 ck 高时透明。rn 拉低时两级清零。cb 由上层统一提供。',
'BtDiv':'交换主从触发器时钟，将反相输出送回输入。进位从 q 的下降沿触发。',
'BtCounter':'q0 最快，q5 最慢。go 为低时清零。计数改变安排在串行数据采样之后。',
'BtTiming':'前八拍发 03h，后八拍发 00h。计数 40 时禁止新的 SCK，41 时撤销片选。',
'BtTx':'csb、si、sck 接片外存储器，ck 与 cb 接寄存器。输出负载置于上层。',
'BtMaster':'供电有效后延时，再发出 40 拍。内部多走一拍以满足 CS 保持时间，然后停钟。',
'BtByte':'最高位先到，从 d0 逐拍推至 p3。每一位都使用静态主从触发器。',
'BtCheck':'D2 接线。s0 至 s3 由对应 p 位与其余三位数据异或，依次跳过 d3、d0、d2、d1。',
'BtTag':'逐位比较校验值与温区标签，四位全相等时 ok 才有效。标签在 BtStore 里接电源或地。',
'BtMask':'load 为低时只置最高位，输出 1000。load 为高时并行输出四位修调码。',
'BtBank':'一字节由高四位校验位与低四位数据组成。sout 送往下一个温区。',
'BtApprove':'字节全部通过后先提交修调码，再延迟一拍释放加热器。校验失败时 safe 与 fault 为高。',
'BtStore':'串入顺序为低温、常温、高温。高温寄存器最靠近输入，移位结束后数据归入对应温区。',
'BtBoot':'从 SPI 读出三组带校验的修调码。valid 表示数据有效，safe 为高时禁止加热。',
'BtOsc':'三级 RC 形成振荡。run 低时停钟并把 rc 充到电源电压。元件尺寸单位为 µm。',
'BtStart':'pgd 由系统供电监控给出。waitn 接片外 330 pF。pgd 撤销时主动复位并放电。'}
def artcell(name,w,h):
    a=cells[name]
    width=max(1120,w)
    n=math.ceil(len(a.ports)/((width-50)//210))
    total=h+70+82*n
    sheet=Page(name,width,total,round(min(.68,1130/width,685/total),3),True)
    sheet.sy=symbol(name)[0]
    sheet.bar('MZM    /    '+a.title+'     ·     '+name,guides.get(name,'并联 PMOS 上拉，串联 NMOS 下拉。尺寸为 W / L，单位 µm。'))
    sheet.portrow(a,h)
    return a,sheet
def inv_draw(name):
    a,z=artcell(name,1160,650)
    z.box(22,130,528,490,'反相器',teal)
    x=290;y=375
    for j,p in enumerate(a.parts):
        yy=y+(-95 if not j else 95)
        z.mosdraw(p,x,yy,True)
    z.wire(x,y-65,x,y);z.wire(x,y,x,y+65);z.tie(x,y,'y','R',130)
    z.box(570,130,560,490,'端口和驱动级',blue)
    for j,line in enumerate(['a     /    数字输入','y     /    反相输出','vp   /    1.8 V 逻辑电源','PMOS    '+str(a.parts[0].w)+' / 0.36 µm','NMOS    '+str(a.parts[1].w)+' / 0.36 µm']):
        z.txt(604,220+70*j,line,14,blue if j<3 else teal)
    z.save()
def nand_draw(name):
    a=cells[name];n=len(a.ins)
    w=max(1200,355*n+100);h=455+160*n
    a,z=artcell(name,w,h)
    z.box(20,126,w-40,h-148,'静态 CMOS    /    '+str(n)+' 个并联上拉支路',teal)
    xx=[int(w/2+(i-(n-1)/2)*330) for i in range(n)]
    for j,x in enumerate(xx):
        p=a.parts[2*j]
        z.mosdraw(p,x,320,True)
        z.wire(x,350,x,400)
    cx=xx[0]
    for x,b in zip(xx,xx[1:]):z.wire(x,400,b,400)
    z.tie(xx[-1],400,'y','R',106)
    for j in range(n):
        q=a.parts[2*j+1];yy=530+155*j
        z.mosdraw(q,cx,yy,True)
        if not j:z.wire(cx,400,cx,yy-30)
        else:z.wire(cx,yy-125,cx,yy-30,q.pins[0],(cx+14,yy-92,45))
    z.txt(cx+321,504,'任一输入为低，输出为高。',14,blue)
    z.txt(cx+321,564,'所有输入为高，下拉支路导通。',14)
    z.save()
def generic(name,cols):
    a=cells[name];g=a.parts;rows=math.ceil(len(g)/cols)
    hs=[]
    for k in range(rows):
        hs.append(max([350]+[symbol(p.kind)[2]+142 if p.kind in cells else 360 for p in g[k*cols:k*cols+cols]]))
    cw=580 if name in ('BtStore','BtBoot','BtMaster','BtBank') else 520
    w=cols*cw+32
    a,z=artcell(name,w,145+sum(hs))
    oy=129
    for i,item in enumerate(g):
        r,j=divmod(i,cols);ox=20+j*cw
        h=hs[r]
        if item.kind in cells:
            k=item.kind
            title=cells[k].title
            if name=='BtByte':title='位 '+str(i)+'    /    '+a.outs[i]
            if name=='BtCounter':title='级 '+str(i)+'    /    q'+str(i)
            if name=='BtStore' and item.kind=='BtBank':title=['低温档  ·  1010','常温档  ·  1100','高温档  ·  1001'][int(item.name[-1])]
        else:title={'RP':'多晶硅电阻','CM':'MIM 电容','N':'复位放电'}[item.kind]
        z.box(ox,oy,cw-16,h-17,f'{i+1:02d}    '+title,teal if r%2==0 else blue)
        x=ox+cw//2-8;y=oy+h//2+6
        if item.kind in cells:z.inst(item.kind,item.name,x,y,item.pins)
        elif item.kind in ('RP','CM'):z.passive(item,x,y)
        else:z.mosdraw(item,x,y+9)
        if j==cols-1:oy+=h
    z.save()
def subcells():
    for l in ('TempSense_Tap','TempMux_Bit'):
        file=l+'.sch'
        assert (PR/file).read_bytes()==(TEMP/'Qucs'/file).read_bytes()
        save(file,(PR/file).read_bytes())
    save('BtExtEE.inc',chip())
    for name in ('BtInv','BtInv4','BtInv20'):inv_draw(name)
    for name in ('BtNd2','BtNd3','BtNd4'):nand_draw(name)
    import cell_views as cv
    cv.latch(artcell);cv.xor(artcell);cv.flip(artcell,symbol)
    cv.boot(artcell,symbol);cv.byte(artcell,symbol);cv.start(artcell,symbol);cv.osc(artcell,symbol)
    for key,col in [('BtDiv',2),('BtCounter',3),('BtTiming',4),('BtTx',4),('BtMaster',3),('BtCheck',4),('BtTag',4),('BtMask',4),('BtBank',2),('BtApprove',3),('BtStore',4)]:
        generic(key,col)
    print('Saved subcircuits in',PROJECT)
if __name__=='__main__':subcells()
