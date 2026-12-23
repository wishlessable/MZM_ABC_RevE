"""Use only public ngspice options, no changes to model or circuitry.
Keep failed transients, allow independent replay in isolated folders.
"""
from main_assess import *
from rise_pair import build,solve,against_system
from edge_audit import check_edges
import time
T=D/'diagnostics'/'truncation'
NT='Voltage based truncation error correction selected'
def alt(s,level):
    flag=' newtrunc ltetrtol='+str(level)+' ltereltol=1e-3 lteabstol=1e-6'
    src=next(v for v in s.splitlines()if v.startswith('.options ') and 'trtol='in v)
    assert 'newtrunc' not in s
    x=s.replace(src,src+flag)
    assert x.replace(flag,'')==s
    return x
def rise(level,check=False,mesh='coarse'):
    h=against_system()
    rows=[]
    for t,k in [(2000,False),(2000,True),(322000,False),(322000,True)]:
        base=build(t,mesh,k)
        u=alt(base,level)
        item=solve(t,mesh,k,check,alternate=u,location=T,label='V'+str(level),limit=180)
        info=(T/(item['run']+'.log')).read_text('utf8')
        assert NT in info
        item.update(base_sha=digest(base),ltetrtol=level)
        if item['status']=='complete':
            for q in ['oh','pgd','go']:item[q.upper()+'_delta_system_ns']=1000*(item[q+'_us']-h[q+'_us'])
        print(item['run'],item['status'],item['points'],item['oh_us'],item['pgd_us'],item['go_us'],flush=True)
        rows.append(item)
    write('results/rise_v'+str(level)+'_'+mesh+'.csv',rows)
    return rows
if __name__=='__main__' and 'rise' in sys.argv:rise(int(sys.argv[2]),'--check' in sys.argv,'base' if 'base' in sys.argv else 'coarse')


def prepare(mode,level,whole):
    if mode=='main':z=source_of('BiasIC_Main')
    elif mode in BASE_TESTS:z=near_primary(mode)
    elif mode=='focus':z=create_source(True)
    else:raise KeyError(mode)
    tr=TR2 if mode=='focus' else TR0
    name=f'{("Full" if whole else "First")}_{mode}_V{level}'
    x=alt(z,level)
    if not whole:x=x.replace(tr,tr.replace('480m','560u'))
    assert norm(x)==norm(source_of('BiasIC_Main'))
    assert x.count('newtrunc ')==1 and x.count('tran ')==1
    return name,x,z

def batch(name,src,check=False,limit=1200,where=T,voltage=True):
    import subprocess as sub
    where.mkdir(parents=True,exist_ok=True)
    inp=where/(name+'.cir');out=where/(name+'_run.raw');lg=where/(name+'.log')
    if inp.is_file():assert inp.read_text('utf8')==src
    else:
        assert not check and not out.exists()
        inp.write_text(src,encoding='utf8')
    if not lg.exists():
        assert not check and not out.exists()
        pf=D/'sims'/(name+'_ng.progress');ef=D/'sims'/(name+'_ng.stderr')
        with tempfile.TemporaryDirectory(dir=D,prefix='exp_')as dn:
            wd=Path(dn)
            mp=os.path.relpath(MODEL,wd).replace('\\','/')
            pj=os.path.relpath(SNAP,wd).replace('\\','/')
            assert mp.isascii() and pj.isascii() and (SNAP/'BtExtEE.inc').is_file()
            (wd/'.spiceinit').write_text('set ngbehavior=hs\nset filetype=binary\nset num_threads=1\nset sourcepath = ( . '+mp+' '+pj+' )\n',encoding='ascii')
            z='* Qucs-S export / ngspice / '+name+'\n'+src.split('\n',1)[1]
            def alias(m):
                f=Path(m[1])
                relays=(NG.parent.parent/'share'/'qucs-s'/'spicelibrary'/'spdt.cir').resolve()
                assert f.is_file()and (f.name=='ngspice_mathfunc.inc'or (name=='Pin_bench'and f.resolve()==relays))
                return '.INCLUDE "'+os.path.relpath(f,wd).replace('\\','/')+'"'
            z=re.sub('(?m)^.INCLUDE "([^"]+)"',alias,z)
            (wd/'run.cir').write_text(z,encoding='ascii')
            start=time.monotonic()
            with pf.open('wb') as pf0,ef.open('wb') as ef0:
                try:
                    p=sub.run([str(NG),'-b','run.cir'],cwd=wd,stdout=pf0,stderr=ef0,timeout=limit,creationflags=sub.CREATE_NO_WINDOW)
                    rc=p.returncode
                except sub.TimeoutExpired:
                    rc=-1;ef0.write(('\nTime limit reached after %d seconds.'%limit).encode('ascii'))
            msg=(pf.read_bytes()+ef.read_bytes()).decode('utf8','replace')
            text='\nElapsed wall seconds %.2f\n'%(time.monotonic()-start)
            m=re.sub(r'\s*Reference value\s*:\s*\S+','',msg)
            last=re.findall(r'Reference value\s*:\s*(\S+)',msg)
            if last:text+='Last progress_s '+last[-1]+'\n'
            assert (NT in m)==voltage
            if rc==0 and 'ngspice-47 done' in m and not re.search('warning|abort(ed)|fatal|error|timestep too small',m.replace(NT,''),re.I):
                shutil.copyfile(wd/'custom#run#.plot',out)
                if 'write custom#detail#.plot' in src:
                    shutil.copyfile(wd/'custom#detail#.plot',where/(name+'_detail.raw'))
            lg.write_text(m+text,encoding='utf8')
    m=lg.read_text('utf8')
    assert (NT in m)==voltage
    if not out.exists():
        if 'timestep too small'in m.lower():return 'solver stopped'
        if 'Time limit reached'in m:return 'time limit'
        raise RuntimeError(m[-1100:])
    assert 'ngspice-47 done' in m and not re.search('warning|abort(ed)|fatal|error|timestep too small',m.replace(NT,''),re.I)
    return 'complete'

def run_probe(mode,level,whole=False,check=False):
    name,s,z=prepare(mode,level,whole)
    state=batch(name,s,check,limit=4200 if whole else 600)
    print(name,state,flush=True)
    if state=='complete':
        d=raw(name,T)
        assert abs(d['time_s'][-1]-(.480 if whole else .000560))<1e-10
        print('n=',len(d['time_s']),'valid',edge(d['time_s'],d['valid'],.9)*1e6,'fault',edge(d['time_s'],d['fault'],.9)*1e6,flush=True)
        p=probe(name,'main',T,False,data=d)
        f,ev=check_edges(name,T,p,'480 ms newtrunc'if whole else '560 us newtrunc',data=d)
        print('clock',[(q['SCK_up'],q['word_or_prefix'],u['outside'],u['passed'])for q,u in zip(p,f)],flush=True)
if __name__=='__main__'and sys.argv[1] in ('first','full'):
    run_probe(sys.argv[2],int(sys.argv[3]),sys.argv[1]=='full','--check'in sys.argv)

