"""Run a native Qucs-S exported circuit. Keep the actual netlist, binary result and log."""
from ucase import *
class Capture:
    CREATE_NO_WINDOW=sp.CREATE_NO_WINDOW
    def __init__(self,key):self.key=key
    def run(self,argv,*args,**kw):
        if argv[0]!=str(NG):return sp.run(argv,*args,**kw)
        j=self.key
        assert kw.pop('capture_output')
        a=D/'sims'/(j+'_ng.progress');b=D/'sims'/(j+'_ng.stderr')
        kw['timeout']=12000
        with a.open('wb') as f,b.open('wb') as g:
            p=sp.run(argv,*args,stdout=f,stderr=g,**kw)
        p.stdout=a.read_bytes();p.stderr=b.read_bytes()
        return p
def execute_gui(key):
    n=CONFIG[key][0] if key in CONFIG else key
    sn.sp=Capture(n)
    s=(PROJECT/(n+'.sch')).read_bytes()
    if s!=(SNAP/(n+'.sch')).read_bytes():
        raise FileExistsError('Local edits were retained. Use F2 on the edited sheet.')
    for f in [PROJECT/(k+'.sch') for k in CELLS]+list(PROJECT.glob('Bt*.sch'))+list(PROJECT.glob('Temp*.sch'))+[PROJECT/(k+'.sch') for k in ('UvSenseB','UvGuardB','UvSenseC','UvGuardC','IcWait','IcBoot','IcMaster')]:
        assert f.read_bytes()==(SNAP/f.name).read_bytes(),f
    qrun(n)
if __name__=='__main__':
    for key in sys.argv[1:]:execute_gui(key)

