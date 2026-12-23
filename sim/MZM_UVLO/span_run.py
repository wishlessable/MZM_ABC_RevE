"""Full D (no READY), low-side startup, high plateau, abrupt return to low.
Compare the same 1.782 V startup with 1.818 V and 1.89 V high levels.
Raw output is inspected first; drawing installation requires exact netlist equivalence."""
from en_replay import *
FOLDER=D/'diagnostics'/'span'
FOLDER.mkdir(exist_ok=True)
BASE='BiasIC_DLow'
NAME='BiasIC_DSpan'
def change(s,high=1.818,method='orig',short=False):
    assert high in (1.818,1.89)
    src=(TRIAL/(BASE+'.cir')).read_text('utf8')
    old=next(a for a in src.splitlines()if a.startswith('Vlocalmesh '))
    new=mark([(480,580,.10),(502,562,.005),(109999.98,110001.18,.001)])
    if high==1.89:
        new=mark([(480,580,.10),(502,562,.005),(109999.98,110001.18,.001),
                  (110355,110510,.10),(110390,110480,.005)])
    for a,b in [(BASE,NAME),('PWL(0 0 100u 1.8)',f'PWL(0 0 100u 1.782 98000u 1.782 98100u {high} 110000u {high} 110000.1u 1.782)'),
               ('PWL(0u 0 100u 3.135 160000u 3.135 160025u 2.8 162000u 2.8 162025u 3.135)','PWL(0u 0 100u 3.135)'),
               ('tran 12u 325m 0 12u uic','tran 12u '+('590u'if short else '135m' if high==1.818 else '225m')+' 0 12u uic'),
               (old,new)]:
        assert a in s,a[:90]
        s=s.replace(a,b)
    if method!='orig':
        assert method in ('ten','two')
        v={'ten':'1e-14','two':'2e-15'}[method]
        assert s.count('chgtol=2e-14')==1
        s=s.replace('chgtol=2e-14','chgtol='+v)
    return s
def source_span(high=1.818,method='orig',short=False):
    x=(TRIAL/(BASE+'.cir')).read_text('utf8')
    assert x==(PD/(BASE+'_export.cir')).read_text('utf8')
    return change(x,high,method,short)
def tag(high,method,short):
    return ('Window' if high==1.818 else 'Wide')+'_'+method+('_start' if short else '')
def run_span(high=1.818,method='orig',short=False,check=False):
    n=tag(high,method,short);s=source_span(high,method,short)
    print('Start',n,digest(s),flush=True)
    state=batch(n,s,check,5000 if short else 13000,FOLDER,False)
    print('End',n,state,flush=True)
    if state!='complete':return False
    d=raw(n,FOLDER);t=d['time_s']
    assert abs(t[-1]-(.000590 if short else .135 if high==1.818 else .225))<1e-10
    print('points',len(t),flush=True)
    for k in ['pgd','go','valid','fault','csb','sck','load','safe','brake']:
        r=edge(t,d[k],.891);f=edge(t,d[k],.891,False)
        print(k,len(r),r[:2]*1e6,len(f),f[:2]*1e6,flush=True)
    return True
if __name__=='__main__':
    run_span(1.89 if 'wide'in sys.argv else 1.818,next((k for k in ('ten','two')if k in sys.argv),'orig'),'short'in sys.argv,'--check'in sys.argv)
