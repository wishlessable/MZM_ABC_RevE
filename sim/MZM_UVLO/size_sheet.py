"""Qucs-S comparative D input-pair experiment. The upper path is unchanged.
The lower changes only four core comparator transistor geometries. Equal stimuli,
timer and load. No top used by the D closed loops is altered."""
from rail_sheet import *
import rail_sheet as old
import shutil
TOPW='IcSizeD';CWC='UvCmpW';GWC='UvGuardW'
BASEW=D/'diagnostics'/'size_bench'
voltage=pw([(0,0),(100,1.89),(1200,1.89),(1200.1,1.782),(2050,1.782),(2150,1.80),
            (2500,1.80),(2520,1.71),(2650,1.71),(2670,1.80)])
def subst(s,items):
    for a,b in items:
        assert a in s,a[:84]
        s=s.replace(a,b)
    return s
def cmpw(length):
    s=(SD/'UvCmpD.sch').read_text('utf8')
    w=8*length
    return subst(s,[('UvCmpD',CWC),('连续时间比较器    /    D','核心侧尺寸对照    /    W'),
                ('"48u" 0 "6u"',f'"{w:g}u" 0 "{length:g}u"'),('"48 / 6"',f'"{w:g} / {length:g}"'),
                ('<Lib MB1P 1 1594 312 60 -23 1 0 ','<Lib MB1P 1 1594 312 60 -23 1 0 '),
                ('"2 / 0.36">','"2 / 0.36">'),
                ('t 高于 ea 时，输出 ok 为高。bad 驱动取样网络的迟滞开关。末级 MB3P 的宽度为 4 µm。',
                 '仅改变 MSns、MRef 和第一级反相器 MB1P、MB1N。差分对保持 W/L 为 8。此图只用于核心电源比较。')])
def comparator(length):
    s=cmpw(length)
    for key,oldwidth,new,xy in [('MB1P','2','0.8','1654 317'),('MB1N','1','0.4','1654 685')]:
        a=next(v for v in s.splitlines()if '<Lib '+key+' 'in v)
        b=next(v for v in s.splitlines()if '<Text '+xy+' 'in v)
        s=subst(s,[(a,a.replace('"'+oldwidth+'u" 0','"'+new+'u" 0')),(b,b.replace('"'+oldwidth+' /','"'+new+' /'))])
    return s
def guardw():
    s=(SD/'UvGuardD.sch').read_text('utf8')
    return subst(s,[('UvGuardD',GWC),('比较器输出级调整','仅上路采用 W 版尺寸'),('XCore 1 959 365 -90 114 0 0 "UvCmpD.sch"','XCore 1 959 365 -90 114 0 0 "UvCmpW.sch"'),
       ('上路比较 tc 与 ea，下路比较 th 与 ea。','上路用 W 版，下路仍用 D 版。')])
def figure(length,kind):
    s=old.fig(OPTIONS[kind])
    return subst(s,[(TEST,TOPW),(stimulus(10),voltage),(stimulus(100),voltage),
        ('<Sub XGuard2 1 658 817 -90 94 0 0 "UvGuardD.sch"','<Sub XGuard2 1 658 817 -90 94 0 0 "UvGuardW.sch"'),
        ('核心电源回落    /    相同终值与不同边沿','核心比较器尺寸    /    两路接受相同的电源扰动'),
        ('两路均采用 D 版电源监测和片上定时。两只独立 VDD 从 1.89 V 降到 1.782 V，观察瞬态期间是否误复位。','上路保留 D，下路只改变核心比较器中的四只管。共用加热侧 3.30 V。先检查正常回落是否误触发，再检查 1.71 V 欠压。'),
        ('01    VDD1    /    下降用时 10 ns','01    D 原尺寸    /    取样、比较、复位和延时'),
        ('02    VDD2    /    下降用时 100 ns','02    W 尺寸试验    /    保留加热侧比较器与计时器'),
        ('1.20 ms 时开始回落。以 vd1、oc1、pg1 和 go1 观察 10 ns 边沿。','输入对管 48 / 6，首级反相器 2 / 0.36、1 / 0.36，单位 µm。'),
        ('初末电压与上路相同。以 vd2、oc2、pg2 和 go2 观察 100 ns 边沿。',f'输入对管 {length*8:g} / {length:g}，首级反相器 0.8 / 0.36、0.4 / 0.36，单位 µm。'),
        ('两路比较器和计时器完全相同。','1.20 ms 两路从 1.89 V 开始回落。'),('每路 go 仅接 180 fF。','100 ns 后均为 1.782 V。'),
        ('2.05 ms 两路开始升到 1.818 V。','2.05 ms 两路开始升到 1.80 V。'),
        ('2.50 ms 两路用 100 ns 降回 1.782 V。','2.50 ms 用 20 µs 降到 1.71 V。'),
        ('第二段只考察 1.80 V ±1% 的区间。','2.65 ms 用 20 µs 恢复至 1.80 V。'),
        ('回落前先确认两个 go 已经放行。','两路 GO 均只接 180 fF。'),
        ('这两条路径只用来比较电源扰动。图中的小幅回落不代表实物稳压器一定能满足的性能。','两路各自从零上电。若 GO 曾被撤销，需重新等待计时电容充电。尺寸试验尚未纳入偏置整机。'),
        ('tran 1u 3.35m','tran 1u 3.65m')])
