"""Qucs-S option C. Same core detector as B, new heater divider only.
The structured fixtures compare a restricted 3.135 V startup and a subsequent VH reset.
"""
from divview import *
from heater_trim import SC
def add_c():
    ref={q.name:q for q in build(SC)}
    a=ref['UvSense'];a.name='UvSenseC'
    b=ref['UvGuard'];b.name='UvGuardC'
    b.parts=[('UvSenseC'if k=='UvSense'else k,n,p,w,l)for k,n,p,w,l in b.parts]
    return {q.name:q for q in (a,b)}
def cells_c():
    s=(SNAP/'UvSenseB.sch').read_text('utf8').replace('UvSenseB','UvSenseC')
    for k in ('th','gh','fh'):
        a=f'{getattr(SB,k):g}';b=f'{getattr(SC,k):g}'
        for suff in ('u"',' / 2.5"'):
            assert s.count('"'+a+suff)==1,(k,suff)
            s=s.replace('"'+a+suff,'"'+b+suff)
    s=s.replace('核心取样补偿    /    方案 B','两路取样补偿    /    方案 C')
    s=s.replace('B    核心取样   ·   Rtc、Rgc、Rfc 已调整','B    核心取样   ·   沿用方案 B 的尺寸')
    s=s.replace('C    3.3 V 加热电源取样','C    加热供电   ·   Rth、Rgh、Rfh 已调整')
    save('UvSenseC.sch',s)
    s=(SNAP/'UvGuardB.sch').read_text('utf8').replace('UvGuardB','UvGuardC').replace('UvSenseB','UvSenseC')
    s=s.replace('核心门限补偿','双路门限补偿')
    save('UvGuardC.sch',s)
def stimulus():
    return 'PWL(0 0 100u 1.89)',pw([(0,0),(100,3.135),(1200,3.135),(1250,3.3),(2400,3.3),(2425,2.8),(2600,2.8),(2625,3.135)])
def compare():
    n='UvWindow'
    dd,hh=stimulus()
    z=UPage(n,2320,1490,.41)
    z.bar('加热电源门限对照    /    低温启动','B 与 C 仅加热侧三只取样电阻不同。两路各带一只片上计时器和 180 fF 负载。','TSMC18    /    FF  −20 ℃')
    z.box(20,138,608,1025,'01    电源测试条件')
    gt.vin(z,'VDD','vdd',172,364,dd);gt.vin(z,'VHH','vh',445,364,hh)
    for j,s in enumerate(['100 µs    核心升至 1.89 V 并维持','100 µs    加热侧先升至 3.135 V','1250 µs    加热侧升至 3.30 V','2425 µs    加热侧降至 2.80 V','2625 µs    恢复到 3.135 V','go 表示可以开始读取。','本图未接入主控与加热器。']):
        z.txt(58,532+j*81,s,13,teal if j<5 else ink)
    for idx,(suf,y,col)in enumerate([('b',138,blue),('c',661,teal)]):
        tag=suf.upper()
        z.box(649,y,1648,503,'02    方案 B    /    仅补偿核心门限'if not idx else '03    方案 C    /    同时补偿加热侧门限',col)
        gt.vin(z,'Vm'+tag,'vdd',794,y+240,'0','vr'+suf)
        z.inst('UvGuard'+tag,'Guard'+tag,1194,y+239,['vr'+suf,'vh','oc'+suf,'oh'+suf,'pg'+suf],80)
        z.inst('IcWait','Wait'+tag,1740,y+239,['vdd','pg'+suf,'ct'+suf,'go'+suf])
        gt.capacitor(z,'Load'+tag,'go'+suf,2125,y+234,'180 fF')
        cfg=SC if idx else SB
        z.txt(700,y+421,f'Rth、Rgh、Rfh 长度依次为 {cfg.th:g}、{cfg.gh:g}、{cfg.fh:g} µm，宽度均为 2.5 µm。',13,col)
    z.rule(23,1200,2275)
    z.init(85,1330);z.spice('MODEL',548,1330,[".lib 'cmn018_assp_v1d3_usage.l' ff_lib",'.temp -20',gt.OPTS,' .options itl4=150 chgtol=2e-14'.strip()])
    nets=gt.labels('vdd vh ocb ohb pgb ctb gob occ ohc pgc ctc goc')
    z.sim(1111,1306,f'''save {nets}
tran .65u 3800u 0 .65u uic
write custom#run#.plot {nets}
destroy all''',['run'])
    z.txt(1456,1292,'F2    /    首次上电和欠压恢复各检查一次。',13,teal)
    z.txt(1456,1361,'绿色实线为 B 版，橙色虚线为 C 版。',13,blue)
    z.save()
    end='0 0.0006 0.0038';init='0.00008 0.00001 0.00013';late='0.002395 0.00001 0.002445'
    vf='2.7 0.15 3.45'
    gt.graph(n,'加热供电门限    /    低温启动与恢复','FF，−20 ℃    /    绿色实线为 B，橙色虚线为 C    ·    时间单位为秒',[
      ('01    首次升至 3.135 V',init,'2.4 0.15 3.45','VH (V)',['vh']),
      ('02    加热侧比较器',init,VY,'OH B, OH C (V)',['ohb','ohc']),
      ('03    供电有效',init,VY,'PG B, PG C (V)',['pgb','pgc']),
      ('04    加热供电跌落',late,vf,'VH (V)',['vh']),
      ('05    供电有效撤销',late,VY,'PG B, PG C (V)',['pgb','pgc']),
      ('06    读码许可撤销',late,VY,'GO B, GO C (V)',['gob','goc']),
      ('07    全程加热供电',end,VH,'VH (V)',['vh']),
      ('08    计时电容电压',end,VY,'CT B, CT C (V)',['ctb','ctc']),
      ('09    允许开始读码',end,VY,'GO B, GO C (V)',['gob','goc'])],
      '两次 3.135 V 平台均从低电压方向进入。另见 BiasIC_Window 的主控、校验、关断与回锁测试。')
