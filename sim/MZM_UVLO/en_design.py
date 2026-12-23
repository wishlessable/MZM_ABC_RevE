"""Optional same-domain ready input. Preserve all five D top-level drawings.
No assumption that such a signal is present on actual flight hardware.
"""
from d_project import *
from uview import db,gt,UPage,sub_shape,ink,blue,teal,orange,purple
from qsim import Capture
CELL='UvPermitD';CMP='IcPermitD';SYS='BiasIC_EN'
PINS=[(-130,-40,'vd'),(-130,0,'pgd'),(-130,40,'ready'),(130,0,'arm')]
def cell():
    z=UPage(CELL,1860,903,.50,sub=True)
    z.sy=sub_shape(CELL,PINS[:3],PINS[3:],200,180,purple)
    z.bar('片上供电就绪门    /    UvPermitD','只有片上监测通过且上游给出 ready 时，才允许定时电容充电。任一输入撤销，计时器复位。','可选    /    VDD 域')
    z.box(22,138,510,510,'01    就绪输入下拉',orange)
    z.resistor('Rpd',226,354,2400,2.5,True)
    z.tie(226,324,'ready','U',82);z.tie(226,384,'0','D',79)
    z.txt(45,520,'ready 为推挽信号，高电平与 VDD 同域。',12,orange)
    z.txt(45,574,'下拉用于静态缺省。禁止直接接入 3.3 V。',12)
    z.box(554,138,630,510,'02    双输入与非门',blue)
    z.inst('BtNd2','Pair',869,350,['vd','pgd','ready','holdb'])
    z.txt(586,520,'pgd 来自 UvGuardD。ready 由上游电源时序电路产生。',12,blue)
    z.txt(586,574,'双击 XPair 查看两只并联 PMOS 和两只串联 NMOS。',12)
    z.box(1206,138,631,510,'03    恢复极性，驱动定时器',teal)
    z.inst('BtInv4','Arm',1522,350,['vd','holdb','arm'])
    z.txt(1233,520,'arm 接 IcWaitD 的 pgd 输入。',12,teal)
    z.txt(1233,574,'输入需主动拉低。高阻释放的时序受外部电容影响。',12)
    z.rule(20,694,1820)
    z.txt(32,714,'沿用 BtNd2、BtInv4。Rpd 为高阻多晶硅，标注 L / W，单位 µm。图中没有焊盘、ESD、跨电压域转换或外部就绪发生器。',12,blue)
    for i,p in enumerate(PINS):z.port(i+1,100+460*i,833,p[-1])
    return z.dump()
def inst(z,kind,name,x,y,nets):
    src=cell() if kind==CELL else (SD/(kind+'.sch')).read_text('utf8')
    p=re.findall(r'<\.PortSym (-?\d+) (-?\d+) (\d+) \d+>',src)
    assert len(p)==len(nets)and [int(m[2])for m in p]==list(range(1,1+len(p)))
    z.c.append(f'<Sub X{name} 1 {x} {y} -90 94 0 0 "{kind}.sch" 0>')
    for (a,b,_),net in zip(p,nets):
        a,b=int(a),int(b);z.tie(x+a,y+b,net,'L' if a<0 else 'R',95)
def en_signals(t):
    assert t>=3000
    v=[(0,0),(100,1.80),(1600,1.80),(1700,1.89),(t,1.89),(t+.100,0)]
    h=[(0,0),(100,3.30)]
    r=[(0,0),(1710,0),(1710.010,1.89),(t-.5,1.89),(t-.49,0)]
    return pw(v),pw(h),pw(r)
