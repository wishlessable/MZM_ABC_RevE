"""Run the current editable sheets, keeping the released result archive intact."""
from uwork import *
from qsim import Capture
import datetime,threading,time
class ConsoleRun(Capture):
    """Keep each job's progress with its own output. Do not change the deck."""
    def __init__(self,n,folder):
        super().__init__(n)
        self.folder=folder
    @staticmethod
    def show_time(path,elapsed):
        try:
            with path.open('rb') as data:
                data.seek(max(path.stat().st_size-65536,0))
                values=re.findall(rb'Reference value\s*:\s*([+\-.0-9eE]+)\s',data.read())
            v=float(values[-1])*1e3 if values else None
        except (ValueError,OSError):
            v=None
        h,s=divmod(int(elapsed),3600);m,s=divmod(s,60)
        when=f'瞬态时间约 {v:.6f} ms' if v is not None else '等待求解器输出首批时间点'
        print(f'已运行 {h:02d}:{m:02d}:{s:02d}    {when}',flush=True)
    def run(self,argv,*args,**kw):
        if argv[0]!=str(NG):return sp.run(argv,*args,**kw)
        assert kw.pop('capture_output')
        kw['timeout']=12000
        out=self.folder/'ngspice.progress'
        err=self.folder/'ngspice.stderr'
        done=threading.Event()
        t=time.monotonic()
        def report():
            pause=7
            while not done.wait(pause):
                self.show_time(out,time.monotonic()-t)
                pause=30
        with out.open('wb') as f,err.open('wb') as g:
            print('ngspice 正在计算。读码及开关边沿处步长很小，显示的瞬态时间有时会保持不变。',flush=True)
            worker=threading.Thread(target=report,daemon=True)
            worker.start()
            try:p=sp.run(argv,*args,stdout=f,stderr=g,**kw)
            finally:done.set();worker.join()
        p.stdout=out.read_bytes()
        p.stderr=err.read_bytes()
        return p
choices=[
 ('UvWatch','双路欠压与复位'),
 ('IcTimer','片上计时与 470 pF 对照'),
 ('BiasIC_Start','片上计时与完整读码'),
 ('BiasIC_Trip','核心和加热电源先后跌落'),
 ('BiasIC_Reset','核心先关与冷启动'),
 ('UvSlope','双路门限慢扫'),
 ('UvWait','慢上电，330 pF 与 470 pF'),
 ('BiasUV_Start','外接电容正常启动'),
 ('BiasUV_Core','外接电容核心欠压'),
 ('BiasUV_Heat','外接电容加热欠压'),
 ('BiasUV_Reset','外接电容完整重启'),
 ('BiasUV_Abort','外接电容读码中断'),
 ('BiasUV_Bad','外接电容校验错一位'),
 ('BiasUV_Hot','外接电容核心快速掉电'),
 ('BiasUV_Low','外接电容上电不足'),
 ('BiasIC_Abort','片上计时与读取中断'),
 ('BiasIC_Bad','片上计时与错码保护'),
 ('BiasIC_Hot','片上计时与核心快速断电'),
 ('BiasIC_Low','片上计时与电压不足'),
 ('IcRamp','5 ms 慢上电的两种计时电容'),
 ('BiasIC_Ramp','5 ms 慢上电完整闭环'),
 ('UvTune','低温核心门限比较'),
 ('BiasIC_Margin','核心取样补偿 B 完整闭环'),
 ('UvFast','快速掉电选配支路与 B 版对照'),
 ('UvWindow','低温加热侧门限 B 与 C 对照'),
 ('BiasIC_Window','方案 C 加热电源低端闭环'),
 ('IcKick','C 与 C2 计时器开关瞬态'),
 ('BiasIC_Quiet','方案 C2 加热电源低端闭环'),
 ('BiasIC_Main','方案 C2 双路欠压与恢复')]
def show():
    print('Qucs-S   /   MZM 电源监测与欠压复位\n')
    for j,(key,title) in enumerate(choices,1):print(f'{j:2}   {key:17}  {title}')
    print(f'\n{len(choices)+1}   只检查本机路径和文件\n{len(choices)+2}   只读检查 C2 主图已保存的波形，不重跑\n 0   退出\n')
def check():
    paths=[NG,Q,MODEL/'cmn018_assp_v1d3_usage.l',MODEL/'cmn018_assp_v1d3.l',dr.LIB/'TSMC18.lib',dr.LIB/'MZMTemp.lib',dr.LIB/'MZMUVLO.lib',PROJECT/'BtExtEE.inc']
    paths+=[PROJECT/(k+e) for k,_ in choices for e in ('.sch','.dpl')]
    chart={p.name for p in paths}
    paths += [PROJECT/p.name for p in SNAP.glob('*.sch')if p.name not in chart]
    for p in paths:
        if not p.is_file():raise FileNotFoundError(p)
    vv=[p.name for p in paths if p.parent==PROJECT and p.read_bytes()!=(SNAP/p.name).read_bytes()]
    print('已找到 Qucs-S、ngspice、TSMC18 库与全部入口。')
    print('工程位置',PROJECT)
    print('与基线不同的工程文件',vv)
def run_current(n):
    if n not in [a for a,b in choices]:raise KeyError(n)
    # New previews and SPICE results go to the run directory. The user's editable
    # .sch/.dpl files are only read. The generated data file in QucsWorkspace is refreshed.
    out=D/'reruns'/datetime.datetime.now().strftime('%Y%m%d_%H%M%S_%f')
    out.mkdir(parents=True,exist_ok=False)
    data=PROJECT/(n+'.dat.ngspice')
    if data.is_file():shutil.copy2(data,out/(data.name+'.before'))
    for f in (PROJECT/'BtExtEE.inc',PROJECT/(n+'.sch'),PROJECT/(n+'.dpl')):
        shutil.copy2(f,out/f.name)
    print('本次结果',out,flush=True)
    print('将读取工作区中已保存的图，更新同名数据集。闭环仿真比独立监测图耗时长。',flush=True)
    sn.sp=ConsoleRun(n,out);sn.PREVIEW=out;sn.SNAP=out;nat.D=out;nat.SNAP=out
    # Resolve the user's own current sub-sheets too. Keep a record of the input.
    for f in PROJECT.glob('*.sch'):
        if f.name!=n+'.sch' and f.name.startswith(('Bt','Ic','Uv','Temp')):shutil.copy2(f,out/f.name)
    d=sn.run_export(n,again=True)
    for e in ('.sch','.dpl'):nat.render(n,e)
    tt=next(v for k,v in d.items() if k.endswith('.time'))
    print('完成',n,'数据点',len(tt),'终点',tt[-1]*1e3,'ms。请在 Qucs-S 中重新打开同名 .dpl。')
    if n.startswith(('BiasUV_', 'BiasIC_')):
        from readback_u import check_saved
        ok,_,_=check_saved(n,out)
        if not ok:print('求解结果已保存。原用例的判据未全部通过，请查看本次目录中的读码与关断复核。')
    return out
def main():
    if len(sys.argv)>1:x=sys.argv[1]
    else:
        show();x=input('请选择序号或输入图名  ').strip()
    if x in ('0',''):return
    if x in (str(len(choices)+1),'--check'):check();return
    if x in (str(len(choices)+2),'--read'):
        from readback_u import check_saved
        name=sys.argv[2] if x=='--read' and len(sys.argv)>2 else 'BiasIC_Main'
        check_saved(name)
        return
    if x.isdigit() and 1<=int(x)<=len(choices):x=choices[int(x)-1][0]
    run_current(x)
if __name__=='__main__':main()

