"""Audit actual Q0..5 crossings, including events between sampled logic states.
Use only the native C2 netlist; keep the 560 us startup tests separate from 480 ms evidence.
"""
from main_assess import *
from pathlib import Path
HERE=D/'diagnostics'/'clock_detail'
TAG='xboot.xmaster.'
SPEC={
    'loose':('4e-14',0),
    'medium':('2e-14',0),
    'tight':('1e-15',0),
    'finer':('2e-16',0),
    'mesh5':('4e-14',.005),
    'mesh2':('4e-14',.002),
}
def case(k):
    ch,dt=SPEC[k]
    s=create_source(True)
    assert s.count('chgtol=4e-14')==s.count(TR2)==1
    z=s.replace('chgtol=4e-14','chgtol='+ch).replace(TR2,TR2.replace('480m','560u'))
    if dt:z=change(z,'Vlocalmesh ',mark(FOCUS+[(502,547,dt)]))
    assert norm(z)==norm(source_of('BiasIC_Main'))
    return z
def run_case(k,check=False):
    n='Clock_'+k
    src=case(k)
    d=launch(n,src,HERE,check)
    assert abs(d['time_s'][-1]-560e-6)<1e-12
    p=probe(n,'main',HERE,False)
    assert len(p)==1
    print(n,len(d['time_s']),p[0]['SCK_up'],p[0]['first_miscount'],p[0]['word_or_prefix'],flush=True)
if __name__=='__main__':
    for k in sys.argv[1:]:run_case(k)

