"""Native Qucs-S boot and locked-loop benches. Independent direct-SPICE analysis is in measure.py."""
from draw_boot import *
from eeprom import setrom
import re
FAST='TrimBus'
BOOT='TrimBoot'
LOOP='BiasTrim_Boot'
FAIL='BiasTrim_Bad'
CUT='BiasTrim_Reset'
BANK='TrimCheck'
TOPS=[FAST,LOOP,FAIL,CUT,BANK]
OPTS='.options method=gear maxord=2 reltol=1e-4 abstol=1e-10 vntol=1e-6 trtol=1'
def vin(z,n,net,x,y,value,bottom='0'):
    z.voltage(n,x,y,value);z.tie(x,y-30,net,'U',68);z.tie(x,y+30,bottom,'D',60)
def capacitor(z,n,net,x,y,value):
    z.cap(n,x,y,value);z.tie(x,y-30,net,'U',68);z.tie(x,y+30,'0','D',60)
def load(z,x,y):
    for j,nd in enumerate(['csb','si','sck','so']):capacitor(z,'C'+['cs','si','sk','so'][j],nd,x+160*j,y,'15 pF')
    z.R('Rup',x+640,y,'10 kOhm');z.tie(x+640,y-30,'vdd','U',68);z.tie(x+640,y+30,'csb','D',65)
    z.R('Rdn',x+812,y,'47 kOhm');z.tie(x+812,y-30,'so','U',68);z.tie(x+812,y+30,'0','D',65)
def fixture_rom(z,x,y,im,off=0):
    z.spice('EEPROM',x,y,[".include 'BtExtEE.inc'","Xext vdd csb sck si so ack BtExtEE bc={ec} bm={em} bh={eh} late=24n"])
    z.txt(x+85,y-13,'片外 SPI 存储器    /    读协议模型',13,blue)
    z.spice('IMAGE',x,y+110,[setrom(im).strip()])
    z.txt(x+85,y+93,'00h 至 02h     '+im.hex(' ').upper(),13,purple)
    z.txt(x+85,y+134,'IMAGE 中填三个十进制字节。',11)
def echo(name):
    out=[]
    for src,short in [('cold','kcold'),('norm','kmid'),('high','khot'),('pbit','kact')]:
        if src=='pbit' and name==BOOT:continue
        out.append(f'let {short}=('+'+'.join(f'{2**j}*v({src}{j})' for j in range(4))+')/(v(vdd)+1e-8)')
    return '\n'.join(out)
def labels(x):return ' '.join('v('+v+')' for v in x.split())
def codeplot(root,nets,more,cmd,stop,step):
    keys=labels(nets)
    tokens=(' '+more.strip()) if more.strip() else ''
    return '\n'.join(['save '+keys+(' i(vdig)' if 'i(vdig)' in cmd else ''),f'tran {step} {stop} 0 {step} uic',cmd,'write custom#'+root+'#.plot '+keys+tokens,'destroy all'])
