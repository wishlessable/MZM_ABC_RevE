"""Editable same-target VDD steps in two independent D control paths.
One common time axis, two actual sources, rail-driven hysteresis throughout.
A later smaller step tests the 1.80 V +/-1 percent interval only.
"""
from en_design import *
from trunc_u import batch
import functools
TEST='IcWindowD'
PH=D/'diagnostics'/'rail_bench'
UP=PH/'RailBench_prj'
T0=.0012
def stimulus(ns):
    assert ns in [10,100]
    return pw([(0,0),(100,1.89),(1200,1.89),(1200+ns*.001,1.782),(2050,1.782),(2150,1.818),(2500,1.818),(2500.1,1.782)])
def grid():
    stamps=[(1200,850,500),(2500,850,1000)]
    ticks=[]
    for base,end_ns,ps in stamps:
        for dt in range(-5*1000,end_ns*1000,ps):
            if dt not in [0,10000,100000]:ticks.append(base*1000000+dt)
    return 'Vlocalmesh isolated_grid 0 PWL(0 0 '+' '.join(f'{n}p {1-j%2}'for j,n in enumerate(ticks))+')'
def fig(opt=OPT0):
    z=UPage(TEST,2340,1520,.415)
    z.bar('核心电源回落    /    相同终值与不同边沿','两路均采用 D 版电源监测和片上定时。两只独立 VDD 从 1.89 V 降到 1.782 V，观察瞬态期间是否误复位。','TT    /    27 ℃')
    for i,top,ns,col in [(1,132,10,teal),(2,610,100,blue)]:
        a=str(i)
        z.box(20,top,1734,460,f'0{i}    VDD{a}    /    下降用时 {ns} ns',col)
        gt.vin(z,'VDD'+a,'vd'+a,159,top+208,stimulus(ns))
        inst(z,'UvGuardD','Guard'+a,658,top+207,['vd'+a,'vh','oc'+a,'oh'+a,'pg'+a])
        inst(z,'IcWaitD','Wait'+a,1221,top+207,['vd'+a,'pg'+a,'ct'+a,'go'+a])
        gt.capacitor(z,'Cl'+a,'go'+a,1590,top+209,'180 fF')
        z.txt(55,top+362,('1.20 ms 时开始回落。以 vd1、oc1、pg1 和 go1 观察 10 ns 边沿。'if i==1 else '初末电压与上路相同。以 vd2、oc2、pg2 和 go2 观察 100 ns 边沿。'),13,col)
        z.txt(1029,top+362,'双击 XGuard'+a+' 可查看比较器和共用参考支路。',13,ink)
    z.box(1775,132,542,938,'03    共用加热电源与对照',orange)
    gt.vin(z,'VHH','vh',1948,342,pw([(0,0),(100,3.30)]))
    z.txt(2052,292,'3.30 V',14,orange);z.txt(2052,368,'100 µs 升稳',12)
    for i,q in enumerate(['两路比较器和计时器完全相同。','每路 go 仅接 180 fF。','2.05 ms 两路开始升到 1.818 V。','2.50 ms 两路用 100 ns 降回 1.782 V。','第二段只考察 1.80 V ±1% 的区间。','未接主控、光路和加热负载。','回落前先确认两个 go 已经放行。']):
        z.txt(1809,532+i*70,q,13,ink if i not in (2,3,4)else orange)
    z.box(24,1092,2290,200,'04    观察顺序',purple)
    z.txt(60,1170,'先看供电，再看取样差 tc − ea 与比较器 oc，最后比较 go 是否中断。第 4 至第 6 图的横轴以 1.20 ms 为零点，单位 ns。',13,purple)
    z.txt(60,1231,'这两条路径只用来比较电源扰动。图中的小幅回落不代表实物稳压器一定能满足的性能。',13)
    tmpl=(SD/'IcRampD.sch').read_text('utf8')
    ini=next(a.strip()for a in tmpl.splitlines()if '<SPICEINIT INIT'in a)
    z.c.append(ini.replace('97 1217','95 1409'))
    z.c.append(f'<SpiceModel MODEL 1 704 1409 -34 21 0 0 ".lib \'cmn018_assp_v1d3_usage.l\' tt_lib" 0 ".temp 27" 0 "{opt}" 0 "{grid()}" 0 "" 0>')
    v=gt.labels('vd1 vd2 vh oc1 oc2 oh1 oh2 pg1 pg2 ct1 ct2 go1 go2')
    hidden=' '.join('v(xguard'+i+'.'+k+')'for i in ['1','2']for k in ['tc','ea'])
    cmd=f'''save {v} {hidden}
tran 1u 3.35m 0 1u uic
let df1=1000*(v(xguard1.tc)-v(xguard1.ea))
let df2=1000*(v(xguard2.tc)-v(xguard2.ea))
let tau=(time-0.0012)*1e9
write custom#run#.plot {v} {hidden} df1 df2
setscale tau
write custom#detail#.plot v(vd1) v(vd2) v(oc1) v(oc2) v(pg1) v(pg2) v(go1) v(go2) df1 df2
destroy all'''
    z.c.append('<.CUSTOMSIM RUN 1 1437 1379 0 46 0 0 "'+cmd.replace('\n','\\n')+'" 0 "" 0 "custom#run#.plot;custom#detail#.plot" 0>')
    for x,text in [(194,'模型与工程路径'),(808,'工艺、温度和时间点'),(1649,'两段供电扰动和局部放大数据')]:z.txt(x,1389,text,14,blue)
    return z.dump()