def screen(en=True):
    # power sequencer drives ready directly, its current is reported separately
    s=(SD/'BiasIC_Drive.sch').read_text('utf8')
    n=SYS
    v,h,r=en_signals(110000)
    for a,b in [('BiasIC_Drive',n),('方案 D 双路欠压与恢复','D 版与外部就绪信号'),('13–19    方案 D 片上电源管理','13–20    D 版与就绪接口'),
       ('<3428 271 3528 271 "pgd"','<3428 271 3528 271 "arm"'),('下方 UvGuardD 产生 pgd，启动计时。','pgd 与 ready 同时有效才启动计时。'),
       ('"pgd 来自"','"arm 来自"'),('"下方 18"','"下方 20"'),('"UvGuardD"','"UvPermitD"'),
       ('160 ms 核心电源降至 1.71 V。','1.80 V 平台持续 1.50 ms。'),('320 ms 加热电源再降至 2.80 V。','110 ms 前 500 ns 撤销 ready。'),
       ('电源 100 µs 斜升。flux 为相对入光，drift 单位为 rad。','分段升压。flux 为相对入光，drift 单位为 rad。'),
       ('"1.8 V"','"VDD"'),('tran 12u 480m 0 12u uic','tran 12u 111m 0 12u uic'),
       ('save v(vdd) ','save v(vdd) v(ready) v(arm) i(vrdy) '),('write custom#run#.plot v(vdd) ','write custom#run#.plot v(vdd) v(ready) v(arm) rdyuw '),
       ('let monuw=sm18uw+sm33uw','let rdyuw=-1e6*v(ready)*i(vrdy)\\nlet monuw=sm18uw+sm33uw'),
       ('<View=0,0,3370,1950,0.30','<View=0,0,4490,3030,0.215')]:
        assert a in s,a
        s=s.replace(a,b)
    for part,val in [('VDD',v),('VHH',h)]:
        line=next(a for a in s.splitlines()if '<S4Q_V '+part+' 'in a)
        s=s.replace(line,re.sub(r'PWL\(.+?\)',val,line))
    src=next(v for v in (PD/'BiasIC_Drive_export.cir').read_text('utf8').splitlines()if v.startswith('Vlocalmesh '))
    times=mark([(1709.998,1710.035,.00025),(2010,2250,.1),(2095,2167,.005),
         (109999.49,109999.61,.0002),(109999.985,110000.13,.0002)])
    assert src in s;s=s.replace(src,times)
    z=UPage('temp',4490,3030,.215)
    z.box(23,2526,4395,438,'20    可选时序接口    /    在电源监测与等待电路之间加入就绪判断',purple)
    gt.vin(z,'Vrdy','ready',193,2730,r)
    inst(z,CELL,'Permit',913,2730,['vmon','pgd','ready','arm'])
    z.txt(363,2668,'同域推挽信号',14,purple)
    z.txt(363,2741,'上电时为低',13)
    z.txt(363,2814,'高电平 1.89 V',13)
    for x,title,items,col in [
       (1338,'分段升压',['100 µs 先升到 1.80 V，在此保持 1.50 ms。','1.70 ms 升至 1.89 V，1.71 ms 才拉高 ready。','即使 pgd 提前拉高，arm 也必须等到这一刻。'],teal),
       (2333,'重新计时',['arm 与 IcBootD 的 pgd 端相连，使用一组 9 只 MIM。','从 arm 升高到 go 放行仍需经过 IcWaitD。','监测功耗包含门电路。就绪源的功耗见 rdyuw。'],blue),
       (3350,'预告掉电',['110 ms 开始 VDD 在 100 ns 内降到零。','ready 在掉电前 500 ns 开始拉低，下降用时 10 ns。','此时序依赖上游电源管理电路，图中用 Vrdy 模拟。'],orange)]:
        z.txt(x,2620,title,16,col)
        for j,a in enumerate(items):z.txt(x,2691+j*70,a,14)
    for part,items in [('Components',z.c),('Wires',z.lines),('Paintings',z.t)]:
        close='</'+part+'>'
        assert s.count(close)==1
        s=s.replace(close,''.join('  '+r+'\n'for r in items)+close)
    return s
def display(n,title,desc,items,note):
    z=db.Page(n,1730,128+3*362,.54,dpl=True)
    z.txt(24,6,title,19)
    z.txt(791,14,desc,12,teal)
    z.rule(18,53,1680)
    for i,(label,xr,yr,unit,ls)in enumerate(items):
        x=28+i%3*566;y=80+i//3*362
        z.txt(x,y,label,14,teal if i%3==0 else blue)
        zoom=(n==SYS and i>=6)
        curves=[(('detail.' if zoom else 'run.tran.')+nm,c,j)for j,(nm,c)in enumerate(zip(ls,(teal,orange)))]
        z.chart(x+85,y+262,412,204,xr,yr,'Time from warning (ns)' if zoom else 'Time (s)',unit,curves)
    z.txt(26,1158,note,12,ink)
    return z.dump()
