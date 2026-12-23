"""Editable closed-loop sheets for normal startup, corrupt image, PG interruption and data integrity."""
from gui_top import *
from eeprom import setrom
from cells import TAGS
def clamp(z,tag,x,y,net,w,l):
    z.lib('NMOS33',tag,x,y,[micron(w),micron(l)],0,0,'49 -20')
    z.tie(x-30,y,'safe','L',82)
    z.tie(x,y-30,net,'U',61)
    z.wire(x+20,y,x+34,y);z.wire(x+34,y,x+34,y+60);z.wire(x,y+60,x+34,y+60)
    z.wire(x,y+30,x,y+60);z.tie(x,y+60,'0','D',18);z.txt(x+50,y+6,f'{w:g} / {l:g}',10,teal)
def putv(s,n,expr):
    s,m=re.subn(r'(?m)^(  <S4Q_V '+n+r' [^"]+")([^"]*)(" .*)$',lambda g:g[1]+expr+g[3],s)
    assert m==1
    return s
def circuit_case(n):
    if n==LOOP:return Case(mode='loop',temp=70,ratio=.475,ks=(3,3,4),stop='540m',step='100u',seq='long',err='1e-4')
    if n==FAIL:return Case(mode='loop',temp=70,ratio=.475,ks=(3,3,4),image='036325',stop='160m',step='100u',err='1e-4')
    if n==CUT:return Case(mode='loop',temp=70,ratio=.475,ks=(3,3,4),stop='835m',step='100u',seq='reboot',err='1e-4')
    raise KeyError(n)
def loopgui(n):
    c=circuit_case(n);img=c.img()
    s=dr.getsrc('BiasTrim_Track').replace('BiasTrim_Track',n)
    s=re.sub(r'(?m)^  <(?:SPICEINIT INIT|\.CUSTOMSIM RUN|SpiceModel (?:CODE|COLD|ROOM|HIGH)) .*\n','',s)
    s=re.sub(r'(?m)^  <Text 1911 (?:1444|1519|1594|1669) .*\n','',s)
    s=re.sub(r'(?m)^<View=.*$',r'<View=0,0,4600,1960,0.245,0,0>',s)
    s=s.replace('3320 0 #a8bfcc','3320 0 #a8bfcc')
    s=s.replace('三温区与电源补偿',{LOOP:'上电读码与锁定',FAIL:'校验故障与禁止加热',CUT:'完整断电与重启'}[n])
    s=s.replace('常规工作    /    预装三个 4 位字','低、中、高温数据来自片内寄存器')
    s=s.replace('双击 CODE 设置低、中、高温档的三个码值，均为 0 至 15 的整数。','三组控制字经 SPI 读入，校验完成前保持中码 8。')
    s=s.replace('12    温区参数','12    数据来源').replace('标定器、存储器暂在片外。','见右侧 Xboot 的并行输出。')
    s=s.replace('F2    /    增益与瞬态','F2    /    启动与锁定')
    s=s.replace('F2 加测 8 pF 与 5 ms。双击 MODEL 改温度。','TT，70 ℃。双击 MODEL 改温度。')
    s=s.replace('method=gear maxord=2 reltol=1e-4 abstol=1e-11 vntol=1e-6',OPTS.replace('.options ',''))
    z=Page(n)
    z.init(80,1840)
    power=supply(c)
    for key in ['Vdd','VHH','Vflux','Vdrift']:
        expr=next(q.split(' ',3)[3] for q in power.splitlines() if q.startswith(key+' '))
        s=putv(s,'VDD' if key=='Vdd' else key,expr)
    pgood=next(q.split(' ',3)[3] for q in power.splitlines() if q.startswith('Vpgd '))
    z.txt(1828,1452,'数据锁存',14,teal)
    z.txt(1828,1512,'低温    cold0 至 cold3',11)
    z.txt(1828,1568,'常温    norm0 至 norm3',11)
    z.txt(1828,1624,'高温    high0 至 high3',11)
    z.txt(1828,1680,'bit 3 为最高位',11,blue)
    z.txt(3395,16,'13–16    上电加载与联锁',16,teal)
    z.txt(4034,17,{LOOP:'正确帧    /    正常启动',FAIL:'错误帧    /    翻转 1 位',CUT:'掉电 510 ms    /    重新读取'}[n],14,blue)
    z.box(3370,70,1194,860,'13    读控制与 24 位静态寄存器    /    片内',teal)
    z.inst('BtBoot','boot',3678,511)
    z.txt(3965,174,'上电流程',14,blue)
    for j,line in enumerate(['pgd 有效，片内计时开始。','go 拉高，SPI 发送 03h 和 00h。','接收三个字节，每字节高位先到。','计数 40，三组校验同时通过后提交。','计数 41，结束片选并拉高 valid。','safe 为高时，两个放电管导通。','fault 表示读出完成但校验未通过。']):
        z.txt(3965,230+53*j,line,12)
    z.rule(3965,617,545)
    z.txt(3965,651,'本图观察重点',14,purple)
    text={LOOP:['确认高温码由 8 切至 4，然后开始加热。','检查失光复位及来光后的重新捕获。'],FAIL:['高温字节由 24h 变为 25h。','三档输出保持 8，加热器不应导通。'],CUT:['160 ms 撤销供电有效信号，随后断电。','第二次上电从片外重新读取，检查再次锁定。']}[n]
    z.txt(3965,718,text[0],12);z.txt(3965,770,text[1],12)
    z.txt(3965,836,'双击 Xboot 查看内部各级。',12,teal)
    z.box(3370,949,1194,309,'14    供电有效、延时和加热联锁',blue)
    vin(z,'Vpgd','pgd',3472,1116,pgood)
    capacitor(z,'Cdel','waitn',3660,1116,'330 pF')
    vin(z,'Vdig','vdd',3874,1116,'0','vp')
    clamp(z,'MbootH',4110,1116,'ctrl',2,2);clamp(z,'MbootC',4385,1116,'capx',6,1.2)
    z.box(3370,1278,1194,300,'15    片外总线等效负载    /    csb 上拉，so 下拉',purple)
    load(z,3492,1446)
    z.box(3370,1599,1194,310,'16    外部 EEPROM    /    协议模型，仅读出',teal)
    fixture_rom(z,3475,1715,img)
    z.txt(4060,1695,'低温、常温、高温依次写入。',12,blue)
    z.txt(4060,1755,'高四位为校验，低四位为数据。',12)
    z.txt(4060,1815,'片外标定得到的码先编码再写入。',12)
    nets='vdd pgd waitn go csb sck si so ack word done load valid safe fault goodc goodm goodh warm hot los ctrl capx flux phi vh hd ref sense'
    adc=labels(' '.join(pre+str(j) for pre in ('cold','norm','high','pbit') for j in range(4)))
    savevec=labels(nets)+' '+adc+' i(vdig) i(vpgd) i(vdd)'
    cmd=f'''save {savevec}
tran {c.step} {c.stop} 0 {c.step} uic
{echo(n)}
let errdeg=v(phi)*180/3.141592653589793-90
let heatmw=1000*v(vh,hd)*v(vh,hd)/200
let digmw=1e3*v(vdd)*i(vdig)
let coreuw=-1e6*i(vdd)*v(vdd)
write custom#run#.plot {labels(nets)} kcold kmid khot kact errdeg heatmw digmw coreuw
destroy all'''
    z.sim(1410,1818,cmd,['run'])
    for key,body in [('Components',z.c),('Wires',z.lines),('Paintings',z.t)]:s=s.replace('</'+key+'>',emit(body)+'</'+key+'>')
    save(n+'.sch',s)