def display_rail():
    z=db.Page(TEST,1730,128+3*362,.54,dpl=True)
    z.txt(24,6,'相同终值与不同边沿    /    核心电源',19)
    z.txt(768,14,'实线为上路，虚线为下路    ·    第 4 至第 6 图相对 1.20 ms 放大',12,teal)
    z.rule(18,53,1680)
    wide='0 0.0005 0.0035';logic='-0.2 0.4 2.2';d='-30 120 690'
    vp=['v(vd1)','v(vd2)'];dif=['df1','df2'];go=['v(go1)','v(go2)']
    plots=[
       ('01    核心供电的全程变化',wide,logic,'VDD (V)',vp),
       ('02    计时电压',wide,logic,'waitn (V)',['v(ct1)','v(ct2)']),
       ('03    两路读码许可',wide,logic,'GO (V)',go),
       ('04    同时回落，10 ns 与 100 ns',d,'1.76 0.025 1.91','VDD (V)',vp),
       ('05    取样值减参考值',d,'-25 10 35','tc - ea (mV)',dif),
       ('06    核心侧比较器输出',d,logic,'OC (V)',['v(oc1)','v(oc2)']),
       ('07    重新计时与放行','0.00115 0.0001 0.00175',logic,'GO (V)',go),
       ('08    1.818 V 回到 1.782 V','0.0024998 0.0000004 0.002501','1.77 0.01 1.83','VDD (V)',vp),
       ('09    第二次回落的读码许可','0.0024 0.0001 0.003',logic,'GO (V)',go)]
    for i,(label,xr,yr,unit,ls)in enumerate(plots):
        x=28+i%3*566;y=80+i//3*362
        z.txt(x,y,label,14,teal if i%3==0 else blue)
        local=3<=i<=5
        p='detail.'if local else 'run.tran.'
        z.chart(x+85,y+262,412,204,xr,yr,'Offset (ns)'if local else 'Time (s)',unit,[(p+k,col,j)for j,(k,col)in enumerate(zip(ls,(teal,orange)))])
    z.txt(25,1158,'第 1 次均从 1.89 V 降到 1.782 V。第 2 次两路均在 1.80 V ±1% 内回落，下降时间均为 100 ns。仅比较两套独立的 D 版监测器。',12,ink)
    return z.dump()
OPTIONS={'sp':OPT0,'alt':OPT1,'tight':OPT0.replace('chgtol=2e-14','chgtol=1e-14')}
def inspect_source(s):
    ref,_=macros((PD/'BiasIC_Drive_export.cir').read_text('utf8'))
    m,main=macros(s)
    assert m and all(ref[k]==w for k,w in m.items())
    for i,ns in [('1',10),('2',100)]:
        assert f'VDD{i} vd{i}  0 '+stimulus(ns)in main
        assert f'XGuard{i} vd{i} vh oc{i} oh{i} pg{i} UvGuardD'in main
        assert f'XWait{i} vd{i} pg{i} ct{i} go{i} IcWaitD'in main
        assert f'Cl{i} 0 go{i}  180F'in main
    assert grid()in main and 'tran 1u 3.35m 0 1u uic'in main
