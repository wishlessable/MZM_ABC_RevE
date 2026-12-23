"""Three-resistor option. Both versions share the same comparator, VH divider, interlock and SPI master."""
from icloop import *
from trim_rail import SB
from event_grid import inline
from copy import deepcopy
def model_b():
    ref={q.name:q for q in build(SB)}
    a=ref['UvSense'];a.name='UvSenseB'
    b=ref['UvGuard'];b.name='UvGuardB'
    b.parts=[('UvSenseB' if k=='UvSense'else k,n,p,w,l)for k,n,p,w,l in b.parts]
    return {q.name:q for q in (a,b)}
def divider():
    a=(SNAP/'UvSense.sch').read_text('utf8').replace('UvSense','UvSenseB')
    for k in ('tc','gc','fc'):
        name0=f'{getattr(S,k):g}';name1=f'{getattr(SB,k):g}'
        assert a.count('"'+name0+'u"')==1 and a.count('"'+name0+' / 2.5"')==1
        a=a.replace('"'+name0+'u"','"'+name1+'u"').replace('"'+name0+' / 2.5"','"'+name1+' / 2.5"')
    a=a.replace('01    电源取样与迟滞反馈','01    核心取样补偿    /    方案 B').replace('B    1.8 V 核心取样','B    核心取样   ·   Rtc、Rgc、Rfc 已调整')
    save('UvSenseB.sch',a)
    b=(SNAP/'UvGuard.sch').read_text('utf8').replace('UvGuard','UvGuardB').replace('UvSense','UvSenseB')
    b=b.replace('双路电源监测    /    UvGuardB','双路电源监测    /    UvGuardB    ·    核心门限补偿')
    save('UvGuardB.sch',b)
def together():
    n='UvTune'
    z=UPage(n,2160,1370,.45)
    z.bar('核心门限对照    /    上电余量与迟滞','同一组电源分别驱动两种检测电路。方案 B 只改动核心分压支路的三只电阻，右侧为该方案。','TSMC18    /    TT  −20 ℃')
    z.box(21,133,676,876,'01    核心电源慢扫')
    v=pw([(0,0),(100,1.65),(200,1.65),(1700,1.80),(2200,1.8),(3700,1.65),(4000,1.65)])
    gt.vin(z,'VDD','vdd',186,384,v)
    gt.vin(z,'VHH','vh',470,384,'PWL(0 0 100u 3.3)')
    for i,q in enumerate(['加热电源保持 3.30 V。','核心由 1.65 V 升到 1.80 V，','再由 1.80 V 回到 1.65 V。','两段斜率均为 0.1 mV/µs。']):z.txt(64,639+i*76,q,13,ink)
    for i,(letter,left,clr)in enumerate([('A',719,blue),('B',1432,teal)]):
        s=letter.lower()
        z.box(left,133,690,876,('02    原版 A    /    UvGuard' if not i else '03    补偿版 B    /    UvGuardB'),clr)
        z.inst('UvGuard','Guard'+letter,left+355,393,['vdd','vh','oc'+s,'oh'+s,'pg'+s])
        if i:z.c[-1]=z.c[-1].replace('UvGuard.sch','UvGuardB.sch')
        gt.capacitor(z,'Cl'+letter,'pg'+s,left+140,784,'170 fF')
        for j,k in enumerate(['tc','gc','fc']):z.txt(left+288,707+72*j,f'R{k}     {getattr(SB if i else S,k):g} / 2.5 µm',12,clr)
        z.txt(left+51,930,f'双击 XGuard{letter}，进入 XSense 查看取样网络。',11,clr)
    z.rule(25,1049,2100);z.init(97,1217);z.spice('MODEL',591,1217,[".lib 'cmn018_assp_v1d3_usage.l' tt_lib",'.temp -20',gt.OPTS])
    nets=gt.labels('vdd vh oca oha ocb ohb pga pgb')
    z.sim(1097,1187,f'''save {nets}
tran .5u 4m 0 .5u uic
write custom#run#.plot {nets}
destroy all''',['run'])
    z.txt(1362,1175,'F2    /    低温工作点对照',14,teal)
    z.txt(1362,1239,'可在 MODEL 内将温度改为 27 或 70 ℃，比较温漂。',12)
    z.save()
    y=VY;u='0.00120 0.00005 0.00150';d='0.00265 0.00006 0.00301'
    gt.graph(n,'低温门限对照    /    原版 A 与补偿版 B','TT，−20 ℃    /    绿色实线为 A，橙色虚线为 B    ·    时间单位为秒',[
        ('01    核心电源上升',u,'1.74 0.01 1.79','VDD (V)',['vdd']),
        ('02    两路放行时刻',u,y,'oc A, oc B (V)',['oca','ocb']),
        ('03    放行后输出 pgd',u,y,'PG A, PG B (V)',['pga','pgb']),
        ('04    核心电源下降',d,'1.70 0.015 1.775','VDD (V)',['vdd']),
        ('05    两路复位时刻',d,y,'oc A, oc B (V)',['oca','ocb']),
        ('06    撤销 pgd',d,y,'PG A, PG B (V)',['pga','pgb'])],
        '从 oca、ocb 上升沿读取放行门限，下降沿读取复位门限。横轴为秒。两路负载各为 170 fF。')
def bmesh():
    return [(480,510,.1),(159999.8,160016,.006),(160013,160015.7,.003),(162007,162018,.05),(162385,162442,.1),
        (320014,320019,.01),(320016.2,320017.8,.002),(322012,322020,.02),(322014,322018.4,.001),(322395,322450,.1)]
def tuned_sheet():
    n='BiasIC_Margin'
    path=D/'diagnostics'/'BiasIC_Trip'/'BiasIC_Trip.sch'
    if not path.exists():path=SNAP/'BiasIC_Trip.sch'
    s=path.read_text('utf8').replace('BiasIC_Trip',n).replace('UvGuard','UvGuardB')
    s=s.replace('双路欠压与恢复','方案 B 双路欠压与恢复').replace('13–19    片上电源管理','13–19    方案 B 片上电源管理')
    assert 'isolated_grid' not in s
    s=inline(s,n,bmesh())
    save(n+'.sch',s)
    q=(SNAP/'BiasIC_Trip.dpl').read_text('utf8').replace('BiasIC_Trip',n)
    q=q.replace('双路跌落    /    两次独立复位与重新锁定','方案 B    /    双路跌落与重新锁定')
    save(n+'.dpl',q)
if __name__=='__main__':
    divider();together();qrun('UvTune')
    for n in ('UvSenseB','UvGuardB'):nat.render(n,'.sch')
    tuned_sheet();qrun('BiasIC_Margin',False)

