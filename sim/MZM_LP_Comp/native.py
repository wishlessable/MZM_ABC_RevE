"""Create two named copies. Never edit original schematics or the installed libraries.
Run with python -B native.py. Allow regeneration only for files this script last wrote.
"""
from matrix import *
import uuid, shutil
SNAP=D/'Qucs'
SNAP.mkdir(exist_ok=True)
names=['DualTIA_LP_RC','BiasTrim_LP_RC']
def save(name,s):
    saved=SNAP/name
    live=PR/name
    if live.exists() and live.read_text(encoding='utf8')!=s:
        if not saved.exists() or saved.read_bytes()!=live.read_bytes():
            raise FileExistsError('Local changes. Keep the revised file: '+str(live))
    saved.write_text(s,encoding='utf8')
    shutil.copyfile(saved,live)
def component_changes(s,isabc):
    s,n=re.subn(r'(?m)^(  <Lib Cf0 .*?"Cmim" 0 )"25u" 0 "25u" 0>',r'\g<1>"30u" 0 "30u" 0>',s)
    assert n==1
    s=replace(s,'<Text 45 125 11 #275790 0 "MIM 25 × 25">','<Text 45 125 11 #00776d 0 "MIM 30 × 30">')
    if isabc:
        before='  <C Cint 1 1910 690 18 -18 0 1 "1 nF"'
        rz='  <R Rz 1 1910 560 18 -19 0 1 "2.7 MOhm" 1 "26.85" 0 "0.0" 0 "0.0" 0 "26.85" 0 "european" 0>'
        s=replace(s,before,rz+'\n'+before)
        s=replace(s,'  <1910 440 1910 660 "" 0 0 0 "">','  <1910 440 1910 530 "" 0 0 0 "">\n  <1910 590 1910 660 "capx" 1930 609 38 "">')
        s=s.replace('LP   TRIM','LP   RC').replace('MZM 自动偏置控制    ·    低功耗 TIA','MZM 自动偏置控制    ·    低功耗补偿版')
        s=s.replace('1930 594 12 #ae4916 0 "积分电容"','2020 607 11 #ae4916 0 "串联补偿"').replace('1930 624 11 #15354c 0 "暂置片外"','2020 634 10 #15354c 0 "Rz、Cint 暂置片外"')
        s=s.replace('均为台架设定。修改参数请双击下方 PLANT。','双击 PLANT 改参数。F2 加测 8 pF、5 ms。')
    else:
        s=s.replace('·    微调居中','·    参考路补偿').replace('F2    /    直流与交流','F2    /    加测 8 pF')
    # Extra traces are a second simulation inside the native F2 script.
    def add_analysis(match):
        orig=match['cmd'].replace('\\n','\n')
        files=match['files']
        changes='alter cpd0 = 8p\nalter cpd1 = 8p\n'
        if isabc:
            # Rth = 1 kohm in this saved template. Fix both elements for the test.
            changes+='alter rth = 1k\nalter cth = 5u\n'
            extra=orig.replace('custom#loop#','custom#slowac#').replace('custom#lock#','custom#slowtr#')
            files+=';custom#slowac#.plot;custom#slowtr#.plot'
        else:
            extra=orig[orig.index('ac dec 100'):].split('destroy all')[0].replace('custom#small#','custom#load#')+'destroy all'
            changes+='alter @ipd0[acmag]=1\nalter @ipd1[acmag]=1\n'
            files+=';custom#load#.plot'
        body=(orig+'\n'+changes+extra).replace('\n','\\n')
        return match['pre']+body+'" 0 "" 0 "'+files+'" 0>'
    s,n=re.subn(r'(?m)^(?P<pre>  <\.CUSTOMSIM RUN [^"]+")(?P<cmd>[^"]+)" 0 "" 0 "(?P<files>[^"]+)" 0>',add_analysis,s)
    assert n==1
    return s
