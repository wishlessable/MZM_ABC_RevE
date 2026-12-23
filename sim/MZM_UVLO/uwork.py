"""Native Qucs-S power and fault benches. All PG waveforms are produced by UvGuard."""
from uview import *
WATCH='UvWatch'; SLOPE='UvSlope'; SLOW='UvWait'
SCREENS=[WATCH,SLOPE,SLOW]
TITLE={WATCH:'双路欠压与复位',SLOPE:'双向扫描与迟滞',SLOW:'慢上电与读码等待'}
NOTE={WATCH:'0.8 ms 核心降到 1.71 V。1.8 ms 加热支路降至 2.80 V。每次恢复后重新等待。',SLOPE:'分开扫描核心电源与加热电源。用 oc、oh 的交越点读取动态门限。',SLOW:'FF，70 ℃。核心电源用 1 ms 升到 1.89 V。两个延时支路均使用标称电容的 80%。'}
def bench_src(n):
    if n==WATCH:
        v=[(0,0),(100,1.8),(800,1.8),(820,1.71),(960,1.71),(980,1.8)]
        h=[(0,0),(100,3.3),(1800,3.3),(1825,2.8),(1960,2.8),(1985,3.3)]
        start='2.7m';step='.5u'
    if n==SLOPE:
        v=[(0,0),(100,1.65),(200,1.65),(1700,1.80),(2200,1.8),(3700,1.65),(3800,1.65),(3900,1.8)]
        h=[(0,0),(100,3.3),(4400,3.3),(6400,2.8),(6600,2.8),(8600,3.3)]
        start='9m';step='1u'
    if n==SLOW:
        v=[(0,0),(1000,1.89)];h=[(0,0),(1000,3.3)]
        start='1.42m';step='.8u'
    return pw(v),pw(h),start,step
def railbench(n):
    old=n==SLOW
    dd,hh,stop,step=bench_src(n)
    z=UPage(n,2130,1380,.45);z.bar(TITLE[n],NOTE[n],'TSMC18    /    MZM ABC')
    z.box(22,132,612,480,'01    电源与零伏电流探针')
    for name,net,x,expr,y,other in [('VDD','vdd',129,dd,271,'0'),('VHH','vh',413,hh,271,'0'),('Vuvc','vdd',129,'0',490,'vmon'),('Vuvh','vh',413,'0',490,'hmon')]:
        gt.vin(z,name,net,x,y,expr,other)
    z.txt(218,259,'核心',12,teal);z.txt(500,259,'加热',12,orange)
    z.txt(218,460,'检测支路',11,teal);z.txt(499,460,'检测支路',11,orange)
    z.box(654,132,674,480,'02    片上双路监测与复位',blue)
    z.inst('UvGuard','Guard',987,348,['vmon','hmon','oc','oh','pgd'])
    z.txt(693,515,'oc 为核心判断，oh 为加热电源判断。',12,blue)
    z.txt(693,558,'pgd 为高才启动等待。双击 XGuard 看内部电路。',12)
    z.box(1349,132,755,480,'03    读码等待与等效输出负载',purple)
    z.inst('BtStart','Start',1621,348,['vdd','pgd','waitn','go'])
    gt.capacitor(z,'Cdel','waitn',1952,276,'376 pF' if old else '470 pF')
    gt.capacitor(z,'Cl','go',1952,503,'180 fF')
    z.txt(1374,515,'waitn 接片外延时电容。',12,purple)
    z.txt(1374,557,'go 送入 BtMaster 时钟控制。',12)
    z.box(23,636,2082,381,'04    '+('原延时支路对照    /    330 pF 取负偏差' if old else '波形阅读顺序'),teal)
    if old:
        z.inst('BtStart','Old',332,835,['vdd','pgd','oldrc','oldgo'])
        gt.capacitor(z,'Cold','oldrc',770,826,'264 pF');gt.capacitor(z,'ColdL','oldgo',1014,826,'180 fF')
        for i,line in enumerate(['两支路共用同一个 pgd。','橙色虚线是 264 pF 旧支路，绿色实线是 376 pF 新支路。','观察 go 时刻减去 1 ms，保守代替最早发出片选的时间。','该图只比较等待，SPI 引脚见 BiasUV 组的 Start 图。']):z.txt(1250,737+63*i,line,13,blue if not i else ink)
    else:
        for j,(lead,a,b,c) in enumerate([('01    比较器','两路分别判定并保留迟滞。','核心先过门限或加热电源先过门限均可。','看 oc、oh 与两路电源。'),('02    复位','两路通过后，片上延时支路产生 pgd。','任一路掉压，pgd 拉低并主动放电。','看 pgd、waitn、go。'),('03    加载','go 只允许开始 SPI 读码。','读码、校验、关断和光学锁定看闭环图。','可打开 BiasUV 组的 Start 图。')]):
            x=68+j*685
            z.txt(x,722,lead,15,[teal,blue,purple][j])
            for i,line in enumerate([a,b,c]):z.txt(x,788+i*60,line,13,ink if i<2 else [teal,blue,purple][j])
    z.rule(24,1056,2080);z.txt(26,1087,'F2    /    瞬态仿真    ·    横轴单位为秒',14,teal)
    z.init(115,1231);z.spice('MODEL',546,1231,[".lib 'cmn018_assp_v1d3_usage.l' "+('ff' if old else 'tt')+'_lib','.temp '+('70' if old else '27'),gt.OPTS])
    nets=gt.labels('vdd vh oc oh pgd waitn go'+(' oldrc oldgo' if old else ''))
    cmd=f'''save {nets} i(vuvc) i(vuvh)
tran {step} {stop} 0 {step} uic
let monuw=1e6*(v(vdd)*i(vuvc)+v(vh)*i(vuvh))
write custom#run#.plot {nets} monuw
destroy all'''
    z.sim(1020,1201,cmd,['run']);z.txt(1336,1202,'本页只接负载。完整读码与关断见 BiasUV 系列。',13,blue)
    z.save()
