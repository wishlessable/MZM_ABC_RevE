"""Create a separate editable project from the C2 archive.
Only the last PMOS of each comparator, the two-rail gate, the rawok buffer PMOS
and a PRIVATE timer NAND have new W. Verify the Qucs-S export down to each terminal.
"""
from main_resolution import *
from drive_guard import VAR
from pair_control import evaluate
from uwork import nat,sn
from pathlib import Path
import shutil,subprocess as sp
STAGE=D/'CandidateD';PRD=PROJECT.parent/'MZM_ABC_UVLO_D_prj'
SD=STAGE/'Qucs';PD=STAGE/'preview';TRIAL=STAGE/'runs'
SWAP={'BiasIC_Main':'BiasIC_Drive','BiasIC_Quiet':'BiasIC_DLow','IcWait2':'IcWaitD','IcMaster2':'IcMasterD',
      'IcBoot2':'IcBootD','UvCmp':'UvCmpD','UvBoth':'UvBothD','UvGuardC':'UvGuardD'}
TOP=['BiasIC_Drive','BiasIC_DLow']
WIDTH={'UvCmpD':{'MB3P':(4,2036,653)},
       'UvBothD':{'MC':(.4,227,326),'MH':(.4,502,326),'MK':(.4,227,559),'ML':(.4,227,725),'MBufP':(6,787,326)},
       'IcNandD':{'Mgp0':(.6,500,324),'Mgp1':(.6,830,324),'Mgn0':(.6,500,534),'Mgn1':(.6,500,689)}}
assert VAR['D']==(4,.4,.6,1,6,1)
def config(folder=PD,project=PRD):
    def command(*params):
        p=sp.run([str(Q),*params],cwd=project,creationflags=sp.CREATE_NO_WINDOW,capture_output=True,timeout=180)
        msg=(p.stdout+p.stderr).decode('utf8','replace')
        if p.returncode or re.search(r'failed|error|aborted|fatal',msg,re.I):raise RuntimeError(msg[-1950:])
        return msg
    nat.PR=project;nat.D=folder;nat.SNAP=SD;nat.qucs=command
def safe_file(dest,b):
    assert any(p in dest.resolve().parents for p in [PRD,STAGE])
    if dest.is_file() and dest.read_bytes()!=b:
        raise FileExistsError('Kept different pre-existing file: '+str(dest))
    if not dest.is_file():dest.write_bytes(b)
def store_file(fn,b):
    if isinstance(b,str):b=b.encode('utf-8')
    assert Path(fn).name==fn
    for folder in (SD,PRD):safe_file(folder/fn,b)
def mesh(s,orig):
    v=next(z for z in source_of(orig).splitlines() if z.startswith('Vlocalmesh '))
    assert s.count(v)==1
    if orig=='BiasIC_Main':
        x=next(z for z in near_primary('base5').splitlines() if z.startswith('Vlocalmesh '))
    else:
        pts={int(round(float(t)*1.e6))for t in re.findall(r' ([0-9.]+)u [01]',v)}
        assert len(pts)==v.count('u ')
        assert len(pts)>100
        for start in (502,162415):
            pts.update(range(start*1000000,(start+60)*1000000+1,5000))
        terms=[f'{t//1000000}.{t%1000000:06d}'.rstrip('0').rstrip('.')+'u '+str(1-j%2) for j,t in enumerate(sorted(pts))]
        x='Vlocalmesh isolated_grid 0 PWL(0 0 '+' '.join(terms)+')'
    return s.replace(v,x)
def changed(orig,ext='.sch',nand=False):
    name='IcNandD' if nand else SWAP[orig]
    s=(SNAP/(orig+ext)).read_text('utf8').replace(PROJECT.name,PRD.name)
    for a,b in SWAP.items():s=s.replace(a,b)
    if nand or orig=='IcWait2':s=s.replace('BtNd2','IcNandD')
    s=s.replace('方案 C2','方案 D').replace('双路门限补偿','比较器输出级调整')
    s=s.replace('02    连续时间比较器','02    连续时间比较器    /    D')
    s=s.replace('03    双路放行与快速复位','03    双路放行与快速复位    /    D')
    s=s.replace('两路比较器采用相同尺寸。','末级 MB3P 的宽度为 4 µm。')
    s=s.replace('两路均通过时，x 为低，rawok 为高。','四管判定门宽 0.4 µm，MBufP 宽 6 µm。')
    s=s.replace('计时开关瞬态抑制    /    IcWaitD','计时器与专用复位门    /    IcWaitD')
    s=s.replace('恢复时重新完成一轮计时。','Xrn 为专用的 0.6 µm 与非门。')
    s=s.replace('IcWaitD 的 MStop 已缩窄，foot 增加 MIM。','IcWaitD 的 Xrn 仅用于计时，不改串行主控。')
    if nand:s=s.replace('并联 PMOS 上拉，串联 NMOS 下拉。尺寸为 W / L，单位 µm。','仅用于 IcWaitD 内的 Xrn。四只管的 W / L 为 0.6 / 0.36 µm。')
    if ext=='.sch':
        for key,(w,x,y)in WIDTH.get(name,{}).items():
            line=next(z for z in s.splitlines() if '<Lib '+key+' 'in z)
            label=next(z for z in s.splitlines() if f'<Text {x} {y} ' in z)
            assert '"2u" 0 "0.36u"'in line and '"2 / 0.36"'in label
            s=s.replace(line,line.replace('"2u" 0 "0.36u"',f'"{w:g}u" 0 "0.36u"'))
            s=s.replace(label,label.replace('"2 / 0.36"',f'"{w:g} / 0.36"'))
        if name in TOP:s=mesh(s,orig)
    assert not re.search(r'\b'+orig+r'\b',s) and PROJECT.name not in s,(orig,ext)
    return name,s
