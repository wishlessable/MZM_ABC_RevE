"""Qucs-S complete bias loops with the two real supply inputs. Use the archived base sheet."""
from uwork import *
CONFIG={
 'start':('BiasUV_Start','正常上电与自主读码','两路同时上电，片内生成 pgd。','校验完成后由码 8 切至高温码 4。'),
 'core':('BiasUV_Core','核心欠压与恢复','160 ms 核心电源降至 1.71 V。','162 ms 起恢复，检查重新加载和锁定。'),
 'heat':('BiasUV_Heat','加热电源欠压与恢复','160 ms 加热电源降至 2.80 V。','核心电源保持，检查两次完整读码。'),
 'reboot':('BiasUV_Reset','核心先掉电与冷重启','161 ms 核心先关断，加热电源晚 0.5 ms。','核心断电 510 ms，恢复后重新读码。'),
 'interrupt':('BiasUV_Abort','读取过程中欠压','读码期间将核心电源降到 1.71 V。','未完成的帧不可放行。恢复后读完整帧。'),
 'bad':('BiasUV_Bad','错误数据与禁止加热','高温字节 24h 改为 25h。','校验报错后，独立关断支路应持续有效。'),
 'hotfast':('BiasUV_Hot','核心快速断电','160 ms 核心用 100 ns 降到零。','加热电源保持，观察独立钳位。'),
 'standby':('BiasUV_Low','欠压不启动','核心电源只上升到 1.71 V。','应无片选动作，保持关断。')}
def loop_top(key):
    n,title,line1,line2=CONFIG[key]
    c=setup(key)
    name='BiasTrim_Boot'
    s=(B/'Qucs'/(name+'.sch')).read_text('utf8').replace(name,n).replace('MZM_ABC_Boot_prj','MZM_ABC_UVLO_prj')
    s=re.sub('(?m)^  <(?:S4Q_V Vpgd |GND \\* 1 3472 |3472 (?:1018|1146) |\\.CUSTOMSIM RUN ).*\\n','',s)
    assert 'Vpgd' not in s and '3472 ' not in s
    s=re.sub('(?m)^  <Text 3965 (718|770) .*\\n','',s)
    s=re.sub('(?m)^<View=.*$', '<View=0,0,4600,2590,0.223,0,0>',s)
    s=s.replace('330 pF','470 pF').replace('上电读码与锁定',title).replace('正确帧    /    正常启动',title)
    s=s.replace('pgd 有效，片内计时开始。','下方 UvGuard 产生 pgd，启动计时。')
    s=s.replace('14    供电有效、延时和加热联锁','14    读码等待和核心侧加热关断')
    s=s.replace('13–16    上电加载与联锁','13–19    上电与欠压管理')
    if key=='heat':
        assert gt.OPTS in s
        s=s.replace(gt.OPTS,gt.OPTS.replace('reltol=1e-4','reltol='+c.err)+' itl4=100 chgtol=2e-14')
    src=sources(key,c)
    for k in ['VDD','VHH','Vflux','Vdrift']:s=gc.putv(s,k,src[k.lower()])
    if c.image:
        s=s.replace('.param ec=3 em=99 eh=36',gt.setrom(c.img()).strip()).replace('03 63 24',c.img().hex(' ').upper())
    z=UPage(n)
    z.txt(3965,718,line1,12);z.txt(3965,770,line2,12)
    z.txt(3402,1052,'pgd 来自',11,blue);z.txt(3402,1097,'下方 18',12,blue);z.txt(3402,1140,'UvGuard',12,blue)
    y=1960
    z.box(20,y,1010,566,'17    监测支路取电    /    两个零伏探针',blue)
    gt.vin(z,'Vuvc','vdd',164,2224,'0','vmon')
    gt.vin(z,'Vuvh','vh',434,2224,'0','hmon')
    for i,line in enumerate(['VDD 接核心电源。','VHH 接加热电源。','Vuvc 测核心监测支路。','Vuvh 含独立关断支路。']):
        z.txt(639,2080+i*82,line,14,blue if i<2 else ink)
    z.txt(62,2434,'两只探针都为 0 V，供电波形由上方 VDD、VHH 设置。',14,blue)
    z.box(1051,y,1784,566,'18    片上电源监测与欠压复位    /    UvGuard',teal)
    z.inst('UvGuard','Guard',1456,2210,['vmon','hmon','oc','oh','pgd'])
    for i,line in enumerate(['oc 监测核心电源，oh 监测加热电源。','两路均为高并通过片上延时后，pgd 才拉高。','BtStart 通过片外 470 pF 等待，随后发出 go。','任一路欠压都会撤销 pgd，再次放行需重新读码。','双击 XGuard 查看取样支路、两个比较器及延时逻辑。']):
        z.txt(1869,2080+76*i,line,14,teal if i in (0,4) else ink)
    z.txt(1100,2434,'供电有效、数据有效与相位锁定是三个不同的时刻。',14,teal)
    z.box(2855,y,1709,566,'19    加热电源独立关断    /    UvBrake',orange)
    z.inst('UvBrake','Brake',3232,2210,['hmon','valid','ctrl','capx','brake'])
    for i,line in enumerate(['核心先掉电时，由加热电源上拉 brake。','brake 高时钳位 ctrl 和 capx。','valid 为高才解除钳位，失光保护仍独立工作。',line1,line2]):
        z.txt(3607,2078+76*i,line,14,orange if i>=3 else ink)
    z.txt(2908,2434,'XBrake 使用三只 3.3 V NMOS，保留原有 safe 钳位。',14,orange)
    nets='vdd vh oc oh pgd waitn go csb sck si so ack word done load valid safe fault goodc goodm goodh warm hot los ctrl capx brake flux phi hd ref sense'
    adc=gt.labels(' '.join(pre+str(j) for pre in ('cold','norm','high','pbit') for j in range(4)))
    savevec=gt.labels(nets)+' '+adc+' i(vdig) i(vuvc) i(vuvh) i(vdd) i(vhh)'
    cmd=f'''save {savevec}
tran {c.step} {c.stop} 0 {c.step} uic
{gt.echo(n)}
let errdeg=v(phi)*180/3.141592653589793-90
let heatmw=1000*v(vh,hd)*v(vh,hd)/200
let digmw=1e3*v(vdd)*i(vdig)
let coreuw=-1e6*i(vdd)*v(vdd)
let sm18uw=1e6*v(vdd)*i(vuvc)
let sm33uw=1e6*v(vh)*i(vuvh)
let monuw=sm18uw+sm33uw
let totalmw=-1e3*(v(vdd)*i(vdd)+v(vh)*i(vhh))
write custom#run#.plot {gt.labels(nets)} kcold kmid khot kact errdeg heatmw digmw coreuw sm18uw sm33uw monuw totalmw
destroy all'''
    z.sim(1410,1818,cmd,['run'])
    for part,ls in [('Components',z.c),('Wires',z.lines),('Paintings',z.t)]:s=s.replace('</'+part+'>',emit(ls)+'</'+part+'>')
    from event_grid import OPTIONS,inline
    if n in OPTIONS:s=inline(s,n)
    assert 'vpgd' not in s.lower() and 'MZM_ABC_Boot_prj' not in s
    save(n+'.sch',s)
