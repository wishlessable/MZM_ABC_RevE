"""Run the Qucs-S exported ngspice deck without the short --run wait. Read native binary raw files.
Only ngspice's own time series are converted to Qucs dataset text. No early sampling or rescaling."""
from gui_top import *
import struct,contextlib
def parse_raw(path):
    raw=path.read_bytes()
    ix=raw.find(b'Binary:\n')
    prefix=b'Binary:\n'
    if ix<0:ix=raw.find(b'Binary:\r\n');prefix=b'Binary:\r\n'
    if ix<0:
        prefix=b'Values:\r\n';ix=raw.find(prefix)
    if ix<0:
        prefix=b'Values:\n';ix=raw.find(prefix)
    if ix<0:raise ValueError(raw[:520])
    head=raw[:ix].decode('ascii','replace')
    assert 'Flags: real' in head,head[:280]
    cols=int(re.search(r'No. Variables:\s*(\d+)',head)[1]);rows=int(re.search(r'No. Points:\s*(\d+)',head)[1])
    q=re.findall(r'^\s*\d+\s+(\S+)\s+(\S+)',head.split('Variables:')[-1],re.M)
    names=[kv[0] for kv in q]
    assert len(names)==cols,(len(names),cols,head[-400:])
    if prefix.startswith(b'Values'):
        rawnums=np.fromstring(raw[ix+len(prefix):].decode('ascii'),sep=' ')
        a=rawnums.reshape(rows,cols+1)
        assert np.array_equal(a[:,0],np.arange(rows))
        d=a[:,1:]
    else:d=np.frombuffer(raw,dtype='<f8',count=-1,offset=ix+len(prefix))
    assert d.size==cols*rows,(head[:300],len(d),rows,cols)
    a=np.array(d.reshape(rows,cols))
    assert np.all(np.isfinite(a))
    assert np.all(np.diff(a[:,0])>=0)
    return names,a,head
def serialize(groups):
    out=['<Qucs Dataset 26.2.0>\n']
    for tag,(names,a,info) in groups.items():
        scale=tag+'.'+names[0]
        mode='tran' if names[0]=='time' else ''
        for i,(key,y) in enumerate(zip(names,a.T)):
            if i==0:out.append(f'<indep {scale} {len(y)}>\n')
            else:
                kk='.'.join([tag]+([mode] if mode else [])+[key])
                out.append(f'<dep {kk} {scale}>\n')
            out.extend([f'{v:.12e}\n' for v in y])
            out.append('</indep>\n' if i==0 else '</dep>\n')
    return ''.join(out)
def run_export(n,again=False):
    t0=time.time();src=nat.export(n)
    if 'BtExtEE.inc' in src:assert (PROJECT/'BtExtEE.inc').read_bytes()==(SNAP/'BtExtEE.inc').read_bytes()
    fp=digest(src+(PROJECT/'BtExtEE.inc').read_text('ascii'))
    db=PREVIEW/(n+'_logs.txt')
    if db.exists() and (PROJECT/(n+'.dat.ngspice')).is_file() and fp in db.read_text(encoding='utf8') and not again:
        print(n,'unchanged',flush=True)
        return nat.parse(n)
    print(n,'running exported source',fp[:12],flush=True)
    with tempfile.TemporaryDirectory(dir=D,prefix='export_') as dn:
        wd=Path(dn)
        modelpath=os.path.relpath(MODEL,wd).replace('\\','/')
        prjpath=os.path.relpath(PROJECT,wd).replace('\\','/')
        assert modelpath.isascii() and prjpath.isascii()
        (wd/'.spiceinit').write_text('set ngbehavior=hs\nset filetype=binary\nset num_threads=1\nset sourcepath = ( . '+modelpath+' '+prjpath+' )\n',encoding='ascii')
        # The Qucs math helper contains an absolute Unicode path. Only change its filename to an ASCII relative alias.
        s='* Qucs-S / ngspice / '+n+'\n'+src.split('\n',1)[1]
        def local_path(m):
            target=Path(m[1])
            assert target.name=='ngspice_mathfunc.inc' and target.is_file()
            new=os.path.relpath(target,wd).replace('\\','/')
            assert new.isascii()
            return '.INCLUDE "'+new+'"'
        s=re.sub('(?m)^.INCLUDE "([^"]+)"',local_path,s)
        (wd/'run.cir').write_text(s,encoding='ascii')
        p=sp.run([str(NG),'-b','run.cir'],cwd=wd,capture_output=True,timeout=5400,creationflags=sp.CREATE_NO_WINDOW)
        msg=(p.stdout+p.stderr).decode('utf8','replace')
        msg=re.sub(r'\s*Reference value\s*:\s*\S+','',msg)
        clean='\n'.join(q for q in msg.splitlines() if q.strip())
        (PREVIEW/(n+'_ngspice.log')).write_text(clean,encoding='utf8')
        alerts=[a for a in clean.splitlines() if re.search(r'warning|error|invalid|unknown|aborted|failed|fatal|not found|singular matrix|timestep too small',a,re.I)]
        if p.returncode or alerts or 'modes selected: hs' not in msg:raise RuntimeError(str(alerts[:4])+clean[-840:])
        groups={}
        for tag in re.findall(r'(?m)^write custom#(\w+)#\.plot',s):
            pathsaved=PREVIEW/(n+'_'+tag+'.raw')
            shutil.copyfile(wd/('custom#'+tag+'#.plot'),pathsaved)
            names,a,head=parse_raw(pathsaved)
            print(n,tag,a.shape,names[:20],round(time.time()-t0,1),flush=True)
            groups[tag]=(names,a,head)
        assert groups
        body=serialize(groups)
        rawhash=digest(body)
        f=PROJECT/(n+'.dat.ngspice')
        f.write_text(body,encoding='ascii')
        shutil.copyfile(f,SNAP/f.name)
        db.write_text('Qucs-S export SHA256 '+fp+'\nASCII LF dataset SHA256 '+rawhash+'\n'+clean+'\n'+'\n'.join(g[2] for g in groups.values()),encoding='utf8')
        d=nat.parse(n)
        for tag,(names,x,head) in groups.items():
            for j,key in enumerate(names):
                name=tag+'.'+(('tran.' if names[0]=='time' else '') if j else '')+key
                assert np.allclose(d[name],x[:,j],rtol=2e-12,atol=1e-15),name
    return d
if __name__=='__main__':
    for n in [v for v in sys.argv[1:] if v!='--again']:
        d=run_export(n,'--again' in sys.argv);nat.render(n,'.sch');nat.render(n,'.dpl')
        print('verified and rendered',n,len(d),flush=True)