def full_display():
    wide='0 0.02 0.12';logic='-0.2 0.4 2.2';boot='0 0.0004 0.0024';off='-20 20 120'
    return display(SYS,'D 版    /    分段升压与提前关断','绿色实线为前者，橙色虚线为后者    ·    TT 70 ℃',[
        ('01    两段升压与外部就绪',boot,logic,'VDD, ready (V)',['v(vdd)','v(ready)']),
        ('02    片上检测与最终许可',boot,logic,'pgd, arm (V)',['v(pgd)','v(arm)']),
        ('03    片上计时电压与读码许可','0.0016 0.0001 0.0022',logic,'waitn, go (V)',['v(waitn)','v(go)']),
        ('04    片选与校验结果','0.00205 0.00003 0.00223',logic,'csb, valid (V)',['v(csb)','v(valid)']),
        ('05    进入正交点附近','0.075 0.005 0.11','-3 0.75 1.5','Error (deg)',['errdeg']),
        ('06    加热与关断',wide,'-2 6 34','Heat (mW)',['heatmw']),
        ('07    上游撤销就绪与读码复位',off,logic,'ready, go (V)',['v(ready)','v(go)']),
        ('08    数据失效与独立关断',off,'-0.4 0.8 4.4','valid, brake (V)',['v(valid)','v(brake)']),
        ('09    预告掉电时的加热功率',off,'-2 6 34','Heat (mW)',['heatmw'])],
        '110 ms 时核心掉电。Vrdy 在掉电前 500 ns 拉低。第 7 至 9 图从告警起点计时，单位为 ns。假定上游能主动提供同电压域就绪信号。')
if __name__=='__main__':
    if 'draft'in sys.argv:
        for n,s in [(CELL,cell()),(SYS,screen())]:
            print(n,len(s),s.count('Vrdy'),s.count('XPermit'))
        print(len(full_display()))

def pair_sources():
    v,h,r=en_signals(4000)
    return v,h,r.replace('3999.5u 1.89','2950u 1.89 2950.01u 0 2956u 0 2956.01u 1.89 3999.5u 1.89')
def paired():
    v,h,r=pair_sources()
    assert '2950.01u'in r
    z=UPage(CMP,2460,1555,.39)
    z.bar('D 版    /    电源平台与上游就绪','两套监测器和计时电容相同。上路独立判断两路供电，下路还要求上游 ready。两路 go 各接 180 fF。','TT    /    70 ℃')
    z.box(24,132,567,1080,'01    分段电源与就绪信号',blue)
    for name,net,x,y,exp in [('VDD','vdd',154,349,v),('VHH','vh',415,349,h),('Vrdy','ready',154,667,r)]:
        gt.vin(z,name,net,x,y,exp)
    z.txt(59,484,'VDD 先停在 1.80 V，VH 保持 3.30 V。',13,blue)
    for i,line in enumerate(['1.70 ms 升至 1.89 V。','1.71 ms 拉高 ready。','2.95 ms 撤销 6 µs。','4 ms 前再次撤销。']):
        z.txt(260,570+i*58,line,12,blue if i%2 else ink)
    for i,line in enumerate(['第 1 次放行比较两种启动条件。','第 2 次放行检查计时电容是否重新充电。','第 2 次关断提前核心电源起跌 500 ns。','ready 为同域推挽激励，边沿用时 10 ns。','本图未接 SPI 主控和加热器。']):
        z.txt(62,861+i*59,line,13,orange if i==4 else ink)
    z.box(614,132,1818,487,'02    D 版    /    自主监测与定时',teal)
    inst(z,'UvGuardD','Sense1',902,355,['vdd','vh','oc1','oh1','pg1'])
    inst(z,'IcWaitD','Wait1',1908,355,['vdd','pg1','ct1','go1'])
    gt.capacitor(z,'Cl1','go1',2286,360,'180 fF')
    z.txt(1226,278,'pg1 直接启动 IcWaitD。',13,teal)
    z.txt(1226,350,'1.80 V 已在工作窗口内。',13)
    z.txt(1226,422,'即使 ready 为低也能放行。',13)
    z.txt(666,539,'观察 go1 是否在 1.80 V 平台期间已经拉高，以及它对外部 ready 变化的反应。',13,teal)
    z.box(614,642,1818,570,'03    D 版    /    在计时器前增加就绪门',purple)
    inst(z,'UvGuardD','Sense2',902,879,['vdd','vh','oc2','oh2','pg2'])
    inst(z,CELL,'Permit',1412,879,['vdd','pg2','ready','arm'])
    inst(z,'IcWaitD','Wait2',1908,879,['vdd','arm','ct2','go2'])
    gt.capacitor(z,'Cl2','go2',2286,883,'180 fF')
    z.txt(667,1074,'双击 XPermit 查看下拉和六只逻辑管。arm 只有在 pg2 与 ready 都通过时才拉高。',13,purple)
    z.txt(667,1141,'上游主动拉低 ready 后，ct2 放电。重新拉高后须再等一轮计时，不能沿用上次的 go2。',13)
    z.rule(21,1270,2400)
    template=(SD/'IcRampD.sch').read_text('utf8')
    init=next(a.strip()for a in template.splitlines()if '<SPICEINIT INIT'in a)
    z.c.append(init.replace('97 1217','115 1406'))
    mesh=mark([(1709.99,1710.04,.0005),(2949.998,2950.08,.00025),(2955.998,2956.05,.0005),(3999.498,3999.59,.00025),(3999.997,4000.11,.0005)])
    z.c.append(f'<SpiceModel MODEL 1 738 1406 -34 21 0 0 ".lib \'cmn018_assp_v1d3_usage.l\' tt_lib" 0 ".temp 70" 0 ".options method=gear maxord=2 reltol=1e-4 abstol=1e-11 vntol=1e-6 trtol=1 itl4=150 chgtol=2e-15" 0 "{mesh}" 0 "" 0>')
    vv=gt.labels('vdd vh ready oc1 oh1 pg1 ct1 go1 oc2 oh2 pg2 arm ct2 go2')
    cmd=f'save {vv} i(vrdy)\\ntran 1u 4.01m 0 1u uic\\nlet rdyuw=-1e6*v(ready)*i(vrdy)\\nwrite custom#run#.plot {vv} rdyuw\\ndestroy all'
    z.c.append(f'<.CUSTOMSIM RUN 1 1472 1376 0 46 0 0 "{cmd}" 0 "" 0 "custom#run#.plot" 0>')
    z.txt(222,1383,'模型与工程路径',14,blue)
    z.txt(843,1383,'工艺角、温度与局部时间点',14,blue)
    z.txt(1702,1383,'对照上电、再计时与提前复位',14,teal)
    return z.dump()