def loop_plots(key):
    n,title,line1,line2=CONFIG[key]
    y=VY;h=VH;w='-2 8 38';c='0 2 10';e='-100 25 25';fine='-4 1 2'
    a='0 0.0001 0.0006';b='0.00033 0.00003 0.00051';allx='0 0.03 0.15';end='0.08 0.015 0.155'
    def codes(x):return ('温区选择码与当前控制码',x,c,'Hot, active',['_khot','_kact'])
    def load(x):return ('片选与数据有效',x,y,'CSB, valid (V)',['csb','valid'])
    def kill(x):return ('核心与加热侧钳位',x,h,'safe, brake (V)',['safe','brake'])
    def power(x):return ('加热功率',x,w,'Power (mW)',['_heatmw'])
    def phase(x):return ('相位偏离 90°',x,e,'Error (deg)',['_errdeg'])
    def close(x):return ('锁定精度',x,fine,'Error (deg)',['_errdeg'])
    def seq(x):return ('电源有效与读码启动',x,y,'PGD, go (V)',['pgd','go'])
    def supply(x):return ('两路电源',x,h,'VDD, VH (V)',['vdd','vh'])
    if key=='start':
        p=[supply(a),('双路判断', '0.00009 0.000003 0.000108',y,'oc, oh (V)',['oc','oh']),seq(a),load(b),codes(b),kill(b),power(allx),phase(allx),close(end)]
    elif key in ('core','heat'):
        d='0.15999 0.00001 0.16005';r='0.16199 0.0001 0.16259';allx='0 0.06 0.33';end='0.24 0.016 0.32'
        k='vdd' if key=='core' else 'vh';vr=VX if key=='core' else '2.7 0.15 3.45'
        trip=('核心电源跌落' if key=='core' else '加热电源跌落',d,vr,k.upper()+' (V)',[k])
        p=[trip,('撤销供电和数据许可',d,y,'PGD, valid (V)',['pgd','valid']),kill(d),seq(r),load(r),codes(r),power(allx),phase(allx),close(end)]
    elif key=='reboot':
        a='0.1609 0.00018 0.1618';d='0.16099 0.000012 0.16105';r='0.6711 0.00012 0.67182';allx='0 0.16 0.84';end='0.75 0.016 0.83'
        p=[supply(a),('掉电复位与独立关断',d,h,'PGD, brake (V)',['pgd','brake']),power(d),seq(r),load(r),codes(r),power(allx),phase(allx),close(end)]
    elif key=='interrupt':
        d='0.00034 0.00002 0.00046';r='0.00084 0.0001 0.00144'
        p=[('读码中断',d,y,'PGD, CSB (V)',['pgd','csb']),('未完成的串行时钟',d,y,'SCK (V)',['sck']),kill(d),seq(r),load(r),codes(r),power(allx),phase(allx),close(end)]
    elif key=='hotfast':
        d='0.159999 0.000001 0.160001';r='0.159998 0.000002 0.160006'
        p=[supply(d),kill(d),power(d),('控制栅和积分电容放电',r,y,'ctrl, capx (V)',['ctrl','capx']),power('0 0.04 0.18'),phase('0 0.04 0.18')]
    elif key in ('standby','bad'):
        a='0 0.00015 0.00075';allx='0 0.01 0.05' if key=='bad' else '0 0.002 0.01'
        p=[supply(a),seq(a),load(a),('校验故障与数据有效',a,y,'fault, valid (V)',['fault','valid']),kill(a),power(allx)]
    for i,(title0,*args) in enumerate(p):p[i]=(f'{i+1:02}    '+title0,*args)
    gt.graph(n,title,'TT，70 ℃    /    实线为前者，虚线为后者    ·    时间单位为秒',p,line1+'  '+line2)
def export_case(key,run=True,render=True):
    n=CONFIG[key][0]
    loop_top(key);loop_plots(key);qrun(n,run,render)
if __name__=='__main__':
    deps()
    for key in sys.argv[1:]:
        if key=='--build':continue
        export_case(key,'--build' not in sys.argv)