def create():
    for f in (STAGE,SD,PD,PRD,TRIAL):f.mkdir(exist_ok=True)
    store_file('BtExtEE.inc',(SNAP/'BtExtEE.inc').read_bytes())
    for orig in [*SWAP,'BtNd2']:
        for e in (['.sch','.dpl'] if SWAP.get(orig)in TOP else ['.sch']):
            n,s=changed(orig,e,orig=='BtNd2')
            store_file(n+e,s)
    seen=set()
    def closure(n):
        assert Path(n).name==n and n.endswith('.sch')
        if n in seen:return
        seen.add(n)
        if not (SD/n).is_file():store_file(n,(SNAP/n).read_bytes())
        s=(SD/n).read_text('utf8')
        assert (SD/n).read_bytes()==(PRD/n).read_bytes()
        for f in re.findall(r'(?m)^  <Sub [^"]+"(.*?)"',s):closure(f)
    for n in TOP:closure(n+'.sch')
    for n in ('UvGuardC','IcWait2'):closure(n+'.sch')
    assert all((PRD/(n+'.sch')).is_file()for n in [*SWAP.values(),'IcNandD'])
    assert (SD/'BtNd2.sch').read_bytes()==(SNAP/'BtNd2.sch').read_bytes()
    print('Separate project',PRD,len(seen),'sheets',flush=True)
def macros(s):
    sub={};other=[];k=None
    for line in s.splitlines():
        t=line.strip()
        if not t or t.startswith('*'):continue
        if t.startswith('.SUBCKT '):
            assert k is None
            k=t.split()[1]
            assert k not in sub
            sub[k]=[]
        if k is None:other.append(t)
        else:
            sub[k].append(t)
            if t.startswith('.ENDS'):k=None
    assert k is None
    return sub,other
def ref_for(n):
    return next(a for a,b in SWAP.items() if b==n)
def verify_export(n,s):
    orig=ref_for(n)
    src=source_of(orig)
    a,top=macros(mesh(src,orig));b,actual=macros(s)
    assert len(b)==len(a)+1,(len(b),len(a))
    def replace(k):
        for old,new in SWAP.items():k=k.replace(old,new)
        return k
    assert list(map(replace,top))==actual,(n,'top level contents')
    a['IcNandD']=[r.replace('BtNd2','IcNandD') for r in a['BtNd2']]
    diff=[]
    for key,lines in a.items():
        target=replace(key)
        expected=[]
        for r in lines:
            t=replace(r)
            if key=='IcWait2':t=t.replace('BtNd2','IcNandD')
            for inst,(w,*_)in WIDTH.get(target,{}).items():
                if t.startswith('X'+inst+' '):
                    assert ' W=2U L=0.36U'in t
                    diff.append((target,inst,w))
                    t=t.replace(' W=2U L=0.36U',f' W={w:g}U L=0.36U')
            expected.append(t)
        assert expected==b[target],(target,[(x,y)for x,y in zip(expected,b[target])if x!=y][:2])
    assert len(diff)==10 and a['BtNd2']==b['BtNd2']
    assert s.count('Xrn vp late pgd gob IcNandD')==1
    print(n,'widths',len(diff),'in definitions, original SPI logic and top level intact',flush=True)
    return diff
def export(n):
    config()
    s=nat.export(n)
    verify_export(n,s)
    return s
def render(n):
    config()
    nat.render(n,'.sch')
    if (PRD/(n+'.dpl')).exists() and (PRD/(n+'.dat.ngspice')).exists():nat.render(n,'.dpl')
def run(n,check=False):
    src=(PD/(n+'_export.cir')).read_text('utf8')
    verify_export(n,src)
    assert (SNAP/'BtExtEE.inc').read_bytes()==(SD/'BtExtEE.inc').read_bytes()==(PRD/'BtExtEE.inc').read_bytes()
    k,stop=('main',.48)if n==TOP[0] else ('quiet',.325)
    q,u=evaluate(n,src,TRIAL,check,k,limit=14400,tag='D Qucs-S',expected=stop)
    write('results/'+n.lower()+'_status.csv',[q])
    return q,u
def install(n):
    q,u=run(n,True)
    assert q['passed']
    config()
    rawfile=TRIAL/(n+'_run.raw')
    names,a,head=sn.parse_raw(rawfile)
    body=sn.serialize({'run':(names,a,head)})
    store_file(n+'.dat.ngspice',body.replace('\n','\r\n').encode('ascii'))
    del body
    data=nat.parse(n);assert len(data)==len(names)
    for j,key in enumerate(names):
        z='run.'+('tran.'if j else '')+key
        assert np.allclose(data[z],a[:,j],rtol=2e-12,atol=1.e-15),z
    print('Compared full Qucs dataset against original ngspice points',a.shape,flush=True)
    render(n)
if __name__=='__main__':
    if sys.argv[1]=='prepare':
        create()
        for n in TOP:export(n)
    elif sys.argv[1]=='render':
        for n in sys.argv[2:]or [*SWAP.values(),'IcNandD']:render(n);print('rendered',n,flush=True)
    elif sys.argv[1]=='simulate':run(sys.argv[2],'--check'in sys.argv)
    elif sys.argv[1]=='install':install(sys.argv[2])