def steps():
    return [(480,515,.1),(160011,160022,.005),(160015,160019,.002),(162010,162028,.05),(162016,162021,.001),(162382,162455,.1)]
def complete():
    n='BiasIC_Window'
    s=(D/'diagnostics'/'BiasIC_Start'/'BiasIC_Start.sch').read_text('utf8').replace('BiasIC_Start',n).replace('UvGuard','UvGuardC')
    assert 'isolated_grid' not in s and 'v(xboot.xmaster.' not in s
    for a,b in [('正常上电与片上计时','方案 C 加热侧欠压与恢复'),('13–19    片上电源管理','13–19    方案 C 电源管理'),('1.8 V + 3.3 V','1.8 V + 3.135 V'),('12 #ae4916 0 "3.3 V"','12 #ae4916 0 "3.135 V"'),('两路同时上电，片内生成 pgd。','加热电源升至 3.135 V。'),('校验完成后由码 8 切至高温码 4。','160 ms 起跌至 2.80 V，再恢复。')]:
        assert a in s,a
        s=s.replace(a,b)
    s=gc.putv(s,'VHH',sources('window',setup('window'))['vhh'])
    s=s.replace('tran 12u 155m 0 12u uic','tran 12u 325m 0 12u uic')
    assert 'tran 12u 325m 0 12u uic' in s
    s=inline(s,n,steps())
    save(n+'.sch',s)
    t1='0.15999 0.00001 0.16005';r1='0.16199 0.00014 0.16283';x='0 0.06 0.325'
    a='0 0.00016 0.0008'
    gt.graph(n,'方案 C    /    加热电源在 3.135 V 启动和恢复','TT，70 ℃    /    绿色实线为前者，橙色虚线为后者    ·    时间单位为秒',[
      ('01    两路上电',a,VH,'VDD, VH (V)',['vdd','vh']),
      ('02    电源确认与启动读码',a,VY,'PGD, go (V)',['pgd','go']),
      ('03    片选和数据有效',a,VY,'CSB, valid (V)',['csb','valid']),
      ('04    加热电源跌落',t1,'2.7 0.1 3.3','VH (V)',['vh']),
      ('05    撤销许可与加热侧钳位',t1,VH,'PGD, brake (V)',['pgd','brake']),
      ('06    重新选中与完整读码',r1,VY,'CSB, valid (V)',['csb','valid']),
      ('07    全程加热功率',x,'-2 8 38','Power (mW)',['_heatmw']),
      ('08    全程相位误差',x,'-100 25 25','Error (deg)',['_errdeg']),
      ('09    恢复后锁定','0.24 0.016 0.32','-4 1 2','Error (deg)',['_errdeg'])],
      'VDD 为 1.80 V。160 ms 后 VH 下降到 2.80 V，162 ms 开始回升至 3.135 V。片上计时与 B 版相同。')
def generate():
    extra={**model_b(),**add_c()}
    assert not set(extra)&set(CELLS)
    CELLS.update(extra)
    try:
        cells_c();complete();compare()
        for n in ('UvWindow','BiasIC_Window'):
            netlist=nat.export(n)
            print('Exported',n,len(netlist),flush=True)
        for n in ('UvGuardC','UvSenseC'):nat.render(n,'.sch')
    finally:
        for k in extra:CELLS.pop(k)
if __name__=='__main__':generate()
