"""Candidate D. Run saved Qucs-S sheets from a dated private copy.
Preserve user edits and old results. Install the simulation output only on successful completion.
"""
from pathlib import Path
import datetime,shutil,sys,os,io,contextlib
if __name__=='__main__' and sys.argv[1:2] in (['7'],['--check']):
    from check_kit import check
    if not check():raise SystemExit(2)
from d_project import D,PRD,SD,PD,TRIAL,STAGE,NG,Q,MODEL,nat,sn,config,edge,digest,np,raw,write
from rerun_u import ConsoleRun
from readback_u import parsed,evaluate
names={'UvCompareD':'C2 与 D 同屏，比较 OC 上冲、PGD 与 GO',
       'IcRampD':'5 ms 慢上电，比较 9 只和 18 只 MIM',
       'BiasIC_Drive':'标称供电，核心与加热电源各欠压一次',
       'BiasIC_DLow':'加热侧 3.135 V 启动、掉压和恢复',
       'BiasIC_DRamp':'双组电容慢上电完整闭环',
       'IcPermitD':'分段供电，比较自主启动和增加就绪门'}
if (PRD/'BiasIC_EN.sch').is_file():names['BiasIC_EN']='上游就绪、自动读码与预告掉电完整闭环'
menu={str(i if i<=5 else i+2):n for i,n in enumerate(names,1)}
if (PRD/'IcWindowD.sch').is_file():
    names['IcWindowD']='相同终值下比较 10 ns 和 100 ns 电源回落'
    menu['10']='IcWindowD'
if (PRD/'IcPinD.sch').is_file():
    names['IcPinD']='上游就绪撤销，主动拉低与断开驱动对照'
    menu['11']='IcPinD'
extra_menu=[('12','IcSizeD','相同供电下的两组比较器尺寸与真欠压对照'),
            ('13','BiasIC_DSpan','低端启动，1.818 V 回到 1.782 V 的整机闭环'),
            ('14','BiasIC_DWide','低端启动，1.890 V 回到 1.782 V 的整机闭环'),
            ('15','BiasIC_WWide','W 版对照，1.890 V 回到 1.782 V 的整机闭环')]
for idx,n,label in extra_menu:
    if (PRD/(n+'.sch')).is_file():
        names[n]=label
        menu[idx]=n
