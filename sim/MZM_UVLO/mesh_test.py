"""Confirm cause of an incomplete second read using the exact same physical subcircuits and no grid connection.
Archived failure keeps its original schematics, data, images and raw files. Diagnostic decks live in diagnostics/.
"""
from pin_metrics import *
from qsim import Capture
from timestep_u import marker,refine
CASE='BiasIC_Abort'
DIR=D/'diagnostics'/'read_interrupt'
BEFORE=DIR/'coarse'
def archive():
    BEFORE.mkdir(parents=True,exist_ok=True)
    for q in [*SNAP.glob(CASE+'.*'),*PREVIEW.glob(CASE+'*'),*(D/'sims').glob(CASE+'*')]:
        f=BEFORE/q.name
        if not f.exists():shutil.copyfile(q,f)
    assert 'Vtimegrid' not in (BEFORE/(CASE+'_export.cir')).read_text('utf8')
    d=raw(CASE,BEFORE)
    assert [len(v[2]) for v in frames(d,1.8)]==[18,15] and min(d['fault'][-20:])>1.6
    print('Kept original failure',BEFORE,flush=True)
def normalize(s):
    s=re.sub(r'(?m)^Vtimegrid .*\n','',s)
    return re.sub(r' v\(xboot\.xmaster\.(?:clk|q[0-5])\)','',s)
def compare():
    u=(BEFORE/(CASE+'_export.cir')).read_text('utf8')
    s=(PREVIEW/(CASE+'_export.cir')).read_text('utf8')
    assert mim_u.same_without_arrays(u,normalize(s))
    assert marker() in s and s.count('isolated_grid')==1
    assert 'v(xboot.xmaster.q5)'in s
def variant(h):
    source=(PREVIEW/(CASE+'_export.cir')).read_text('utf8')
    compare()
    name='banked_abort_'+(str(int(round(h*1000)))+'ns'if h else 'original')
    fp=DIR/(name+'_run.raw')
    if fp.is_file():return raw(name,DIR)
    s=source.replace(marker()+'\n',(marker(dt=h)+'\n')if h else '')
    assert normalize(s)==normalize(source)
    assert s.count('isolated_grid')==int(h>0)
    (DIR/(name+'.cir')).write_text(s,encoding='utf8')
    with tempfile.TemporaryDirectory(dir=D,prefix='diagrun_') as dn:
        wd=Path(dn)
        mp=os.path.relpath(MODEL,wd).replace('\\','/')
        pj=os.path.relpath(PROJECT,wd).replace('\\','/')
        assert mp.isascii() and pj.isascii()
        (wd/'.spiceinit').write_text('set ngbehavior=hs\nset filetype=binary\nset num_threads=1\nset sourcepath = ( . '+mp+' '+pj+' )\n',encoding='ascii')
        z='* Qucs-S / ngspice / '+CASE+'\n'+s.split('\n',1)[1]
        def alias(m):
            f=Path(m[1]);assert f.name=='ngspice_mathfunc.inc' and f.is_file()
            return '.INCLUDE "'+os.path.relpath(f,wd).replace('\\','/')+'"'
        z=re.sub('(?m)^.INCLUDE "([^"]+)"',alias,z)
        (wd/'run.cir').write_text(z,encoding='ascii')
        print('diagnostic',name,digest(s)[:16],flush=True)
        p=Capture(name).run([str(NG),'-b','run.cir'],cwd=wd,capture_output=True,timeout=12000,creationflags=sp.CREATE_NO_WINDOW)
        m=(p.stdout+p.stderr).decode('utf8','replace')
        m=re.sub(r'\s*Reference value\s*:\s*\S+','',m)
        (DIR/(name+'.log')).write_text(m,encoding='utf8')
        assert not p.returncode and 'ngspice-47 done' in m and not re.search('warning|abort(ed)|fatal|error|timestep too small',m,re.I),m[-470:]
        shutil.copyfile(wd/'custom#run#.plot',fp)
    return raw(name,DIR)