def testbus():
    z=Page(FAST,2060,1260,.48)
    z.bar('MZM    /    上电读取与总线时序','独立运行读控制器，核对片选、03h 指令、00h 地址和回传的三个字节。寄存器负载在本图用电容表示。','01    /    快速检查')
    z.box(20,135,600,813,'01    读控制器    /    片内',teal)
    z.inst('BtMaster','boot',320,493)
    z.txt(45,809,'CS 低有效。时钟空闲为低，上升沿采样。',12)
    z.txt(45,853,'word 在 40 拍后置位，done 在下一拍置位。',12)
    z.txt(45,898,'双击 Xboot 可查看定时、计数和驱动电路。',12,teal)
    z.box(640,135,1394,348,'02    电源、延时电容和数字支路测流',blue)
    vin(z,'Vdd','vdd',750,329,'PWL(0 0 100u 1.8)')
    vin(z,'Vpgd','pgd',972,329,'PWL(0 0 110u 0 110.1u 1.8)')
    capacitor(z,'Cdel','waitn',1182,329,'330 pF')
    vin(z,'Vdig','vdd',1404,329,'0','vp')
    for j,net in enumerate(('ck','cb','go')):capacitor(z,'C'+net,net,1570+j*160,329,'205 fF' if j<2 else '20 fF')
    z.txt(694,447,'1.8 V 在 100 µs 到位。pgd 是外部电源有效信号，延时和串行时钟由晶体管电路产生。',12)
    z.box(640,503,1394,445,'03    片外总线与存储内容    /    指令和地址匹配后才驱动 so',purple)
    load(z,716,711)
    fixture_rom(z,1674,654,pack((7,8,8)))
    z.txt(668,888,'csb 上拉 10 kΩ，so 下拉 47 kΩ。每根线总负载按 15 pF 建模，含封装和板级等效电容。',12,blue)
    z.txt(1700,887,'低 / 中 / 高温码    7 / 8 / 8',11,teal)
    z.rule(20,982,2007)
    z.txt(24,1010,'仿真设置    /    TT，27 ℃    ·    默认显示时间单位为秒',14,blue)
    z.init(82,1132)
    z.spice('MODEL',562,1132,[".lib 'cmn018_assp_v1d3_usage.l' tt_lib",'.temp 27',OPTS])
    code=codeplot('bus','vdd pgd waitn go csb sck si so ack word done rc','digmw','let digmw=1e3*v(vdd)*i(vdig)','1m','5u')
    z.sim(952,1103,code,['bus'])
    z.txt(1207,1118,'F2    /    读取一次并自动停钟',14,teal)
    z.txt(1207,1172,'看完回传数据后，请打开 BiasTrim_Boot 检查完整闭环。',12)
    z.save()
def graph(n,title,subtitle,plots,note,base='run'):
    rows=math.ceil(len(plots)/3)
    z=Page(n,1730,128+rows*362,.54 if rows==3 else .61,dpl=True)
    z.txt(24,6,title,19)
    z.txt(869,15,subtitle,12,teal)
    z.rule(18,53,1680)
    for i,(label,xr,yr,unit,ls) in enumerate(plots):
        x=28+i%3*566;y=80+i//3*362
        z.txt(x,y,label,14,teal if i%3==0 else blue)
        lines=[]
        for j,q in enumerate(ls):
            if isinstance(q,tuple):q,color=q
            else:color=[teal,orange,blue][j]
            if not q.startswith('_'):q=f'v({q})'
            else:q=q[1:]
            lines.append((base+'.tran.'+q,color,1 if j==1 else 0))
        z.chart(x+85,y+262,412,204,xr,yr,'Time (s)',unit,lines)
    z.txt(26,72+rows*362,note,12)
    z.save()
def busplots():
    yr='-0.2 0.4 2.2';pwr='0 0.0001 0.0005'
    tx='0.000308 0.000004 0.000328';rx='0.000326 0.000005 0.000356'
    graph(FAST,'SPI    /    读三个温区的修调字节','双曲线图    ·    绿色实线为前者，橙色虚线为后者    /    时间单位为秒',[
        ('01    核心电源与延时节点',pwr,yr,'VDD, wait (V)',['vdd','waitn']),
        ('02    片选与读取完成','0.0003 0.00001 0.00036',yr,'CSB, done (V)',['csb','done']),
        ('03    内部时钟电容电压','0.000309 0.000001 0.000315',yr,'RC (V)',['rc']),
        ('04    命令和地址    /    时钟',tx,yr,'SCK (V)',['sck']),
        ('05    指令 03h 与地址 00h',tx,yr,'SI (V)',['si']),
        ('06    串行数据输出与应答',rx,yr,'SO, ACK (V)',['so','ack'])],
        '指令阶段只有第 7、8 拍为高。ack 是外部模型的读输出使能，图 06 的橙线高电平为 1。更改温度或电源后可自行调整时轴。','bus')
if __name__=='__main__':
    subcells();testbus();busplots()
    src=nat.export(FAST);print(src[-1060:]);nat.render(FAST,'.sch')