ref={'BiasIC_Drive':'BiasIC_Main','BiasIC_DLow':'BiasIC_Quiet','BiasIC_DRamp':'BiasIC_Ramp'}
def brief(n,d):
    if n in ref:
        ok,msg=evaluate(ref[n],d)
        msg[0]=msg[0].replace(ref[n],n)
        return ok,msg
    t=d['time_s']
    lines=[f'{n}    {len(t):,} 点    终点 {t[-1]*1000:g} ms']
    def ev(k,up=True):return edge(t,d[k],.945,up)
    try:
        if n=='IcPermitD':
            assert abs(t[-1]-.00401)<1e-10
            a,b=ev('go1'),ev('go2')
            c=ev('go2',False)
            ra=ev('ready')
            assert len(a)==1 and len(b)==len(c)==len(ra)==2
            assert a[0]<.0016 and max(d['go2'][t<.001710])<.1
            wait=(b-ra)*1e6
            assert min(wait)>100 and .00295<c[0]<.0029501
            assert np.interp(.002955,t,d['ct2'])<.01 and .0039995<c[1]<.004
            assert len(ev('go1',False))==1 and ev('go1',False)[0]>.004
            lines.extend([f'  自主启动 {a[0]*1e6:.3f} µs    受控启动 {b[0]*1e6:.3f} µs',
                    f'  首次等待 {wait[0]:.3f} µs    重新等待 {wait[1]:.3f} µs',
                    f'  掉电前 {(.004-c[1])*1e9:.3f} ns 撤销读码许可'])
        elif n=='IcPinD':
            from pin_sheet import evaluate as pin_eval
            a,b=pin_eval(d)
            lines.extend([f"  主动驱动在 {a['go_ns']:.3f} ns 后关闭，断开驱动在 {b['go_ns']:.3f} ns 后关闭",
               f"  发出撤销命令 500 ns 后，GO 分别为 {a['go_at500_V']:.4f} 和 {b['go_at500_V']:.4f} V"])
        elif n=='IcSizeD':
            from size_sheet import evaluate_w
            z=evaluate_w(d)
            assert [p['drops']for p in z]==[1,0]
            for p in z:
                lines.append(f"  {p['path']}    回落时 GO 中断 {p['drops']} 次，1.71 V 欠压时在 {p['uv_delay_us']:.3f} µs 撤销")
        elif n in ('BiasIC_DSpan','BiasIC_DWide','BiasIC_WWide'):
            from span_verify import inspect_span
            q,_=inspect_span(d,n,1.818 if n=='BiasIC_DSpan'else 1.89)
            assert q['reviewed'] and q['read_verified']
            if n=='BiasIC_DSpan':assert q['continuous']
            lines.extend([f"  时钟 {q['SCK']}    读回 {q['words']}    首次锁定 {q['lock1_ms']:.3f} ms",
                    f"  许可中断 {q['trip_count']} 次    末段相位偏差 {q['final_error_deg']:.3f}°",
                    '  回落导致重新读码，属于误复位。' if q['reloaded'] else '  全程未重新触发读码。'])
            if q['reloaded']:
                lines.append(f"  GO 撤销 {q['go_out_us']:.2f} µs    最大相位偏差 {q['peak_after_deg']:.3f}°")
                if q['relock_ms']is None:lines.append('  结束时尚不能确认恢复锁定。')
                else:lines.append(f"  从回落到重新锁定用时 {q['relock_ms']:.3f} ms。")
                return True,lines+['已核对读帧和数据完整性。本次回落未能维持连续偏置。']
            lines.append(f"  回落后最大相位偏差 {q['peak_after_deg']:.3f}°。")
        elif n=='IcWindowD':
            from rail_sheet import evaluate_rail
            q=evaluate_rail(d)
            assert [r['go_drops']for r in q]==[0,0,1,0]
            for k in (0,2):
                info=q[k]
                lines.append(f"  {info['fall_ns']:>3} ns 回落，取样差最低 {info['diff_min_mV']:.3f} mV，GO 中断 {info['go_drops']} 次")
            lines.extend([f"  100 ns 情形在 {q[2]['go_delay_ns']:.3f} ns 撤销许可，持续 {q[2]['go_off_us']:.3f} µs",
                      "  1.818 V 回落到 1.782 V 的第二段，两路均保持许可。"])
        elif n=='BiasIC_EN':
            from en_verify import examine
            r,_=examine(d,n)
            lines.extend([f"  片选 {r['frame_start_us']:.3f} µs    {r['clocks']} 个时钟    数据 {r['word']}",
                          f"  校验 {r['valid_us']:.3f} µs    锁定 {r['lock_ms']:.3f} ms",
                          f"  加热降至 0.1 mW 比 VDD 起跌早 {r['heat_lead_ns']:.3f} ns"])
        elif n=='IcRampD':
            assert abs(t[-1]-.0062)<1e-10
            v=[]
            assert len(ev('pgd'))==1
            for tag in ('go1','go2'):
                a=ev(tag);assert len(a)==1 and not len(ev(tag,False))
                x=a[0]*1e6-5000;v.append(x)
                lines.append(f'  {tag}   放行 {a[0]*1e6:.3f} µs    相对升稳 {x:+.3f} µs')
            assert v[0]<100<=v[1]
            lines.append('  单组未等足 100 µs，双组符合原测试的等待条件。')
        elif n=='UvCompareD':
            assert abs(t[-1]-.0024)<1e-10
            ov=[]
            for suffix,key in [('1','C2'),('2','D')]:
                gone=ev('oh'+suffix,False);pg=ev('pg'+suffix,False);low=ev('go'+suffix,False)
                assert len(ev('go'+suffix))==len(ev('pg'+suffix))==2
                assert len(gone)==len(pg)==len(low)==1 and gone[0]<pg[0]<low[0] and not len(ev('oc'+suffix,False))
                y=1.e3*(d['oc'+suffix]-d['vdd'])
                j=(t>=gone[0]-3.e-9)&(t<=gone[0]+12.e-9)
                assert np.any(j) and max(abs(y-d['over'+suffix]))<1e-6
                ov.append(max(y[j]))
                lines.append(f'  {key}    OC 上冲 {ov[-1]:.3f} mV    OH 到 GO 撤销 {(low[0]-gone[0])*1e9:.3f} ns')
            assert 0<ov[1]<ov[0]
        else:raise KeyError(n)
    except (AssertionError,KeyError,ValueError,IndexError)as e:
        return False,lines+['未满足原工况的比较条件。请核对供电、负载、输出和仿真时长。',str(e)[:100]]
    if n in ('IcWindowD','IcSizeD','IcRampD','IcPermitD','IcPinD'):
        return True,lines+['对照结果符合原用例的判据。各支路的限制见以上读数。']
    return True,lines+['符合原用例的判据。']
def read_current(n,root=PRD,show=True):
    fp=root/(n+'.dat.ngspice')
    d,h=parsed(fp)
    snap=SD/fp.name
    same=snap.is_file() and h==digest(snap.read_bytes())
    ok,msg=brief(n,d)
    if show:
        print('与归档数据集相同。'if same else '数据集与归档不同，请按实际输入检查。')
        print('\n'.join(msg),flush=True)
    return ok,msg,h,same