VY='-0.2 0.4 2.2';VH='-0.4 0.8 3.6';VX='1.68 0.04 1.84'
def dplot(n):
    y=VY;h=VH
    if n==WATCH:
        tt='0 0.0005 0.0027';d='0.00079 0.00005 0.00104';f='0.00178 0.00006 0.00208'
        p=[('01    核心电源与判断',d,y,'VDD, oc (V)',['vdd','oc']),
           ('02    加热电源与判断',f,h,'VH, oh (V)',['vh','oh']),
           ('03    两路通过才放行',tt,y,'PGD (V)',['pgd']),
           ('04    每次恢复后重新充电',tt,y,'waitn (V)',['waitn']),
           ('05    延时放行与快速复位',tt,y,'PGD, go (V)',['pgd','go']),
           ('06    监测支路功耗（含瞬态）',tt,'0 100 600','Power (uW)',['_monuw'])]
    if n==SLOPE:
        a='0 0.0007 0.0042';b='0.004 0.001 0.009';t='0 0.002 0.009'
        p=[('01    核心电源上扫与回扫','0.0001 0.0007 0.0042','1.63 0.04 1.83','VDD (V)',['vdd']),
           ('02    核心比较结果',a,y,'oc (V)',['oc']),
           ('03    放行与复位',t,y,'PGD (V)',['pgd']),
           ('04    加热电源下扫与回扫',b,'2.7 0.15 3.45','VH (V)',['vh']),
           ('05    加热电源比较结果',b,y,'oh (V)',['oh']),
           ('06    加载器启动信号',t,y,'go (V)',['go'])]
    if n==SLOW:
        a='0 0.00025 0.00145';b='0.00092 0.00006 0.00128'
        p=[('01    1 ms 慢上电',a,y,'VDD, PGD (V)',['vdd','pgd']),
           ('02    核心比较器与放行',b,y,'oc, PGD (V)',['oc','pgd']),
           ('03    等待电容电压',b,y,'New, old (V)',['waitn','oldrc']),
           ('04    原 330 pF 取 264 pF',b,y,'oldgo (V)',[('oldgo',orange)]),
           ('05    新 470 pF 取 376 pF',b,y,'go (V)',['go']),
           ('06    两路开始读码的允许时刻',b,y,'New, old (V)',['go','oldgo'])]
    gt.graph(n,TITLE[n],'绿色实线为前者，橙色虚线为后者    /    时间单位为秒',p,NOTE[n])
def qrun(n,run=True,printpng=True):
    if run:
        d=sn.run_export(n)
        print(n,'dataset',len(d),len(d['run.time']),d['run.time'][-1],flush=True)
    else:nat.export(n)
    if printpng:
        nat.render(n,'.sch')
        if run:nat.render(n,'.dpl')
if __name__=='__main__':
    makecells()
    for n in SCREENS if not sys.argv[1:] else sys.argv[1:]:
        railbench(n);dplot(n);qrun(n)

