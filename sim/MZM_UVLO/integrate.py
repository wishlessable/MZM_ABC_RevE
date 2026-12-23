"""Full-system regression. No independent drive of PGD, GO, VALID or the trim registers."""
from specu import *
import measure as bt
bt.default_design()
from measure import Case,frames,check_bus,data_file,integrated_nJ
BASE=Case(mode='loop',temp=70,ratio=.475,ks=(3,3,4),stop='155m',step='100u',err='1e-4',cap=CAP)
def setup(key):
    c=BASE
    if key=='start':return c
    if key=='lost':return replace(c,seq='long',stop='540m')
    if key=='core':return replace(c,stop='325m')
    if key in ('window','quiet'):return replace(c,stop='325m')
    if key=='heat':return replace(c,stop='325m',err='1.5e-4',extra='.options itl4=100 chgtol=2e-14')
    if key=='reboot':return replace(c,seq='reboot',stop='835m')
    if key=='hotcut':return replace(c,stop='681m')
    if key=='bad':return replace(c,image='036325',stop='50m')
    if key in ('interrupt','abort'):return replace(c,stop='155m')
    if key=='extended':return replace(c,v=1.89,rise=5000,stop='163m')
    if key=='slow':return replace(c,rise=1000,temp=27,ratio=.5,ks=(7,8,8),v=1.89,cap=376)
    if key=='swap':return replace(c,temp=27,ratio=.5,ks=(7,8,8),stop='160m')
    if key=='vhfirst':return replace(c,stop='170m')
    if key=='nolight':return replace(c,seq='dark',stop='175m')
    if key=='hotfast':return replace(c,stop='182m')
    if key in ('cross','tuned','main'):return replace(c,stop='480m')
    if key=='standby':return replace(c,v=1.71,stop='10m',step='20u')
    if key=='nocore':return replace(c,v=0,stop='12m',step='20u')
    if key=='novh':return replace(c,stop='15m',step='20u')
    raise KeyError(key)
def sources(key,c):
    if key in ('tuned','main'):key='cross'
    # Use the existing optical stimuli, with independent rail sources. Times in us.
    s=bt.supply(c)
    defs={j.split()[0].lower():j.split(' ',3)[3] for j in s.splitlines() if not j.startswith('Vpgd ')}
    if key in ('core','cross'):
        defs['vdd']=pw([(0,0),(100,c.v),(160000,c.v),(160020,1.71),(162000,1.71),(162020,c.v)])
    if key in ('heat','cross'):
        at=160000 if key=='heat' else 320000
        defs['vhh']=pw([(0,0),(100,3.3),(at,3.3),(at+25,2.8),(at+2000,2.8),(at+2025,3.3)])
    if key in ('window','quiet'):
        defs['vhh']=pw([(0,0),(100,3.135),(160000,3.135),(160025,2.8),(162000,2.8),(162025,3.135)])
    if key in ('hotcut','hotfast'):
        fall=100 if key=='hotcut' else .1
        defs['vdd']=pw([(0,0),(100,c.v),(160000,c.v),(160000+fall,0)])
    if key in ('interrupt','abort'):
        t0=518 if key=='abort' else 392
        defs['vdd']=pw([(0,0),(100,c.v),(t0,c.v),(t0+1,1.71),(850,1.71),(855,c.v)])
    if key=='reboot':
        defs['vdd']=pw([(0,0),(100,c.v),(161000,c.v),(161100,0),(671100,0),(671200,c.v)])
        defs['vhh']=pw([(0,0),(100,3.3),(161500,3.3),(161600,0),(671100,0),(671200,3.3)])
        defs['vflux']=pw([(0,0),(100,0),(200,1),(161500,1),(161600,0),(671200,0),(671300,1)])
    if key=='swap':defs['vhh']=pw([(0,0),(2000,0),(2100,3.3)])
    if key=='vhfirst':defs['vdd']=pw([(0,0),(2000,0),(2100,c.v)])
    if key=='novh':defs['vhh']='0'
    return defs
def deck(key,c,dim=S,brake=True,seed=None):
    s,names=bt.make(c)
    s,n=re.subn(r'(?im)^Vpgd .*$',lambda m:assembly(dim,bool(seed),c.mode=='loop',brake),s);assert n==1
    for name,val in sources(key,c).items():
        find=r'(?im)^('+name+r' \S+ 0 )(.+)$'
        s,count=re.subn(find,lambda m:m[1]+val,s)
        if not count and name=='vhh':s=s.replace('Vuvh vh','VHH vh 0 '+val+'\nVuvh vh')
    extra=['oc','oh','xguard.xboth.slow','xguard.ea','xguard.tc','xguard.th']
    if c.mode=='loop' and brake:extra+=['brake']
    if c.mode!='loop':extra+=['vh']
    # Vpgd has been removed. Vuvc/Vuvh sense only the incremental supervisor current.
    names[names.index('ivpgd'):names.index('ivpgd')+1]=['iuvc','iuvh']
    s=s.replace('i(vpgd)','i(vuvc) i(vuvh)')
    vplus=' '.join(f'v({q})' for q in extra)
    for a in ('save ','wrdata wave.dat '):s=s.replace(a+'v(vdd)',a+vplus+' v(vdd)')
    s=s.replace('set numdgt=12','set numdgt=16')
    if seed:s=s.replace('set numdgt=16',f'set numdgt=16\nsetseed {seed}\nreset')
    assert 'vpgd' not in s.lower() and s.lower().count('xguard vmon')==1
    from direct_mesh import apply_grid
    return apply_grid(key,s),names[:1]+extra+names[1:]
def secs(v):return float(v[:-1])*dict(m=1e-3,u=1e-6,n=1e-9)[v[-1]]
def play(key,c=None,again=False,**kw):
    if c is None:c=setup(key)
    s,names=deck(key,c,**kw)
    tag=key+'_'+digest(s)[:14]
    fp=D/'records'/(tag+'.npz');spfile=D/'sims'/(tag+'.cir')
    if not spfile.exists():spfile.write_text(s,encoding='ascii')
    if again or not fp.exists():
        print('Running',tag,flush=True);t0=time.monotonic();stats={}
        a=run(s,timeout=10000,stats=stats)
        assert len(names)==a.shape[1] and len(names)==len(set(names))
        assert abs(a[-1,0]-secs(c.stop))<1e-10 and np.all(np.diff(a[:,0])>=0)
        print('Complete',tag,len(a),'rows',round(time.monotonic()-t0,1),'s',stats,flush=True)
        np.savez_compressed(fp,names=names,wave=a)
    return data_file(fp),fp
def summary(key,c,d):
    t=d['time_s']
    for a in ('oc','oh','pgd','go','csb','valid','fault','safe','brake'):
        if a in d:print(key,a,*(np.round(edge(t,d[a],.9,r)*1e6,5).tolist()[:8] for r in [True,False]),flush=True)
    if c.v>1.7:
        try:print('SPI',[(round(a*1e6,5),len(u),hex(cm),hex(im)) for a,b,u,_,cm,im in frames(d,c.v)])
        except Exception as err:print('Inspect CS rail',repr(err))
    if c.mode=='loop':print('end',np.degrees(d['phi'][-1])-90,5*(d['vh'][-1]-d['hd'][-1])**2,'mW',-d['ivdd'][-1]*c.v*1e6,'uW',d['iuvc'][-1]*1e6,d['iuvh'][-1]*1e6,flush=True)
if __name__=='__main__':
    for key in sys.argv[1:]:
        c=setup(key)
        d,f=play(key,c)
        summary(key,c,d)