def audit():
    rows=[]
    for n in names:
        ok,msg,h,same=read_current(n)
        assert ok and same,msg
        folder=TRIAL if n.startswith('BiasIC_') else PD
        e,s=brief(n,raw(n,folder));assert e and msg==s,(msg,s)
        d,_=parsed(PRD/(n+'.dat.ngspice'));v=raw(n,folder)
        assert set(v)==set(d) and all(np.allclose(v[k],d[k],rtol=2.e-12,atol=1.e-15)for k in d)
        assert all((SD/(n+ext)).read_bytes()==(PRD/(n+ext)).read_bytes() for ext in ['.sch','.dpl'])
        rows.append(dict(sheet=n,points=len(d['time_s']),n_vectors=len(d),dataset=h,raw=digest((folder/(n+'_run.raw')).read_bytes()),
            exact_summary=e and msg==s,passed=ok))
    write('results/d_readback.csv',rows)
def execute(n):
    if n not in names:raise ValueError(n)
    out=STAGE/'reruns'/datetime.datetime.now().strftime('%Y%m%d_%H%M%S_%f')
    dest=out/'saved';dest.mkdir(parents=True)
    backup=out/'previous.dat.ngspice';file=n+'.dat.ngspice'
    target=PRD/file
    if target.exists():shutil.copyfile(target,backup)
    files=list(PRD.glob('*.sch'))+[PRD/(n+'.dpl'),PRD/'BtExtEE.inc']
    for p in files:shutil.copyfile(p,out/p.name)
    shutil.copyfile(out/'BtExtEE.inc',dest/'BtExtEE.inc')
    print('正在复跑',n,'，原数据集和输入保存在',out,flush=True)
    config(out,out)
    sn.PROJECT=out;sn.SNAP=dest;sn.D=D;sn.PREVIEW=out;sn.sp=ConsoleRun(n,out)
    if n=='IcPinD':
        from pin_sheet import run_native
        run_native()
    else:sn.run_export(n,again=True)
    for ext in ('.sch','.dpl'):nat.render(n,ext)
    ok,msg,h,_=read_current(n,out,False)
    (out/'读数与复核.txt').write_text('\n'.join(msg)+'\n',encoding='utf-8-sig')
    print('\n'.join(msg))
    oldok=(target.exists()==backup.exists() and (not target.exists() or target.read_bytes()==backup.read_bytes()))
    same=all(t.exists()and t.read_bytes()==(out/t.name).read_bytes()for t in files)
    if not (same and oldok):
        print('运行期间工作区有改动，已保留工作区文件。本次数据集可在复跑目录查看。')
        return False
    if not ok:
        print('原工况的检查未通过。已保留原数据集，完整结果和截图在复跑目录中。')
        return False
    assert h==digest((dest/file).read_bytes())
    # Same-volume, atomic transfer. A second complete copy remains in the dated output.
    os.replace(dest/file,target)
    assert digest(target.read_bytes())==h
    print('工作区同名数据集已更新。重新打开 .dpl 查看波形。')
    return True
def paths():
    if sys.argv[1:2] not in (['7'],['--check']):
        from check_kit import check
        if not check():raise SystemExit(2)
    things=[Q,NG,MODEL/'cmn018_assp_v1d3_usage.l',MODEL/'cmn018_assp_v1d3.l',PRD/'BtExtEE.inc']
    things+=[PRD/p.name for p in SD.glob('*.sch')]+[PRD/(n+'.dpl')for n in names]
    for p in things:
        if not p.is_file():raise FileNotFoundError(p)
    print('已找到 Qucs-S、ngspice、模型及工程图纸。',PRD)
    edited=[p.name for p in SD.iterdir()if p.suffix in ['.sch','.dpl','.inc'] and p.read_bytes()!=(PRD/p.name).read_bytes()]
    if edited:print('与本次归档不同的文件',edited)
def main():
    if not __debug__:raise RuntimeError('请勿使用 -O 选项。')
    if len(sys.argv)>1:q=sys.argv[1]
    else:
        print('MZM 自动偏置控制    /    D 版电源管理')
        for i,n in menu.items():
            if i=='8':print(' 6    只读复核已保存图的结果\n 7    只检查文件路径')
            print(f'{i:>2}    {n:<16}  {names[n]}')
        print(' 0    退出')
        print('选原理图编号后读取当前工程，先备份再求解。完整闭环需要较长时间。')
        q=input('请选择序号或输入图名  ').strip()
    if q in ('','0'):return
    if q in ('7','--check'):return paths()
    if q=='--audit':return audit()
    if q in ('6','--read'):
        items=[sys.argv[2]] if len(sys.argv)>2 else list(names)
        result=[]
        for n in items:
            if n not in names:raise ValueError(n)
            try:result.append(read_current(n)[0])
            except (OSError,ValueError,KeyError)as e:
                print('无法读取',n,str(e)[:180]);result.append(False)
        if not all(result):raise SystemExit(2)
        return
    if q in menu:q=menu[q]
    if not execute(q):raise SystemExit(2)
if __name__=='__main__':main()