def trial(kind='sp',check=False):
    z='Window_'+kind
    UP.mkdir(parents=True,exist_ok=True)
    for p in SD.iterdir():
        if (p.suffix=='.sch' or p.name=='BtExtEE.inc')and not (UP/p.name).exists():
            (UP/p.name).write_bytes(p.read_bytes())
    config(PH,UP)
    if not check:
        (UP/(TEST+'.sch')).write_text(fig(OPTIONS[kind]),'utf8')
        (UP/(TEST+'.dpl')).write_text(display_rail(),'utf8')
        src=nat.export(TEST)
        nat.render(TEST,'.sch')
        src=src.replace((UP/TEST).as_posix(),(PRD/TEST).as_posix(),1)
    else:src=(PH/(z+'.cir')).read_text('utf8')
    inspect_source(src)
    r=batch(z,src,check,750,PH,False)
    print(z,r,flush=True)
    if r=='complete':
        a=raw(z,PH)
        print('Dataset',len(a['time_s']),flush=True)
        facts=evaluate_rail(a)
        print(facts,flush=True)
        return facts
def evaluate_rail(a):
    t=a['time_s']*1e6
    assert abs(t[-1]-3350)<1.e-6
    out=[]
    for i,ns in [('1',10),('2',100)]:
        v=a['vd'+i];diff=a['df'+i]
        assert np.allclose(diff,1000*(a['xguard'+i+'.tc']-a['xguard'+i+'.ea']),rtol=1.e-9,atol=1.e-7)
        for e,stamp in enumerate([1200,2500],1):
            z=t-stamp;w=(z>=0)&(z<800)
            p=np.flatnonzero((z>=0)&(z<1))
            assert abs(min(v[w])-1.782)<1.e-6
            b=p[np.argmin(diff[p])]
            q=dict(sheet=TEST,path=i,episode=e,fall_ns=ns if e==1 else 100,initial_V=np.interp(-2,z,v),min_V=min(v[w]),
                   phase_min_ns=1000*z[b],diff_min_mV=diff[b],diff_before_mV=np.interp(-2,z,diff),diff_after_mV=np.interp(790,z,diff))
            for n in ('oc','pg','go'):
                assert np.interp(-10,z,a[n+i])>1.7 and np.interp(782,z,a[n+i])>1.7
                down=edge(z,a[n+i]-.5*v,0.,False);up=edge(z,a[n+i]-.5*v,0.,True)
                d=down[(down>0)&(down<800)];u=up[(up>0)&(up<800)]
                assert len(u)==len(d)
                q.update({n+'_drops':len(d),n+'_delay_ns':d[0]*1e3 if len(d)else None,n+'_off_us':u[0]-d[0]if len(d)else None})
            out.append(q)
    return out
if __name__=='__main__'and 'trial'in sys.argv:trial(next((k for k in sys.argv if k in OPTIONS),'sp'),'--check'in sys.argv)


def prepare(kind):
    q=trial(kind,True)
    assert [r['go_drops']for r in q]==[0,0,1,0]
    config()
    store_file(TEST+'.sch',fig(OPTIONS[kind]))
    store_file(TEST+'.dpl',display_rail())
    s=nat.export(TEST);inspect_source(s)
    assert s==(PH/('Window_'+kind+'.cir')).read_text('utf8')
    nat.render(TEST,'.sch')
def simulate():
    config()
    sn.PROJECT=PRD;sn.PREVIEW=PD;sn.SNAP=SD;sn.D=D;sn.sp=Capture(TEST)
    sn.run_export(TEST)
    nat.render(TEST,'.dpl')
def checkwindow(kind):
    config()
    src=(PD/(TEST+'_export.cir')).read_text('utf8');inspect_source(src)
    assert src==(PH/('Window_'+kind+'.cir')).read_text('utf8')
    assert (SD/(TEST+'.sch')).read_bytes()==(PRD/(TEST+'.sch')).read_bytes()
    a=raw('Window_'+kind,PH);b=raw(TEST,PD)
    assert set(a)==set(b)
    for k in a:assert np.array_equal(a[k],b[k]),k
    data=evaluate_rail(b)
    assert [r['go_drops']for r in data]==[0,0,1,0]
    write('results/rail_gui.csv',data)
    print('Rail independent and native Qucs simulation matched',len(a['time_s']),len(a))
    return data
if __name__=='__main__':
    opt=next((k for k in sys.argv if k in OPTIONS),'sp')
    if 'prepare' in sys.argv:prepare(opt)
    if 'run' in sys.argv:simulate()
    if 'check'in sys.argv:checkwindow(opt)

