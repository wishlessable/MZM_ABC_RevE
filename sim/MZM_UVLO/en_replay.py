"""Compare integration settings and marker patterns only. No changed blocks, models or rails."""
from en_test import *
PROFILES={'alt':('outside',OPT1),'six':('unique',OPT0.replace('chgtol=2e-14','chgtol=1e-14')),
          'interp':('edge',OPT0),'cool':('outside',OPT0.replace('itl4=100','itl4=240').replace('chgtol=2e-14','chgtol=2e-15')),
          'direct':('outside',OPT0),'fine':('edge',OPT1),'guard':('outside',OPT3)}
def source(prof):
    original=(CASES/'original'/(SYS+'.cir')).read_text('utf8')
    mesh,opt=PROFILES[prof]
    old=next(a for a in original.splitlines()if a.startswith('Vlocalmesh '))
    new=newmesh(mesh,old)
    s=original.replace(old,new)
    audit(SYS,s)
    assert s.count(OPT0)==1
    return s.replace(OPT0,opt)
def launch(prof,check=False):
    s=source(prof)
    tag='Ready_'+prof
    print('Start',tag,digest(s)[:15],flush=True)
    r=batch(tag,s,check,12200,CASES,False)
    print(tag,r,flush=True)
    if r=='complete':
        x=raw(tag,CASES);t=x['time_s']
        print('N',len(t),'end',t[-1],flush=True)
        events={}
        for k in ('pgd','arm','go','valid','fault','csb','sck','brake','heatmw'):
            a=edge(t,x[k],.9);b=edge(t,x[k],.9,False)
            events[k]=(len(a),len(b))
            print(k,len(a),a[:3]*1e6,len(b),b[:3]*1e6,flush=True)
        if events['sck']!=(40,40)or events['valid']!=(1,1)or events['fault']!=(0,0):return 'rejected logic'
    return r
if __name__=='__main__':
    for prof in sys.argv[1:]:
        if prof in PROFILES:
            r=launch(prof,'--check'in sys.argv)
            if r=='complete'and '--first'in sys.argv:break

