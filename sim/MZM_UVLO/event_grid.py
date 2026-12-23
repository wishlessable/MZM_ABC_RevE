"""Local, non-loading PWL breakpoints for release and reset. Times in us.
The stimulus is confined to an isolated node and SPICE ground. Preserve each coarse run separately.
"""
from pin_metrics import *
from timestep_u import marker
from qsim import Capture
DIR=D/'diagnostics'
OPTIONS={
# Subdivide only in the vicinity of a physical event, without coupling a signal to the DUT.
'BiasIC_Trip':[(480,510,.1),(159999.8,160016,.006),(160013,160015.7,.003),(162007,162018,.05),(162385,162442,.1),
        (320014,320019,.01),(320016.2,320017.8,.002),(322012,322020,.02),(322014,322018.4,.001),(322395,322450,.1)],
'BiasIC_Reset':[(477,510,.1),(160999.8,161004.6,.004),(161003.75,161004.16,.0005),(671565,671620,.1)],
'BiasUV_Reset':[(359,386,.1),(160999.8,161004.6,.004),(161003.75,161004.16,.0005),(671440,671495,.1)],
'BiasIC_Ramp':[(5440,5530,.1)],
'BiasIC_Start':[(480,510,.1)],
'BiasIC_Hot':[(480,510,.1),(159999.98,160000.18,.00025),(160000.18,160001,.005)],
'BiasIC_Bad':[(480,510,.1)],
'BiasUV_Start':[(355,393,.1)],
'BiasUV_Abort':[(355,386,.1),(1100,1150,.1)],
'BiasUV_Bad':[(355,393,.1)],
'BiasUV_Core':[(355,393,.1),(159999.8,160016,.006),(160013.6,160015.8,.002),(162007,162018,.05),(162267,162310,.2)],
'BiasUV_Heat':[(355,393,.1),(159999.98,160000.24,.002),(160010,160019,.005),(160015.6,160018.4,.001),(162010,162021,.02),(162014,162018.4,.001),(162268,162316,.16)],
'BiasUV_Hot':[(355,393,.1),(159999.98,160000.18,.00025),(160000.18,160001,.005)]
}
HEAT_ORIGINAL='tran 100u 325m 0 100u uic'
HEAT_NEW='tran 12u 325m 0 12u uic'
def inline(s,n,spec=None,observe=True):
    if n=='BiasUV_Heat':
        assert s.count(HEAT_ORIGINAL)==1,n
        s=s.replace(HEAT_ORIGINAL,HEAT_NEW)
    ref=OPTIONS[n]if spec is None else spec
    points=[]
    for a,b,dt in ref:
        m=round((b-a)/dt);assert abs(a+m*dt-b)<1e-6
        points.extend(a+dt*j for j in range(m+1))
    points=sorted(set(round(x,7)for x in points))
    terms=['{:.7f}'.format(w).rstrip('0').rstrip('.')+'u '+str(1-i%2)for i,w in enumerate(points)]
    source='Vlocalmesh isolated_grid 0 PWL(0 0 '+' '.join(terms)+')'
    ln=next(x for x in s.splitlines()if '<SpiceModel MODEL 'in x)
    end=' 0 "" 0 "" 0>'
    assert ln.endswith(end)
    s=s.replace(ln,ln[:-len(end)]+' 0 "'+source+'" 0 "" 0>')
    if observe:
        nodes=' '.join('v(xboot.xmaster.'+q+')' for q in ['clk','q0','q1','q2','q3','q4','q5'])
        for pre in ('save ','write custom#run#.plot '):
            assert s.count(pre+'v(vdd) ')==1
            s=s.replace(pre+'v(vdd) ',pre+'v(vdd) '+nodes+' ')
    return s
def strip(s):
    s=re.sub(r'(?m)^Vlocalmesh .*\n','',s)
    return re.sub(r' v\(xboot\.xmaster\.(?:clk|q[0-5])\)','',s)
def prepare(n):
    # Before first run, preserve the initial source to compare the electrical inputs.
    path=DIR/n
    path.mkdir(parents=True,exist_ok=True)
    assert not (PREVIEW/(n+'_run.raw')).exists()
    for f in [SNAP/(n+'.sch'),PREVIEW/(n+'_export.cir')]:
        assert not (path/f.name).exists()
        shutil.copyfile(f,path/f.name)
    s=(SNAP/(n+'.sch')).read_text('utf8')
    save(n+'.sch',inline(s,n))
    check(n,nat.export(n))
    print('Verified local refinements for',n,flush=True)
def hold(n):
    path=DIR/n
    path.mkdir(parents=True,exist_ok=True)
    if not(path/(n+'_logs.txt')).exists():
        assert (PROJECT/(n+'.sch')).read_bytes()==(SNAP/(n+'.sch')).read_bytes()
        for q in [*SNAP.glob(n+'.*'),*PREVIEW.glob(n+'*'),*(D/'sims').glob(n+'*')]:
            if q.name.startswith(n+'_') or q.name.startswith(n+'.'):shutil.copyfile(q,path/q.name)
    assert (path/(n+'_logs.txt')).is_file()
    return path
def refresh(n):
    path=hold(n)
    src=(path/(n+'.sch')).read_text('utf8')
    save(n+'.sch',inline(src,n))
    s=nat.export(n)
    check(n,s)
    print(n,'Qucs export verified, length',len(s),flush=True)
def check(n,s=None):
    path=DIR/n
    if s is None:s=(PREVIEW/(n+'_export.cir')).read_text('utf8')
    u=(path/(n+'_export.cir')).read_text('utf8')
    if n=='BiasUV_Heat':
        assert s.count(HEAT_NEW)==1 and u.count(HEAT_ORIGINAL)==1
        u=u.replace(HEAT_ORIGINAL,HEAT_NEW)
    assert mim_u.same_without_arrays(u,strip(s)),n
    assert s.count('isolated_grid')==s.count('Vlocalmesh')==1 and 'v(xboot.xmaster.q5)'in s
    src=next(x for x in s.splitlines()if x.startswith('Vlocalmesh '))
    assert src.endswith(')') and src in (SNAP/(n+'.sch')).read_text('utf8')
if __name__=='__main__':
    for n in sys.argv[1:]:refresh(n)