def display_w():
    s=old.display_rail()
    return subst(s,[(TEST,TOPW),('相同终值与不同边沿    /    核心电源','D 原尺寸与 W 试验    /    核心比较器'),('实线为上路，虚线为下路','绿色实线是 D，橙色虚线是 W'),
        ('0 0.0005 0.0035','0 0.0005 0.004'),('04    同时回落，10 ns 与 100 ns','04    100 ns 回落，两路供电重合'),
        ('08    1.818 V 回到 1.782 V','08    1.71 V 真欠压，两路供电重合'),
        ('0.0024998 0.0000004 0.002501','0.00245 0.00005 0.00275'),('1.77 0.01 1.83','1.69 0.025 1.84'),
        ('09    第二次回落的读码许可','09    真欠压后重新等待'),('0.0024 0.0001 0.003','0.0024 0.00015 0.0033'),
        ('第 1 次均从 1.89 V 降到 1.782 V。第 2 次两路均在 1.80 V ±1% 内回落，下降时间均为 100 ns。仅比较两套独立的 D 版监测器。',
         '1.20 ms 时用 100 ns 从 1.89 V 回到 1.782 V。2.50 ms 时用 20 µs 从 1.80 V 降至 1.71 V，保持后再恢复。仅检查监测与复位链路。')])
def inspect_w(s,length):
    oldm,oldtop=macros((PD/(TEST+'_export.cir')).read_text('utf8'))
    m,b=macros(s)
    for k,r in oldm.items():assert m[k]==r,k
    assert set(m)-set(oldm)=={CWC,GWC}
    assert m[GWC]==[r.replace('UvGuardD',GWC).replace('XCore vd bias ea tc oc bc UvCmpD','XCore vd bias ea tc oc bc UvCmpW')for r in oldm['UvGuardD']]
    def mod(r):
        if r.startswith(('XMSns ','XMRef ')):return r.replace('W=48U L=6U',f'W={8*length:g}U L={length:g}U')
        if r.startswith('XMB1P '):return r.replace('W=2U','W=0.8U')
        if r.startswith('XMB1N '):return r.replace('W=1U','W=0.4U')
        return r.replace('UvCmpD',CWC)
    assert m[CWC]==[mod(r)for r in oldm['UvCmpD']],[(r,mod(q))for r,q in zip(m[CWC],oldm['UvCmpD'])if r!=mod(q)]
    for i,n in [('1','UvGuardD'),('2',GWC)]:
        assert f'VDD{i} vd{i}  0 '+voltage in b
        assert f'XGuard{i} vd{i} vh oc{i} oh{i} pg{i} '+n in b
        assert f'XWait{i} vd{i} pg{i} ct{i} go{i} IcWaitD'in b and f'Cl{i} 0 go{i}  180F'in b
    assert grid()in b and 'tran 1u 3.65m 0 1u uic'in b
    assert not any(r.startswith(('Vgo','Voc','Vpg'))for r in b)
def content(length,kind):
    return {CWC+'.sch':comparator(length),GWC+'.sch':guardw(),TOPW+'.sch':figure(length,kind),TOPW+'.dpl':display_w()}
def trial_w(length,kind='sp',check=False):
    tag='Size_'+str(round(length*10))+'_'+kind
    stage=BASEW/tag
    dest=stage/'Width_prj'
    if not check:
        dest.mkdir(parents=True,exist_ok=True)
        for p in list(SD.glob('*.sch'))+[SD/'BtExtEE.inc']:
            if p.stem not in (CWC,GWC,TOPW):shutil.copyfile(p,dest/p.name)
        for name,z in content(length,kind).items():(dest/name).write_bytes(z.encode('utf8'))
        config(stage,dest)
        src=nat.export(TOPW).replace((dest/TOPW).as_posix(),(PRD/TOPW).as_posix(),1)
        for n in [CWC,GWC,TOPW]:nat.render(n,'.sch')
    else:src=(stage/(tag+'.cir')).read_text('utf8')
    inspect_w(src,length)
    status=batch(tag,src,check,820,stage,False)
    print(tag,status,flush=True)
    if status=='complete':
        a=raw(tag,stage)
        print('N',len(a['time_s']),flush=True)
        for k in ['oc1','oc2','pg1','pg2','go1','go2']:
            print(k,edge(a['time_s'],a[k],.891)*1e6,edge(a['time_s'],a[k],.891,False)*1e6,flush=True)
        return tag,stage,src