def plots(n):
    bad=n==FAIL;cut=n==CUT
    sc='0 0.0001 0.0005';near='0.00029 0.00001 0.00036'
    codes='0.0001 0.0001 0.0005';second='0.67130 0.00005 0.67155'
    allx='0 0.1 0.9' if cut else ('0 0.04 0.16' if bad else '0 0.1 0.55')
    endx='0.72 0.02 0.84' if cut else ('0 0.04 0.16' if bad else '0.45 0.02 0.54')
    vy='-0.2 0.4 2.2'
    p=[
    ('01    电源与延时节点',sc,vy,'VDD, wait (V)',['vdd','waitn']),
    ('02    片选与完成信号',near,vy,'CSB, done (V)',['csb','done']),
    ('03    二次上电有效与故障' if cut else '03    数据有效与故障',second if cut else sc,vy,'Valid, fault (V)',['valid','fault']),
    ('04    低温与高温码',codes,'0 2 10','Cold, hot',['_kcold','_khot']),
    ('05    二次上电实际选码' if cut else '05    实际选码',second if cut else codes,'0 2 10','Trim code',['_kact']),
    ('06    输出钳位与控制电压',allx,vy,'Safe, ctrl (V)',['safe','ctrl']),
    ('07    加热功率',allx,'-0.02 0.02 0.1' if bad else '0 10 40','Heater (mW)',['_heatmw']),
    ('08    供电与加载有效' if cut else '08    相对入光与失光信号',allx,vy,'VDD, valid (V)' if cut else 'Light, LOS',['vdd','valid'] if cut else ['flux','los']),
    ('09    失败时的控制电压' if bad else '09    尾段锁定误差',endx,'-0.01 0.01 0.04' if bad else '-1 0.5 1','Ctrl (V)' if bad else 'Error (deg)',['ctrl'] if bad else ['_errdeg'])]
    graph(n,{LOOP:'正确帧    /    上电、扰动与重新锁定',FAIL:'错误帧    /    高温字节第 0 位翻转',CUT:'完整掉电    /    重新读码与锁定'}[n],
          '双曲线图    ·    绿色实线为前者，橙色虚线为后者    /    时间单位为秒',p,
          {LOOP:'70 ℃ 下选择高温码。码值在电源接近零时没有逻辑意义。0.36 至 0.38 s 失光，间隔内仅观察加热器关断。',
          FAIL:'只翻转地址 02h 的一位，未更改校验位。fault 应为高，valid 应为低。全程不判断相位锁定。',
          CUT:'在 0.16 s 撤销 pgd，先关驱动后断电。核心电源保持为零 510 ms，重新上电后从地址 00h 读取，检查末段误差。'}[n])
def allcases():
    for n in [LOOP,FAIL,CUT]:
        loopgui(n);plots(n)
        s=nat.export(n)
        print(n,len(s),s.count('.SUBCKT'),flush=True)
if __name__=='__main__':allcases()