def diagnose(d):
    t=d['time_s'];go=edge(t,d['go'],.9);assert len(go)==2
    frames0=list(frames(d,1.8))
    # A coarse solution can skip the entire first selection. Record the
    # absence directly. No clock, command or successful first frame is inferred.
    first=[x for x in frames0 if x[0]<.000518]
    second=[x for x in frames0 if x[0]>.000850]
    assert len(first)<=1 and len(second)==1 and len(first)+len(second)==len(frames0)
    def count(u):return sum((1<<i)*int(np.interp(u,t,d['xboot.xmaster.q'+str(i)])>.9)for i in range(6))
    a,b,clk,dn,cm,word=second[0]
    i=np.searchsorted(t,go[1])
    vals=dict(first_go_us=go[0]*1e6,first_selected=bool(first),first_sck=len(first[0][2]) if first else 0,go_us=go[1]*1e6,go_bracket_ns=(t[i]-t[i-1])*1e9,
       previous_step_us=(t[i-1]-t[i-2])*1e6,waitn_at_go_V=np.interp(go[1],t,d['waitn']),go_to_cs_ns=(a-go[1])*1e9,
       q_before=count(go[1]-20e-9),q_after=count(go[1]+50e-9),q_1st_fall=count(dn[0]+40e-9),clocks_up=len(clk),clocks_down=len(dn),
       command=f'{cm:04X}',word=f'{word:06X}',valid_edges=len(edge(t,d['valid'],.9)),fault_edges=len(edge(t,d['fault'],.9)),
       final_error_deg=d['errdeg'][-1],points=len(t),stop_ms=t[-1]*1e3)
    k=np.searchsorted(t,go[0]);a0,b0,c0,d0,m0,w0=first[0] if first else (None,None,[],[],None,None)
    vals.update(first_go_bracket_ns=(t[k]-t[k-1])*1e9,first_q_before=count(go[0]-20e-9),
       first_q_after=count(go[0]+50e-9),first_q_1st_fall=count(d0[0]+40e-9)if len(d0)else None,first_command=f'{m0:04X}'if m0 is not None else '')
    valid=edge(t,d['valid'],.9)
    vals['valid_us']=valid[-1]*1e6 if len(valid)else None
    vals['passed']=bool(16<=len(c0)<40 and m0==0x300 and vals['first_q_before']==vals['first_q_after']==0 and vals['first_q_1st_fall']==1 and len(clk)==len(dn)==40 and cm==0x300 and word==0x36324 and vals['q_before']==vals['q_after']==0 and vals['q_1st_fall']==1 and vals['valid_edges']==1 and vals['fault_edges']==0 and abs(vals['final_error_deg'])<1)
    return vals
def report():
    r=[]
    for h in (0,.2,.05):
        q=raw(CASE)if h==.2 else variant(h)
        z=dict(spacing_ns=h*1000 if h else '',**diagnose(q));r.append(z);print(z)
        if h==0:
            assert 'MZMUVLO_MimArray' in (DIR/'banked_abort_original.cir').read_text('utf8')
            assert normalize((DIR/'banked_abort_original.cir').read_text('utf8'))==normalize((PREVIEW/(CASE+'_export.cir')).read_text('utf8'))
        else:assert z['passed'],z
    assert abs(r[1]['go_us']-r[2]['go_us'])<1 and abs(r[1]['valid_us']-r[2]['valid_us'])<.1
    assert r[1]['first_sck']==r[2]['first_sck'] and abs(r[1]['final_error_deg']-r[2]['final_error_deg'])<.0001
    retry=[]
    for step,seq in [(200,raw(CASE,DIR/'retry_only')),(50,raw('abort_50ns',DIR))]:
        bad=diagnose(seq)
        assert bad['first_command']=='0000' and bad['first_q_after']==9 and bad['clocks_up']==40 and not bad['passed']
        retry.append(dict(variant='prototype_retry_grid_only',spacing_ns=step,**bad))
    assert normalize((DIR/'abort_50ns.cir').read_text('utf8'))==(BEFORE/(CASE+'_export.cir')).read_text('utf8')
    write('results/prototype_partial_refinement.csv',retry)
    write('results/reset_resolution.csv',r)
if __name__=='__main__':
    if sys.argv[1]=='archive':archive()
    elif sys.argv[1]=='check':compare();print('Physical input lines match')
    elif sys.argv[1]=='report':report()
    else:
        for h in sys.argv[1:]:print(diagnose(variant(float(h))),flush=True)