if __name__=='__main__'and 'trial'in sys.argv:
    trial_w(float(sys.argv[1]),next((v for v in sys.argv if v in OPTIONS),'sp'),'--check'in sys.argv)


def evaluate_w(a):
    t=a['time_s']*1e6
    assert abs(t[-1]-3650)<1e-6 and np.allclose(a['vd1'],a['vd2'],atol=1e-7)
    assert np.allclose(np.interp([1100,1200.05,1900,2400,2600,3500],t,a['vd1']),[1.89,1.836,1.782,1.80,1.71,1.80],rtol=1e-7,atol=1e-7)
    assert max(abs(a['vh'][t>110]-3.30))<1e-6
    rows=[]
    for k,cls in [('1','D'),('2','W')]:
        g=a['go'+k];v=a['vd'+k];df=a['df'+k]
        assert np.allclose(df,1000*(a['xguard'+k+'.tc']-a['xguard'+k+'.ea']),rtol=2e-9,atol=1e-7)
        lo,hi=[edge(t,g-.5*v,0.,up)for up in [False,True]]
        starts=hi[(hi>=90)&(hi<1190)]
        assert len(starts)==1 and starts[0]>=200 and min(g[(t>1100)&(t<1200)])>1.8
        first=lo[(lo>1200)&(lo<2000)];restore=hi[(hi>1200)&(hi<2000)]
        trip=lo[(lo>2500)&(lo<2650)];on=hi[hi>2650]
        assert len(first)==len(restore) and len(trip)==len(on)==1
        assert len(lo[lo>200])==len(first)+1 and len(hi[hi>200])==len(first)+2
        assert max(g[(t>2530)&(t<2640)])<.1 and on[0]>=2770 and min(g[t>3550])>1.7
        assert min(a['oh'+k][(t>=1100)&(t<=1199)])>1.7
        ratio=min((g/np.maximum(v,.3))[(t>=1200)&(t<2000)])
        if not len(first): assert ratio>.7
        z=(t>=1200)&(t<=1202);i=np.where(z)[0][np.argmin(df[z])]
        rows.append(dict(sheet=TOPW,path=cls,go_boot_us=starts[0],diff_min_mV=df[i],diff_min_ns=(t[i]-1200)*1e3,drops=len(first),min_ratio=ratio,
                    go_lost_ns=(first[0]-1200)*1e3 if len(first)else None,quiet_us=restore[0]-first[0]if len(first)else None,
                    uv_delay_us=trip[0]-2500,uv_V=np.interp(trip[0],t,v),restart_us=on[0]-2670,passed=True))
    return rows
def prepare_w(length=5.,kind='sp'):
    tag,stage,s=trial_w(length,kind,True)
    a=raw(tag,stage);q=evaluate_w(a)
    assert [v['drops'] for v in q]==[1,0],q
    for name,z in content(length,kind).items():store_file(name,z)
    config()
    src=nat.export(TOPW)
    assert s==src
    for n in (CWC,GWC,TOPW):nat.render(n,'.sch')
def simulate_w():
    config()
    sn.PROJECT=PRD;sn.PREVIEW=PD;sn.SNAP=SD;sn.D=D;sn.sp=Capture(TOPW)
    sn.run_export(TOPW)
    nat.render(TOPW,'.dpl')
def check_w(length=5.,kind='sp'):
    tag,stage,s=trial_w(length,kind,True)
    assert s==(PD/(TOPW+'_export.cir')).read_text('utf8')
    assert all((PRD/k).read_bytes()==(SD/k).read_bytes()==v.encode('utf8')for k,v in content(length,kind).items())
    a=raw(tag,stage);b=raw(TOPW,PD)
    assert set(a)==set(b) and all(np.array_equal(a[k],b[k])for k in a)
    for ext in ('_detail.raw','_run.raw'):
        f,v,_=sn.parse_raw(stage/(tag+ext));g,w,_=sn.parse_raw(PD/(TOPW+ext))
        assert f==g and np.array_equal(v,w)
    rows=evaluate_w(b)
    assert [q['drops']for q in rows]==[1,0]
    write('results/size_gui.csv',rows)
    print('Matched all independent time points and signals',len(a['time_s']),len(a),rows,flush=True)
if __name__=='__main__':
    if 'prepare'in sys.argv:prepare_w()
    if 'run'in sys.argv:simulate_w()
    if 'check'in sys.argv:check_w()

