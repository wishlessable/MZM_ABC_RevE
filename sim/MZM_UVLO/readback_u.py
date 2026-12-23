"""Read a saved Qucs-S transient directly and check the original test expectations.
No simulator call and no writes to the editable workspace. Accepts an optional sheet name.
"""
import io,re,sys,hashlib,warnings,contextlib
from pathlib import Path
import numpy as np
from edge_audit import check_edges
from event_evidence import jobs
from measure_u import PROJECT,PREVIEW,read,write,raw,inspect
from pin_metrics import cases
from counter_audit import probe

def parsed(path):
    buf=path.read_bytes()
    ts=hashlib.sha256(buf).hexdigest()
    signals={};size=0
    # Parse the numeric tables in the saved file. Do not silently substitute archived RAW.
    for m in re.finditer(rb'<(indep|dep)\s+([^\s>]+)\s+([^>]+)>([^<]+)</\1>',buf):
        name=m[2].decode('ascii')
        role=m[3].strip()
        if name=='run.time':
            assert m[1]==b'indep'
            size=int(role);key='time_s'
        elif name.startswith('run.tran.'):
            assert role==b'run.time' and m[1]==b'dep'
            key=name[len('run.tran.'):]
            if key.startswith('v(') and key.endswith(')'):key=key[2:-1]
        else:continue
        if key in signals:raise ValueError('同名向量重复，请检查数据集格式')
        with warnings.catch_warnings():
            warnings.simplefilter('error')
            signals[key]=np.fromstring(m[4],dtype=np.float64,sep=' ')
    if not size or not signals or not all(len(x)==size and np.isfinite(x).all()for x in signals.values()):
        raise ValueError('没有找到完整的 run.time 与 run.tran 瞬态数据')
    if np.any(np.diff(signals['time_s'])<0):raise ValueError('时间轴顺序异常')
    return signals,ts

def evaluate(name,d):
    if not __debug__:raise RuntimeError('请去掉 python 的 -O 或 -OO 后重试')
    key=jobs[name]
    notes=[f"{name}    {len(d['time_s']):,} 点    终点 {d['time_s'][-1]*1000:g} ms"]
    step='引脚和内部计数'
    try:
        counters=probe(name,key,require=False,data=d)
        for q in counters:
            f=q['frame'];n=q['SCK_up'];word=q['word_or_prefix']
            detail='中断' if q['partial'] else ' '.join(word[j:j+2] for j in (0,2,4)) if n==40 else '时钟数异常'
            notes.append(f"  第 {f} 段    SCK {n} 个    内部核对 {q['checked']} 次    {detail}")
            if q['first_miscount'] is not None:
                notes.append(f"    第 {q['first_miscount']} 次计数异常，实际读到 {q['observed_at_miscount']}。")
        if counters:
            reports,events=check_edges(name,PREVIEW,counters,'local',data=d)
            bad=[e for e in events if e['outside_40ns']]
            if bad:
                e=bad[0]
                notes.append(f"  发现 {len(bad)} 次不在计数窗口内的翻转，首次为 Q{e['bit']}，发生在 {e['transition_us']:.6f} µs。")
            else:
                notes.append(f"  已检查 Q0 至 Q5 的 {len(events)} 次翻转。")
            assert all(q['passed'] for q in reports)
        step='读码、复位、关断及相位'
        with contextlib.redirect_stdout(io.StringIO()):
            report,bus,locks,drops=inspect(key,True,True,d)
        step='引脚时序和预期状态'
        pins,partial,_,watts=cases(name,key,data=d)
        assert len(pins)==len(bus) and len(pins)+len(partial)==len(counters)
        notes.append(f"  VALID 上升 {report['valid_rises']} 次    FAULT 上升 {report['fault_rises']} 次")
        for q in locks:
            notes.append(f"  从 {q['reference_ms']:g} ms 起    校验 {q['valid_after_us']:.2f} µs    锁定 {q['lock_ms']:.3f} ms    末段 {q['last_phase_error_deg']:+.3f}°")
        for q in drops:
            notes.append(f"  从 {q['t0_ms']:g} ms 起    加热降到 0.1 mW 以下用时 {q['heater_100uW_us']:.3f} µs")
        if not locks:notes.append(f"  预设为禁止加热，最大加热功率 {report['max_heat_mW']:.3g} mW。")
        notes.append('符合原用例的判据。')
        return True,notes
    except (IndexError,KeyError,ValueError,AssertionError,ArithmeticError,TypeError) as exc:
        notes.append(f'未通过原用例的{step}检查。请先确认激励、记录节点和仿真时长是否改变。')
        if str(exc):notes.append(str(exc)[:190])
        return False,notes

def check_saved(name='BiasIC_Main',run_folder=None,show=True):
    if name not in jobs:raise ValueError('请指定完整偏置电路的图名')
    path=(run_folder or PROJECT)/(name+'.dat.ngspice')
    notes=['复核已保存的数据集，按原图工况判定。未调用仿真器。',str(path)]
    ident=None
    try:
        d,ident=parsed(path)
        ref=next(r for r in read('results/verified.csv')if r['sheet']==name)
        text='与随附的基线数据集相同。' if ident==ref['dataset'] else '数据集已更新。若改过工况或目标，请按新要求判断。'
        notes.append(text)
        good,log=evaluate(name,d)
        notes.extend(log)
    except (ValueError,KeyError,AssertionError,Warning,OSError,StopIteration) as e:
        good=False
        notes.append('无法复核该数据集。请确认数据集已保存，格式和节点名与原始测试相同。')
        if str(e):notes.append(str(e)[:210])
    answer='\n'.join(notes)
    if show:print(answer,flush=True)
    if run_folder is not None:
        with (run_folder/'读码与关断复核.txt').open('x',encoding='utf-8-sig')as out:
            print(answer,file=out)
    return good,answer,ident

def release_test():
    records=[]
    for name in jobs:
        ok,log,h=check_saved(name,show=False)
        print(name,ok,flush=True)
        assert ok,log
        good,comparison=evaluate(name,raw(name))
        assert good and log.splitlines()[3:]==comparison,(name,log,comparison)
        records.append(dict(name=name,same_as_raw_summary=True,dataset=h,passed=ok))
    from main_resolution import DEST
    ok,log=evaluate('BiasIC_Main',raw('Main_focus',DEST))
    print('\n'.join(log),flush=True)
    assert not ok and any('Q0' in x for x in log)
    write('results/readback.csv',records)
    print('Matched all',len(records),'schematics and flagged the failing control.')

if __name__=='__main__':
    if '--release-test' in sys.argv:release_test()
    else:
        name=sys.argv[1] if len(sys.argv)>1 else 'BiasIC_Main'
        ok,_,_=check_saved(name)
        if not ok:sys.exit(2)