def display(s,isabc):
    if isabc:
        s=s.replace('4 bit   LP','LP   RC').replace('MZM    /    正交点捕获与跟踪','MZM    /    正交点跟踪与热响应')
        s=s.replace('0–540 ms      上电  →  相位扰动  →  入光变化  →  失光复位  →  恢复','实线  原理图参数     /     橙色虚线  8 pF、5 ms')
        s=s.replace('0 0 5 35 1','0 0 10 50 1').replace('0 0.1 1 1000 0 -180','0 0.1 1 10000 0 -180')
        s=s.replace('绿色为相对入光，橙色为复位电平。','图 04 只显示默认激励。绿为入光，橙为复位。')
        s=s.replace('相位以 90° 为目标。无光时的相位为模型内部值，无锁定意义。','其余各图对比两套输入电容与热响应。误差相对 90°，失光阶段的相位无锁定意义。')
        s=s.replace('<"ngspice/lock.tran.heater" #ae4916','<"ngspice/lock.tran.heater" #275790')
        def add(m):
            if m[2].startswith('lock.tran.v('):return m[0]
            new=m[2].replace('loop.','slowac.').replace('lock.','slowtr.')
            return m[0]+'\n    <"ngspice/'+new+'" #d86b25 2 3 0 1 0>'
        s,n=re.subn(r'(?m)^(    <"ngspice/)([^"]+)" .*?>$',add,s)
        assert n==7
    else:
        s=s.replace('·   微调居中','·   参考路补偿')
        s=s.replace('03    跨阻幅度','03    跨阻幅度   /   附加输入电容对比').replace('04    归一化频率响应','04    归一化频率响应')
        s=s.replace('两路分别扫 0–5 µA，横坐标相同表示输入电流相同。比较正交点时，绿色曲线读 4 µA，蓝色曲线读 2 µA。','上排读 4 µA 与 2 µA 正交工作点。下排实线取原理图电容，虚线将两路 Cpd 都设为 8 pF。')
        s=s.replace('0 10 1 1e8','0 1e4 1 1e8').replace('0 1e4 1 1e7 0 -30 3 3','0 1e5 1 1e7 0 -36 6 6')
        def add(m):
            color='#13aa91' if m[1][-1]=='0' else '#6389da'
            return m[0]+'\n    <"ngspice/load.ac.'+m[1]+'" '+color+' 2 3 0 1 0>'
        s,n=re.subn(r'(?m)^    <"ngspice/small.ac.([zg][01])" .*?>$',add,s)
        assert n==4
    return s
def generate(name):
    source=name[:-3]
    for ext in ['.sch','.dpl']:
        s=(PR/(source+ext)).read_text(encoding='utf8')
        s=s.replace(source+'.',name+'.').replace('FrameText3=LP Center','FrameText3=LP RC')
        isabc=name.startswith('Bias')
        s=(component_changes if ext=='.sch' else display)(s,isabc)
        save(name+ext,s)
def qucs(*params):
    p=sp.run([str(Q),*params],cwd=PR,creationflags=sp.CREATE_NO_WINDOW,capture_output=True,timeout=100)
    msg=(p.stdout+p.stderr).decode('utf8','replace')
    if p.returncode or re.search('failed|error|aborted|fatal',msg,re.I):raise RuntimeError(msg[-1200:])
    return msg
def export(name):
    f=PR/('lprc_'+uuid.uuid4().hex[:10]+'.cir')
    try:
        qucs('-n','--ngspice','-i',name+'.sch','-o',f.name)
        s=f.read_text(encoding='utf8')
        (D/(name+'_export.cir')).write_text(s,encoding='utf8')
    finally:f.unlink(missing_ok=True)
    return s
def simulate(name):
    target=PR/(name+'.dat.ngspice')
    before=target.stat().st_mtime_ns if target.is_file() else 0
    msg=qucs('-n','--ngspice','--run','-i',name+'.sch','-o',target.name)
    assert target.stat().st_mtime_ns>before
    d=parse(name)
    print(name,'vectors',len(d),[k for k in d if k.endswith(('.time','.frequency'))],flush=True)
    return d
def parse(name):
    data=(PR/(name+'.dat.ngspice')).read_text(encoding='utf8')
    d={k:np.array([float(re.split(r'[+-]j',v)[0]) for v in block.split()]) for _,k,block in re.findall(r'<(indep|dep) (\S+) [^>]+>(.*?)</\1>',data,re.S)}
    assert len(d)>0 and all(np.isfinite(v).all() for v in d.values())
    dpl=(PR/(name+'.dpl')).read_text(encoding='utf8')
    missing=[k for k in re.findall(r'<"ngspice/([^"]+)"',dpl) if k not in d]
    assert not missing,(missing,list(d))
    return d
def render(name,ext):
    pdf=PR/('lprc_'+uuid.uuid4().hex[:10]+'.pdf')
    try:
        orientation='portrait' if name.startswith('DualTIA') and ext=='.sch' else 'landscape'
        qucs('-p','-i',name+ext,'-o',pdf.name,'--page','A3','--dpi','96','--orin',orientation)
        stem=name+('_Results' if ext=='.dpl' else '')
        if shutil.which('pdftoppm'):
            sp.run(['pdftoppm','-scale-to','1750','-singlefile','-png',pdf.name,pdf.stem],cwd=PR,capture_output=True,check=True)
            pdf.with_suffix('.png').replace(D/(stem+'.png'))
        else:
            shutil.copyfile(pdf,D/(stem+'.pdf'))
    finally:pdf.unlink(missing_ok=True)
if __name__=='__main__':
    for name in names:
        generate(name)
        net=export(name)
        print([l for l in net.splitlines() if l.startswith(('Rz ','Cint ','XCf0 ','alter c','alter r'))],flush=True)
        simulate(name)
        for ext in ['.sch','.dpl']:render(name,ext)
