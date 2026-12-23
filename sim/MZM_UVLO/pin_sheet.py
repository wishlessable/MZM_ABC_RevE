"""One saved Qucs-S comparison of READY source termination at an already-high PGD."""
from en_design import *
from trunc_u import batch
import permit_pin as pin
TEST='IcPinD'
WORK=D/'diagnostics'/'pin_bench'
WP=WORK/'PinDraft_prj'
def sheet():
    z=UPage(TEST,2460,1530,.39)
    z.bar('就绪输入撤销    /    主动拉低与断开驱动','两路均从已放行的直流工作点开始。PGD 固定接 VDD，先单独核对输入驱动与片上计时器输出的关系。','TT    /    70 ℃')
    z.box(24,132,470,940,'01    共用电源与命令',purple)
    gt.vin(z,'VDD','vdd',157,335,'1.89')
    gt.vin(z,'Vcmd','cmd',157,672,'PWL(0 1.89 50n 1.89 60n 0)')
    z.txt(227,297,'1.89 V',15,purple)
    z.txt(227,359,'PGD 接 VDD',13)
    z.txt(227,606,'50 ns 发出撤销命令',13,purple)
    z.txt(227,661,'60 ns 降到 0 V',13)
    z.txt(61,877,'两路 READY 均外接 2 pF。',14,purple)
    z.txt(61,940,'GO 的负载均为 180 fF。',13)
    for i,top,tit,color in [(1,132,'02    主动拉低    /    源阻抗 1 kΩ',teal),(2,613,'03    断开驱动    /    仅由片上 Rpd 放电',blue)]:
        z.box(514,top,1918,460,tit,color);k=str(i);y=top+212
        if i==1:
            z.c.append(f'<R Rdrv 1 728 {y} -34 24 0 0 "1 kOhm" 1 "26.85" 0 "0.0" 0 "0.0" 0 "26.85" 0 "european" 0>')
            z.tie(698,y,'cmd','L',95);z.tie(758,y,'rdy1','R',95)
        else:
            z.c.append(f'<Relais Sopen 1 728 {y} 56 -12 0 0 "0.945 V" 0 "0 V" 0 "1" 0 "1e12" 0 "26.85" 0>')
            z.tie(698,y-30,'cmd','L',87);z.tie(698,y+30,'0','D',60)
            z.tie(758,y-30,'vdd','U',66);z.tie(758,y+30,'rdy2','D',74)
        gt.capacitor(z,'Cpin'+k,'rdy'+k,984,y,'2 pF')
        inst(z,CELL,'Permit'+k,1378,y,['vdd','vdd','rdy'+k,'arm'+k])
        inst(z,'IcWaitD','Wait'+k,1900,y,['vdd','arm'+k,'ct'+k,'go'+k])
        gt.capacitor(z,'Cgo'+k,'go'+k,2267,y,'180 fF')
        msg='命令电压经串联电阻直接驱动 rdy1。撤销时，外部驱动和内部下拉都参与放电。'if i==1 else'命令降到 0.945 V 时，理想受控开关断开。rdy2 经 UvPermitD 内的高阻多晶硅电阻放电。'
        z.txt(566,top+370,msg,14,color)
    z.box(24,1092,2408,205,'04    判断条件',orange)
    z.txt(60,1175,'在 50 ns 后再过 500 ns 检查 GO 是否已降至 0.3 倍 VDD 以下。开关导通电阻 1 Ω，断开电阻 1 TΩ。',14,orange)
    z.txt(60,1234,'本页固定电源，采用直流初态。2 pF 为外加假设，没有加入焊盘、封装或 ESD 模型。整机响应另见第 13 张图。',13)
    ini=next(a.strip()for a in (SD/'IcPermitD.sch').read_text('utf8').splitlines()if '<SPICEINIT INIT'in a)
    z.c.append(ini)
    z.c.append('<SpiceModel MODEL 1 738 1406 -34 21 0 0 ".lib \'cmn018_assp_v1d3_usage.l\' tt_lib" 0 ".temp 70" 0 ".options method=gear maxord=2 reltol=1e-4 vntol=1e-6 abstol=1e-11 itl4=150 trtol=1 chgtol=2e-15" 0 "" 0 "" 0>')
    v=gt.labels('vdd cmd rdy1 rdy2 arm1 arm2 ct1 ct2 go1 go2')
    cmd=f'save {v}\\ntran 1n 3u 0 1n\\nwrite custom#run#.plot {v}\\ndestroy all'
    z.c.append(f'<.CUSTOMSIM RUN 1 1472 1376 0 46 0 0 "{cmd}" 0 "" 0 "custom#run#.plot" 0>')
    for x,t in [(214,'工艺模型搜索路径'),(837,'工艺角与温度'),(1649,'从直流工作点开始瞬态分析')]:z.txt(x,1386,t,14,blue)
    return z.dump()
