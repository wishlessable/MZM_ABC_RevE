"""Qucs-S integrated power-on timer. Reuses the original serial protocol and registers."""
from ucase import *
from ictest import IC,addtimer,cells
addtimer(IC)
def waitcell():
    b=cells['IcWait'];z=UPage('IcWait',2430,1490,.382,sub=True)
    z.sy=db.symbol(b.name)[0]
    z.bar('片上计时与欠压复位    /    IcWait','pgd 为高时给片上 MIM 充电，go 上升后关断计时电流。pgd 为低时撤销 go 并主动放电。','TSMC18    /    1.8 V')
    used=[]
    def part(n):
        used.append(n);return next(a for a in b.parts if a.name==n)
    def mos(n,x,y,gate=True,rail=True):
        a=part(n);d,g,s,b_=a.pins;p=a.kind=='P'
        z.lib('PMOS18' if p else 'NMOS18','M'+n,x,y,[micron(a.w),micron(a.l)],int(p),0,'60 -23')
        z.txt(x+60,y+6,f'{a.w:g} / {a.l:g}',10,teal if p else blue)
        if gate:z.tie(x-30,y,g,'L',95)
        if b_==s:
            yy=y+(-55 if p else 55)
            z.wire(x+20,y,x+44,y);z.wire(x+44,y,x+44,yy);z.wire(x,yy,x+44,yy);z.wire(x,y+(-30 if p else 30),x,yy)
            if rail:z.tie(x,yy,b_,'U' if p else 'D',40 if p else 20)
        else:
            assert not p
            z.wire(x+20,y,x+44,y);z.wire(x+44,y,x+44,y+48);z.ground(x+44,y+48)
    def inst(n,x,y):
        a=part(n)
        z.inst(a.kind,a.name,x,y,a.pins)
    z.box(22,129,535,1123,'01    参考支路与电流开关')
    mos('B',259,303,False)
    z.wire(229,303,184,303);z.wire(184,303,184,406);z.wire(184,406,259,406)
    z.wire(259,333,259,406);z.tie(259,406,'bias','R',121)
    r=part('Rset')
    z.lib('Rpoly','Rset',259,514,[micron(r.l),micron(r.w)],0,3,'26 -26')
    z.txt(285,519,f'{r.l:g} / {r.w:g}',10,blue)
    z.wire(259,406,259,484);z.wire(259,544,259,655,'gated',(278,586,58))
    mos('En',259,685);z.wire(259,715,259,843,'foot',(281,771,70))
    mos('Stop',259,873)
    z.txt(56,1036,'MEn 和 MStop 同时导通才开始计时。',12)
    z.txt(56,1100,'gob 变低后切断直流通路。',12,teal)
    z.txt(56,1164,'电阻标 L / W，MOS 标 W / L。',12)
    z.box(578,129,679,1123,'02    电流镜与片上计时电容',blue)
    mos('Out',761,303);mos('Hold',1079,303)
    z.wire(761,333,761,498);z.wire(1079,333,1079,498)
    z.wire(761,498,1079,498,'waitn',(876,463,148))
    p=part('Timer');z.lib('Cmim','Timer',761,739,[micron(p.l),micron(p.w)],0,3,'26 -23')
    z.wire(761,498,761,709);z.tie(761,769,'0','D',107)
    z.txt(787,744,'84 × 84',10,teal)
    mos('dr',1079,739);z.wire(1079,498,1079,709)
    for i,txt in enumerate(['MB 与 MOut 的设计宽度比为 50 ∶ 1。','Timer 在 27 ℃、TT、0.9 V 下约为 13.49 pF。','计时结束后，MHold 维持 waitn 高电平。','复位时 Mdr 直接释放电容电荷。']):
        z.txt(614,960+i*65,txt,12,blue if not i else ink)
    z.box(1278,129,1116,555,'03    信号整形与正反馈',purple)
    inst('st',1568,341);inst('in',2104,341)
    mos('FP',1553,541);z.tie(1553,571,'waitb','D',44)
    mos('FN',2110,541);z.tie(2110,511,'waitb','U',50)
    z.box(1278,705,1116,547,'04    硬件复位优先',orange)
    inst('rn',1568,914);inst('go',2104,914);inst('ip',1568,1140)
    z.txt(1859,1100,'任一路欠压时，pgd 拉低。',12,orange)
    z.txt(1859,1151,'go 先复位，pdown 控制 Mdr 放电。',12)
    z.txt(1859,1203,'恢复时重新完成一轮计时。',12)
    z.portrow(b,1298)
    z.t=[x.replace('端口    /    标号与上层符号一致，vp 为数字电源，衬底接相应电源轨','端口    /    vp 接 1.8 V。waitn 是片上节点，保留为观察端口，无需外接等待电容。尺寸单位 µm。') for x in z.t]
    assert set(used)==set(a.name for a in b.parts) and len(used)==len(b.parts)
    z.save()
    for src,dst,k1,k2 in [('BtMaster','IcMaster','BtStart','IcWait'),('BtBoot','IcBoot','BtMaster','IcMaster')]:
        s=(SNAP/(src+'.sch')).read_text('utf8')
        s=s.replace(src,dst).replace(k1,k2).replace('电源放行与延时','片上计时与复位').replace('供电有效后延时','IcWait 计时后放行')
        save(dst+'.sch',s)
