"""Full loops with the on-chip timer. Neither Cdel nor an external PG generator is used."""
from icview import *
from qsim import Capture
IC_TOP={'start':'BiasIC_Start','cross':'BiasIC_Trip','reboot':'BiasIC_Reset','abort':'BiasIC_Abort','bad':'BiasIC_Bad','hotfast':'BiasIC_Hot','standby':'BiasIC_Low','extended':'BiasIC_Ramp','tuned':'BiasIC_Margin','window':'BiasIC_Window','quiet':'BiasIC_Quiet','main':'BiasIC_Main'}
def ic_top(key):
    if key=='main':
        from mainview import create
        return create()
    if key=='quiet':
        from quietview import placed,full
        placed();return full()
    if key=='window':
        from heatview import complete
        return complete()
    if key=='tuned':
        from divview import tuned_sheet
        return tuned_sheet()
    if key=='extended':
        from rampview import slowtop
        return slowtop()
    n=IC_TOP[key];src=CONFIG[{'cross':'core','abort':'interrupt'}.get(key,key)][0]
    base=D/'diagnostics'/src/(src+'.sch')
    if not base.exists():base=SNAP/(src+'.sch')
    s=base.read_text('utf8').replace(src,n).replace('BtBoot.sch','IcBoot.sch')
    s=re.sub(r'(?m)^  <(?:C Cdel |GND \* 1 3660 |3660 (?:1018|1146) ).*\n','',s)
    s=s.replace('BtStart 通过片外 470 pF 等待，随后发出 go。','IcWait 使用片上 MIM 计时，随后发出 go。')
    s=s.replace('14    读码等待和核心侧加热关断','14    片上计时和核心侧加热关断')
    s=s.replace('双击 Xboot 查看内部各级。','双击 Xboot，依次进入 IcMaster 和 IcWait。')
    s=s.replace('13–19    上电与欠压管理','13–19    片上电源管理')
    s=s.replace('上电与自主读码','上电与片上计时')
    s=s.replace('核心欠压与恢复','双路欠压与恢复').replace(CONFIG['core'][3],'320 ms 加热电源再降至 2.80 V。')
    c=setup(key)
    if key in ('cross','abort'):
        x=sources(key,c)
        for k in ('VDD','VHH'):s=gc.putv(s,k,x[k.lower()])
    s=re.sub(r'tran \S+ \S+ 0 \S+ uic',f'tran 12u {c.stop} 0 12u uic',s)
    s=s.replace(gt.OPTS,gt.OPTS.replace('reltol=1e-4','reltol=1.5e-4')+' itl4=100 chgtol=2e-14')
    z=UPage(n);z.txt(3602,1052,'waitn',11,teal);z.txt(3602,1097,'片上计时',11,teal);z.txt(3602,1140,'无需外接',11,teal)
    z.txt(3602,1183,'延时电容',11,teal)
    s=s.replace('</Paintings>',emit(z.t)+'</Paintings>')
    if key=='abort':
        from timestep_u import refine
        s=refine(s)
    from event_grid import OPTIONS,inline
    if n in OPTIONS:s=inline(s,n)
    assert 'Cdel' not in s and '470 pF' not in s and 'Vpgd' not in s and 'IcBoot.sch' in s and '3660 ' not in s
    save(n+'.sch',s)
