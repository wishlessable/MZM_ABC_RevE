"""Numerical preflight. Preserve original option/topology/rails and vary only isolated timing breakpoints."""
from en_run import *
CASES=D/'diagnostics'/'permit_runs'
SIGNS=(1710.,1710.01,109999.5,109999.51,110000.,110000.1)
def newmesh(test,base):
    original=[int(v)for v in re.findall(r' (\d+)p [01]',base)]
    assert len(original)==base.count('p ')
    if test=='origin':return base
    if test=='unique':
        use=[n for n in original if all(abs(n-int(round(u*1e6)))>2 for u in SIGNS)]
    if test=='outside':
        use=[n for n in original if not (1709*1e6<n<1711*1e6) and all(abs(n-int(round(u*1e6)))>2 for u in SIGNS)]
    if test=='edge':
        use=[n for n in original if n>=1900*1e6 and all(abs(n-int(round(u*1e6)))>2 for u in SIGNS)]
        use+=list(range(1709990800,1710040000,1300))
        use=sorted(n for n in use if all(abs(n-int(round(u*1e6)))>3 for u in SIGNS))
    assert len(use)==len(set(use))
    return 'Vlocalmesh isolated_grid 0 PWL(0 0 '+' '.join(f'{n}p {1-i%2}' for i,n in enumerate(use))+')'
def trial(test,check=False,short=False,original=None):
    orig=original or (CASES/'original'/(SYS+'.cir')).read_text('utf8')
    old=next(a for a in orig.splitlines()if a.startswith('Vlocalmesh '))
    new=newmesh(test,old);s=orig.replace(old,new)
    audit(SYS,s)
    if short:s=s.replace('tran 12u 111m 0 12u uic','tran 12u 1711u 0 12u uic')
    tag='Ready_'+test+('_first'if short else '')
    print('timing marks',test,old.count('p '),'to',new.count('p '),digest(s)[:16],flush=True)
    r=batch(tag,s,check,12200 if not short else 900,CASES,False)
    print(tag,r,flush=True)
    if r=='complete':
        x=raw(tag,CASES);t=x['time_s']
        print('N',len(t),'end',t[-1],flush=True)
        for k in ('pgd','arm','go','valid','fault','csb','sck','brake','heatmw'):
            a=edge(t,x[k],.9);b=edge(t,x[k],.9,False)
            print(k,len(a),a[:3]*1e6,len(b),b[:3]*1e6,flush=True)
    return r
if __name__=='__main__':
    for k in sys.argv[1:]:
        if k in ('origin','unique','outside','edge'):trial(k,'--check'in sys.argv,'--short'in sys.argv)