def watch_ic():
    n='IcTimer'
    z=UPage(n,2160,1370,.45)
    z.bar('片上计时与原延时支路对照','同一监测器并联驱动两种计时方案。闭环工程 BiasIC 系列仅采用片上支路。','TSMC18    /    TT 27 ℃')
    v=pw([(0,0),(100,1.8),(1000,1.8),(1020,1.71),(1200,1.71),(1220,1.8)])
    h=pw([(0,0),(100,3.3),(2100,3.3),(2125,2.8),(2300,2.8),(2325,3.3)])
    z.box(21,133,774,876,'01    双路监测器')
    gt.vin(z,'VDD','vdd',153,355,v);gt.vin(z,'VHH','vh',384,355,h)
    gt.vin(z,'Vtim','vdd',624,355,'0','vt')
    z.inst('UvGuard','Guard',408,688,['vdd','vh','oc','oh','pgd'])
    z.txt(59,894,'1.0 ms 核心电压跌落，2.1 ms 加热电压跌落。',13)
    z.txt(59,952,'Vtim 为片上定时支路的零伏电流探针。',12,teal)
    z.box(817,133,1317,406,'02    片上 MIM 与电流镜    /    推荐先看这一路',teal)
    z.inst('IcWait','start',1124,339,['vt','pgd','waitn','go'])
    gt.capacitor(z,'Cload','go',1550,343,'180 fF')
    z.txt(1783,242,'片上 MIM 为 84 × 84 µm。',12,teal)
    z.txt(1783,318,'waitn 只作内部观察。',12)
    z.txt(1783,394,'go 高时关断计时电流。',12)
    z.box(817,560,1317,449,'03    片外电容对照    /    470 pF',purple)
    z.inst('BtStart','ref',1124,781,['vdd','pgd','oldrc','oldgo'])
    gt.capacitor(z,'Cext','oldrc',1550,781,'470 pF')
    gt.capacitor(z,'Cold','oldgo',1850,781,'180 fF')
    z.txt(875,940,'两路 go 负载均用 180 fF 等效。双击 Xstart 和 Xref 可查看晶体管连接。',12,purple)
    z.rule(25,1049,2100);z.init(97,1217);z.spice('MODEL',591,1217,[".lib 'cmn018_assp_v1d3_usage.l' tt_lib",'.temp 27',gt.OPTS])
    nets=gt.labels('vdd vh oc oh pgd waitn go oldrc oldgo')
    z.sim(1097,1187,f'''save {nets} i(vtim)
tran 0.5u 3.4m 0 0.5u uic
let tmuw=1e6*i(vtim)*v(vdd)
write custom#run#.plot {nets} tmuw
destroy all''',['run'])
    z.txt(1374,1175,'F2    /    两次掉压与重新计时',14,teal)
    z.txt(1374,1239,'电源有效后计时。读取由闭环工程中的 IcMaster 接管。',12)
    z.save()
    x='0 0.00065 0.0034';y=VY;a='0 0.00012 0.00072';b='0.00099 0.00012 0.00171'
    gt.graph(n,'计时支路对照    /    片上与片外','绿色实线为片上，橙色虚线为片外    /    时间单位为秒',[
        ('01    积分电压',a,y,'waitn, oldrc (V)',['waitn','oldrc']),
        ('02    首次允许读码',a,y,'go, oldgo (V)',['go','oldgo']),
        ('03    电源有效信号',x,y,'PGD (V)',['pgd']),
        ('04    核心掉压与重新计时',b,y,'waitn, oldrc (V)',['waitn','oldrc']),
        ('05    计时节点电压',x,y,'waitn, oldrc (V)',['waitn','oldrc']),
        ('06    两次复位与放行',x,y,'go, oldgo (V)',['go','oldgo'])],
        '片上计时结束后，MHold 将 waitn 维持在电源电平。两路各自等待，欠压时都立即撤销 go。')
if __name__=='__main__':
    waitcell();watch_ic();qrun('IcTimer')
    for n in ['IcWait','IcMaster','IcBoot']:nat.render(n,'.sch')