def panel():
    y='-0.2 0.4 2.2'
    short='0.00000004 0.00000001 0.00000010'
    wide='0 0.0000005 0.000003'
    end='0.0000016 0.00000005 0.0000019'
    def kw(title,x,kind,nodes):return title,x,y,kind+' (V)',['v('+v+')'for v in nodes.split()]
    return display(TEST,'撤销就绪信号    /    1 kΩ 主动驱动和高阻释放','绿色实线为前者，橙色虚线为后者    ·    50 ns 开始撤销',[
      kw('01    主动驱动的输入',short,'cmd, rdy1','cmd rdy1'),kw('02    主动路径的门控',short,'rdy1, arm1','rdy1 arm1'),kw('03    主动路径的读码许可',short,'arm1, go1','arm1 go1'),
      kw('04    两种接法的输入电压',wide,'rdy1, rdy2','rdy1 rdy2'),kw('05    两路读码许可',wide,'go1, go2','go1 go2'),kw('06    两路定时电容',wide,'ct1, ct2','ct1 ct2'),
      kw('07    断开驱动后的输入放电',wide,'cmd, rdy2','cmd rdy2'),kw('08    高阻路径的门控',end,'rdy2, arm2','rdy2 arm2'),kw('09    高阻路径的读码许可',end,'arm2, go2','arm2 go2')],
       '两路均保持 VDD 为 1.89 V，并已通过片上检测。观察 550 ns 时的 GO。高阻释放的时间由输入电容和下拉支路共同决定。')
def draft():
    WP.mkdir(parents=True,exist_ok=True)
    for p in SD.iterdir():
        if p.suffix=='.sch' or p.name=='BtExtEE.inc':
            if not (WP/p.name).is_file():(WP/p.name).write_bytes(p.read_bytes())
    (WP/(TEST+'.sch')).write_text(sheet(),'utf8')
    (WP/(TEST+'.dpl')).write_text(panel(),'utf8')
    config(WORK,WP)
    s=nat.export(TEST)
    nat.render(TEST,'.sch')
    print(s[s.index('.SUBCKT UvPermitD'):][-1700:])
    return s.replace((WP/TEST).as_posix(),(PRD/TEST).as_posix(),1)
if __name__=='__main__'and 'draft'in sys.argv:draft()


def inspect(s):
    ref,_=macros(pin.BASE);m,g=macros(s)
    assert m and all(ref[k]==v for k,v in m.items())
    for stmt in ['VDD vdd  0 1.89','Vcmd cmd  0 PWL(0 1.89 50n 1.89 60n 0)','Rdrv cmd rdy1  1K tc1=0.0 tc2=0.0',
                 'Sopen vdd rdy2 cmd 0  MOD_Sopen OFF','.MODEL  MOD_Sopen sw vt=0.945 vh=0 ron=1 roff=1E12',
                 'tran 1n 3u 0 1n',' tt_lib','.temp 70']:
        assert stmt in s,stmt
    for i in (1,2):
        for stmt in (f'XPermit{i} vdd vdd rdy{i} arm{i} UvPermitD',f'XWait{i} vdd arm{i} ct{i} go{i} IcWaitD',
                    f'Cpin{i} 0 rdy{i}  2P',f'Cgo{i} 0 go{i}  180F'):
            assert stmt in s,stmt
def evaluate(d,independent=False):
    x=d['time_s']*1e9-50
    assert abs(x[-1]-2950)<1.e-6 and max(abs(d['vdd']-1.89))<1e-6
    rows=[]
    for i,res in [('1',1000),('2',0)]:
        q=dict(sheet=TEST,channel=i,active=bool(res),R_ohm=res or None,C_pF=2.)
        for n in ['cmd','rdy','arm','go']:
            y=d[n if n=='cmd'else n+i]
            e=edge(x,y,.945,False)
            assert len(e)==1 and not len(edge(x,y,.945,True))
            q[n+'_ns']=e[0]
        assert q['go_ns']>q['arm_ns']>q['cmd_ns']
        q['go_at500_V']=np.interp(500,x,d['go'+i])
        q['before500']=bool(q['go_at500_V']<.567 and q['go_ns']<500)
        if independent:
            for j,step in enumerate([1.,.25]):
                r=pin.discharge(res=res,check=True,dt=step)
                q['isolated'+str(j)+'_ns']=r['go_ns']
                q['error'+str(j)+'_ns']=q['go_ns']-r['go_ns']
                assert abs(q['go_ns']-r['go_ns'])<1. and r['before_500']==q['before500'],q
        rows.append(q)
    assert [q['before500']for q in rows]==[True,False] and rows[1]['go_at500_V']>1.80
    return rows
