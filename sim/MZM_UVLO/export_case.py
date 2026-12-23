"""Run an exact Qucs-S export with declared point changes, in its own working directory.
Never modify the user's Qucs-S project, the exported schematics, models, or any older result.
"""
from qsim import Capture
from measure_u import *
def launch(name,source,folder,check=False,ns=12000):
    folder.mkdir(parents=True,exist_ok=True)
    dest=folder/(name+'_run.raw');fn=folder/(name+'.cir')
    print('Export test',name,digest(source)[:16],flush=True)
    if fn.exists():
        assert fn.read_text('utf8')==source,(name,'Existing deck has different settings. Use a fresh run name.')
    else:
        assert not check and not dest.exists()
        fn.write_text(source,encoding='utf8')
    if dest.is_file():
        assert (folder/(name+'.log')).is_file()
        return raw(name,folder)
    assert not check,name
    with tempfile.TemporaryDirectory(dir=D,prefix='exp_') as dn:
        wd=Path(dn)
        mp=os.path.relpath(MODEL,wd).replace('\\','/')
        pj=os.path.relpath(SNAP,wd).replace('\\','/')
        assert mp.isascii() and pj.isascii() and (SNAP/'BtExtEE.inc').is_file()
        (wd/'.spiceinit').write_text('set ngbehavior=hs\nset filetype=binary\nset num_threads=1\nset sourcepath = ( . '+mp+' '+pj+' )\n',encoding='ascii')
        z='* Qucs-S export / ngspice / '+name+'\n'+source.split('\n',1)[1]
        def alias(m):
            f=Path(m[1]);assert f.name=='ngspice_mathfunc.inc' and f.is_file()
            return '.INCLUDE "'+os.path.relpath(f,wd).replace('\\','/')+'"'
        z=re.sub('(?m)^.INCLUDE "([^"]+)"',alias,z)
        (wd/'run.cir').write_text(z,encoding='ascii')
        p=Capture(name).run([str(NG),'-b','run.cir'],cwd=wd,capture_output=True,timeout=ns,creationflags=sp.CREATE_NO_WINDOW)
        m=(p.stdout+p.stderr).decode('utf8','replace')
        m=re.sub(r'\s*Reference value\s*:\s*\S+','',m)
        (folder/(name+'.log')).write_text(m,encoding='utf8')
        assert not p.returncode and 'ngspice-47 done' in m and not re.search('warning|abort(ed)|fatal|error|timestep too small',m,re.I),m[-470:]
        shutil.copyfile(wd/'custom#run#.plot',dest)
    return raw(name,folder)
def mark(ranges):
    pts=set()
    for a,b,dt in ranges:
        k=int(round((b-a)/dt));assert abs((b-a)/dt-k)<.0002
        pts.update(round((a+i*dt)*1e6) for i in range(k+1))
    assert pts and min(pts)>0
    return 'Vlocalmesh isolated_grid 0 PWL(0 0 '+' '.join(f'{t}p {1-i%2}' for i,t in enumerate(sorted(pts)))+')'
def change(s,preamble,value):
    ln=[r for r in s.splitlines() if r.startswith(preamble)]
    assert len(ln)==1 and s.count(ln[0])==1,(preamble,len(ln))
    return s.replace(ln[0],value)
def source_of(sheet):
    return (PREVIEW/(sheet+'_export.cir')).read_text('utf8')

