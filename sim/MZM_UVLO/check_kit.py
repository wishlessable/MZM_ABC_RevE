# -*- coding: utf-8 -*-
"""Preflight using only the Python standard library. Does not load process models,
modify the Qucs workspace or attempt a transient. --record traces local project
imports during packaging; ordinary use reads the release-time inventory only."""
from pathlib import Path
import csv,sys,os,hashlib,shutil,re
ROOT=Path(__file__).resolve().parent
OUTPUT=ROOT.parent
LIVE=OUTPUT.parent/'workspace'/'MZM_ABC_UVLO_D_prj'
BIN=Path(r'C:\Users\__WINUSER__\Desktop\design\tools\Qucs-S-26.2.0')
DATA=ROOT/'results'/'rerun_kit.csv'
def sha(f):
    o=hashlib.sha256()
    with f.open('rb')as fp:
        for z in iter(lambda:fp.read(1024*1024),b''):o.update(z)
    return o.hexdigest()
def capture():
    assert __name__=='__main__'
    files=set()
    def opened(event,args):
        if event!='open' or not isinstance(args[0],str)or args[0].startswith('<'):return
        p=Path(os.path.abspath(args[0]))
        if OUTPUT in p.parents and p.suffix.lower()in ('.cir','.lib','.inc','.csv','.json','.sch','.dpl'):files.add(p)
    sys.addaudithook(opened)
    import rerun_d,pin_sheet,size_sheet,span_verify,rail_sheet,en_verify
    assert LIVE==rerun_d.PRD and BIN/'bin'/'qucs-s.exe'==rerun_d.Q
    # Read-only dispatch exercises all result decoders. No model archive is copied.
    for key,obj in list(sys.modules.items()):
        path=getattr(obj,'__file__',None)
        if not path or path.startswith('<'):continue
        f=Path(path).resolve()
        if f.suffix=='.py'and OUTPUT in f.parents:files.add(f)
    files.add(ROOT/'rerun_d.cmd')
    entries=[]
    for f in sorted(files):
        assert f.is_file() and OUTPUT in f.parents
        kind='helper' if f.suffix in ('.py','.cmd') else 'reference'
        entries.append((kind,f.relative_to(OUTPUT).as_posix(),f.stat().st_size,sha(f)))
    with DATA.open('w',encoding='utf-8-sig',newline='')as out:
        writer=csv.writer(out);writer.writerow(['kind','from_output','bytes','sha256']);writer.writerows(entries)
    print('已记录复跑依赖。',len(entries))
def check(verbose=True,strict=False):
    from importlib.util import find_spec
    with DATA.open(encoding='utf-8-sig',newline='')as fp:r=list(csv.DictReader(fp))
    lost=[];diff=[];required=set()
    groups=set()
    for q in r:
        f=(OUTPUT/q['from_output']).resolve()
        if OUTPUT not in f.parents:raise ValueError(q['from_output'])
        groups.add(Path(q['from_output']).parts[0])
        if not f.is_file():lost.append(f)
        elif f.stat().st_size!=int(q['bytes'])or sha(f)!=q['sha256']:diff.append(f)
    tool=[BIN/'bin'/x for x in ['qucs-s.exe','ngspice_con.exe']]
    tool+=[BIN/'share'/'qucs-s'/x for x in ['spicelibrary/spdt.cir','xspice_cmlib/include/ngspice_mathfunc.inc']]
    model=Path.home()/'QucsWorkspace'/'models'/'TSMC18'
    required.update(tool+[model/x for x in ('cmn018_assp_v1d3_usage.l','cmn018_assp_v1d3.l')])
    required.update(LIVE/f.name for f in (ROOT/'CandidateD'/'Qucs').iterdir()if f.suffix in ('.sch','.dpl','.inc'))
    paths=set()
    for f in list(required):
        if not f.is_file()or f.suffix!='.sch':continue
        s=f.read_text('utf8')
        for lib in re.findall(r' <Lib [^"]+"([^"]+)"',s):
            paths.add(Path(lib+'.lib'))
        for child in re.findall(r' <Sub [^"]+"([^"]+)"',s):required.add(LIVE/child)
    required.update(paths)
    for f in sorted(required):
        if not f.is_file():lost.append(f)
    if find_spec('numpy')is None:lost.append('Python 包 numpy')
    if not shutil.which('pdftoppm') and verbose:print('提示：未检测到 pdftoppm，render 将改为保留 PDF 预览（不影响仿真与数值复核）。')
    if verbose:
        print('本机复跑检查   /   '+str(LIVE))
        print('本地脚本和输入文件',len(r),'份，涉及',len(groups)-1,'个此前工程目录。另查 Qucs-S、ngspice、库文件、图纸和预览工具。')
        for x in lost:print('缺少',x)
        for x in diff:print('与归档版本不同',x)
        if not lost:print('文件和命令均可找到。')
        print('若只看结果，可用 CandidateD\\便携波形.html，不必启动求解器。')
    if strict:
        assert len(paths)==3 and not lost and not diff and len(groups)==10,(paths,lost,diff,groups)
    return not lost
if __name__=='__main__':
    if '--record'in sys.argv:capture()
    if not check(strict='--strict'in sys.argv):raise SystemExit(2)