def pilot():
    s=draft();inspect(s)
    status=batch('Pin_bench',s,False,500,WORK,False)
    print(status,flush=True)
    assert status=='complete'
    q=evaluate(raw('Pin_bench',WORK),True)
    print(q,flush=True)
def run_native():
    """Use the existing ngspice runner, with both Qucs-S include paths under the local package."""
    import tempfile,os,shutil
    n=TEST;project=sn.PROJECT;preview=sn.PREVIEW
    src=nat.export(n)
    fp=digest(src+(project/'BtExtEE.inc').read_text('ascii'))
    root=(NG.parent.parent/'share'/'qucs-s').resolve()
    allowed={root/'xspice_cmlib'/'include'/'ngspice_mathfunc.inc',root/'spicelibrary'/'spdt.cir'}
    with tempfile.TemporaryDirectory(dir=D,prefix='pin_run_')as dn:
        wd=Path(dn)
        def local(f):
            s=os.path.relpath(f,wd).replace('\\','/')
            assert s.isascii()
            return s
        def alias(m):
            file=Path(m[1]).resolve()
            if not (file.is_file() and file in allowed):raise ValueError('Unexpected Qucs include '+str(file))
            return '.INCLUDE "'+local(file)+'"'
        s='* Qucs-S / ngspice / '+n+'\n'+src.split('\n',1)[1]
        s=re.sub(r'(?m)^\.INCLUDE "([^"]+)"',alias,s)
        (wd/'.spiceinit').write_text('set ngbehavior=hs\nset filetype=binary\nset num_threads=1\nset sourcepath = ( . '+local(MODEL)+' '+local(project)+' )\n','ascii')
        (wd/'run.cir').write_text(s,'ascii')
        p=sn.sp.run([str(NG),'-b','run.cir'],cwd=wd,capture_output=True,timeout=700,creationflags=sn.sp.CREATE_NO_WINDOW)
        msg=(p.stdout+p.stderr).decode('utf8','replace').replace('\r','')
        clean=re.sub(r'\s*Reference value\s*:\s*\S+','',msg)
        (preview/(n+'_ngspice.log')).write_text(clean,'utf8')
        if p.returncode or 'modes selected: hs'not in clean or 'ngspice-47 done'not in clean or re.search('error|warning|abort|timestep too small|fatal',clean,re.I):raise RuntimeError(clean[-1400:])
        target=preview/(n+'_run.raw')
        shutil.copyfile(wd/'custom#run#.plot',target)
        cols,m,h=sn.parse_raw(target);assert np.isfinite(m).all()
        body=sn.serialize({'run':(cols,m,h)})
        if project==PRD:store_file(n+'.dat.ngspice',body.replace('\n','\r\n').encode('ascii'))
        else:
            f=project/(n+'.dat.ngspice');f.write_text(body,'ascii');shutil.copyfile(f,sn.SNAP/f.name)
        (preview/(n+'_logs.txt')).write_text('Qucs-S export SHA256 '+fp+'\nASCII LF dataset SHA256 '+digest(body)+'\n'+clean+'\n'+h,'utf8')
        d=nat.parse(n)
        for j,k in enumerate(cols):
            name='run.'+('tran.'if j else '')+k
            assert np.allclose(d[name],m[:,j],rtol=2e-12,atol=1e-15),name
        print(TEST,m.shape,'READY comparison computed',flush=True)
        return d

def ready():
    ss=(WORK/'Pin_bench.cir').read_text('utf8')
    inspect(ss)
    assert batch('Pin_bench',ss,True,500,WORK,False)=='complete'
    q=evaluate(raw('Pin_bench',WORK),True)
    config()
    store_file(TEST+'.sch',sheet())
    store_file(TEST+'.dpl',panel())
    s=nat.export(TEST);inspect(s)
    assert ss==s
    nat.render(TEST,'.sch')
    sn.PROJECT=PRD;sn.PREVIEW=PD;sn.SNAP=SD;sn.D=D;sn.sp=Capture(TEST)
    run_native();nat.render(TEST,'.dpl')
def verify():
    config()
    a=raw('Pin_bench',WORK);b=raw(TEST,PD)
    assert set(a)==set(b)
    for k in a:assert np.array_equal(a[k],b[k]),k
    assert (WORK/'Pin_bench.cir').read_text('utf8')==(PD/(TEST+'_export.cir')).read_text('utf8')
    q=evaluate(b,True)
    write('results/permit_pin_gui.csv',q)
    print('Matched native dataset',len(b['time_s']),q)
if __name__=='__main__':
    if 'pilot'in sys.argv:pilot()
    if 'install'in sys.argv:ready()
    if 'verify'in sys.argv:verify()