def clock_display():
    wide='0 0.0007 0.0042';logic='-0.2 0.4 2.2';boot='0 0.0004 0.0024';restart='0.0029 0.0001 0.0035'
    return display(CMP,'电源平台与上游就绪    /    启动对照','上路自主启动，下路增加就绪门    ·    绿色实线为前者，橙色虚线为后者',[
        ('01    分段升压与上游就绪',boot,logic,'VDD, ready (V)',['v(vdd)','v(ready)']),
        ('02    片上放行与门控放行',boot,logic,'pg2, arm (V)',['v(pg2)','v(arm)']),
        ('03    两条路径的首次读码许可',boot,logic,'go1, go2 (V)',['v(go1)','v(go2)']),
        ('04    上游短时撤销就绪','0.002948 0.000002 0.00296',logic,'ready, arm (V)',['v(ready)','v(arm)']),
        ('05    计时电容重新充电',restart,logic,'ct1, ct2 (V)',['v(ct1)','v(ct2)']),
        ('06    等待结束后重新放行',restart,logic,'go1, go2 (V)',['v(go1)','v(go2)']),
        ('07    两条路径的全程对照',wide,logic,'go1, go2 (V)',['v(go1)','v(go2)']),
        ('08    VDD 与提前撤销的就绪信号','0.003999 0.0000005 0.004001',logic,'VDD, ready (V)',['v(vdd)','v(ready)']),
        ('09    撤销读码许可的先后顺序','0.003999 0.0000005 0.004001',logic,'go1, go2 (V)',['v(go1)','v(go2)'])],
        '1.70 ms 后核心升稳。2.95 ms 就绪信号下降，6 µs 后重新拉高。4 ms 前 500 ns 预告掉电，电源在 100 ns 内降至零。')

DRAFT=D/'diagnostics'/'permit_draft'
def draw_trial(stand=False):
    stage=DRAFT/'PreviewEN_prj';stage.mkdir(parents=True,exist_ok=True)
    for p in SD.iterdir():
        if p.suffix=='.sch' or p.name=='BtExtEE.inc':
            target=stage/p.name
            if not target.exists():target.write_bytes(p.read_bytes())
    config(DRAFT,stage)
    contents={CELL+'.sch':cell(),SYS+'.sch':screen(),SYS+'.dpl':full_display()}
    if stand:contents.update({CMP+'.sch':paired(),CMP+'.dpl':clock_display()})
    for dest,x in contents.items():
        (stage/dest).write_text(x,'utf8')
    for n in ([CMP]if stand else [SYS,CELL]):
        s=nat.export(n) if n!=CELL else ''
        print(n,len(s),flush=True)
        for line in s.splitlines():
            if any(u in line.lower()for u in [' permit','xpermit','xrpd','xpair','xarm',' vrdy','vrdy ','arm ','uvpermit','.ends uvpermitd']):
                print(line[:130],flush=True)
        nat.render(n,'.sch')
if __name__=='__main__'and 'draw'in sys.argv:draw_trial('pair'in sys.argv)