def ic_plots(key):
    if key in ('main','quiet'):return
    if key=='window':
        from heatview import complete
        return complete()
    if key=='tuned':
        from divview import tuned_sheet
        return tuned_sheet()
    if key=='extended':
        from rampview import slowplots
        return slowplots()
    n=IC_TOP[key];y=VY;h=VH;a='0 0.00016 0.0008';b='0.0003 0.00007 0.00065';c='0 0.03 0.155'
    p='-2 8 38';e='-100 25 25';fine='-4 1 2'
    if key=='start':
        title='片上计时    /    自主读码与锁定'
        note='片上计时电容为 84 × 84 µm。pgd、valid 和相位进入 ±1° 分别代表供电、数据和锁定状态。'
        charts=[('双路电源',a,h,'VDD, VH (V)',['vdd','vh']),
                ('电源有效与片上积分电压',a,y,'PGD, waitn (V)',['pgd','waitn']),
                ('开始读码与数据有效',b,y,'go, valid (V)',['go','valid']),
                ('片选与加载完成',b,y,'CSB, done (V)',['csb','done']),
                ('高温码与实际控制码',b,'0 2 10','Hot, active',['_khot','_kact']),
                ('核心和加热侧钳位',b,h,'safe, brake (V)',['safe','brake']),
                ('加热功率',c,p,'Power (mW)',['_heatmw']),
                ('相位偏离 90°',c,e,'Error (deg)',['_errdeg']),
                ('锁定精度','0.08 0.015 0.155',fine,'Error (deg)',['_errdeg'])]
    elif key=='cross':
        title='双路跌落    /    两次独立复位与重新锁定'
        note='160 ms 核心降至 1.71 V，320 ms 加热电源降至 2.80 V。各自恢复后重新读码。时间单位为秒。'
        t1='0.15999 0.00001 0.16005';t2='0.31999 0.00001 0.32005'
        r1='0.16199 0.00014 0.16283';r2='0.32199 0.00014 0.32283'
        AX='0 0.08 0.48'
        charts=[('核心电源跌落',t1,VX,'VDD (V)',['vdd']),
            ('撤销供电有效与加热关断',t1,h,'PGD, brake (V)',['pgd','brake']),
            ('核心恢复后重新读码',r1,y,'CSB, valid (V)',['csb','valid']),
            ('加热电源跌落',t2,'2.7 0.15 3.45','VH (V)',['vh']),
            ('主钳位与加热侧钳位',t2,h,'safe, brake (V)',['safe','brake']),
            ('加热电源恢复后重新读码',r2,y,'CSB, valid (V)',['csb','valid']),
            ('加热功率',AX,p,'Power (mW)',['_heatmw']),
            ('相位偏离 90°',AX,e,'Error (deg)',['_errdeg']),
            ('最后一次锁定','0.4 0.016 0.48',fine,'Error (deg)',['_errdeg'])]
    elif key=='reboot':
        title='深度掉电    /    核心先关与冷重启'
        note='核心断电 510 ms，加热电源延后关断。重新供电后按完整时序读取、校验和锁定。'
        td='0.16099 0.00001 0.16105';tr='0.6711 0.00016 0.67206';ax='0 0.16 0.84'
        charts=[('两路关断顺序','0.1609 0.00018 0.1618',h,'VDD, VH (V)',['vdd','vh']),
            ('复位与加热侧关断',td,h,'PGD, brake (V)',['pgd','brake']),
            ('掉电时的加热功率',td,p,'Power (mW)',['_heatmw']),
            ('上电与重新计时',tr,y,'PGD, waitn (V)',['pgd','waitn']),
            ('重新读取和校验',tr,y,'CSB, valid (V)',['csb','valid']),
            ('高温码与实际控制码',tr,'0 2 10','Hot, active',['_khot','_kact']),
            ('完整加热过程',ax,p,'Power (mW)',['_heatmw']),
            ('相位偏离 90°',ax,e,'Error (deg)',['_errdeg']),
            ('重启后锁定','0.75 0.016 0.83',fine,'Error (deg)',['_errdeg'])]
    elif key in ('bad','standby','hotfast','abort'):
        title='片上计时    /    '+CONFIG['interrupt' if key=='abort' else key][1]
        full='0 0.03 0.15'
        both=('供电有效与计时放行',a,y,'PGD, go (V)',['pgd','go'])
        block=('核心和加热侧钳位',a,h,'safe, brake (V)',['safe','brake'])
        if key=='abort':
            note='518 µs 起将核心电源降到 1.71 V。检查半帧作废，恢复后重读和闭环锁定。'
            d='0.00048 0.000012 0.000552';r='0.00084 0.0001 0.00144'
            charts=[('中断时的供电和片选',d,y,'PGD, CSB (V)',['pgd','csb']),
                    ('未完成的串行时钟',d,y,'SCK (V)',['sck']),
                    ('第一次数据无效',d,h,'valid, brake (V)',['valid','brake']),
                    ('恢复后重新计时',r,y,'PGD, waitn (V)',['pgd','waitn']),
                    ('重新读取和校验',r,y,'CSB, valid (V)',['csb','valid']),
                    ('高温码与控制码',r,'0 2 10','Hot, active',['_khot','_kact']),
                    ('加热功率',full,p,'Power (mW)',['_heatmw']),
                    ('相位偏离 90°',full,e,'Error (deg)',['_errdeg']),
                    ('锁定精度','0.08 0.015 0.155',fine,'Error (deg)',['_errdeg'])]
        if key=='hotfast':
            note='核心用 100 ns 降至 0 V，3.3 V 保持。检查加热栅极与积分节点放电。本图不验证重新上电。'
            d='0.159999 0.000001 0.160001';r='0.159998 0.000002 0.160006'
            charts=[('核心快速断电',d,h,'VDD, VH (V)',['vdd','vh']),
                    ('供电与数据许可',d,y,'PGD, valid (V)',['pgd','valid']),
                    ('两路钳位启用顺序',r,h,'safe, brake (V)',['safe','brake']),
                    ('加热栅极和积分节点',r,y,'ctrl, capx (V)',['ctrl','capx']),
                    ('加热关断',r,p,'Power (mW)',['_heatmw']),
                    ('完整加热波形','0 0.03 0.18',p,'Power (mW)',['_heatmw'])]
        if key in ('standby','bad'):
            note=' '.join(CONFIG[key][2:])
            d='0 0.01 0.05' if key=='bad' else '0 0.002 0.01'
            charts=[('双路电源',a,h,'VDD, VH (V)',['vdd','vh']),both,
                    ('片选与串行时钟',a,y,'CSB, SCK (V)',['csb','sck']),
                    ('校验故障与数据有效',a,y,'fault, valid (V)',['fault','valid']),block,
                    ('加热功率',d,p,'Power (mW)',['_heatmw'])]
    gt.graph(n,title,'TT，70 ℃    /    实线为前者，虚线为后者    ·    时间单位为秒',[(f'{i+1:02}    '+p[0],*p[1:]) for i,p in enumerate(charts)],note)
def gen(key,run=False):
    n=IC_TOP[key]
    ic_top(key);ic_plots(key)
    sn.sp=Capture(n)
    qrun(n,run)
if __name__=='__main__':
    waitcell()
    for k in sys.argv[1:]:
        if k=='--run':continue
        gen(k,'--run' in sys.argv)

