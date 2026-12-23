"""Independent numerical control for the C2 two-rail transient, without any circuit edit.
The time windows cover power passing/failing and the three starts from reset. Solve to 480 ms.
"""
from export_case import *
from pin_metrics import pin
from mainview import check_main
from event_grid import strip
BASE=D/'diagnostics'/'solver'/'BiasIC_Main_first'
DEST=D/'diagnostics'/'main_resolution'
OPT0='.options method=gear maxord=2 reltol=1.5e-4 abstol=1e-10 vntol=1e-6 trtol=1 itl4=100 chgtol=2e-14'
OPT1='.options method=gear maxord=2 reltol=1e-4 abstol=1e-10 vntol=1e-6 trtol=2 itl4=250 chgtol=2e-14'
RANGES=[(478,518,.2),(160010,160018,.01),(160013.1,160015.4,.002),
        (162008,162019,.025),(162386,162448,.2),
        (320014,320022,.01),(320017.5,320020.1,.002),
        (322006,322019,.025),(322010.5,322014.25,.0025),(322011.8,322012.9,.0005),
        (322382,322451,.2)]
OPT2=OPT0.replace('reltol=1.5e-4','reltol=2e-4').replace('itl4=100 chgtol=2e-14','itl4=300 chgtol=4e-14')
TR0='tran 12u 480m 0 12u uic'
TR2='tran 2u 480m 0 15u uic'
FOCUS=RANGES[:7]+[(322007,322018,.02),(322010,322014,.002),(322011.4,322012.95,.00025),(322389,322454,.1)]
OPT3=OPT0.replace('reltol=1.5e-4 abstol=1e-10','reltol=1e-4 abstol=5e-10').replace('itl4=100 chgtol=2e-14','itl4=350 chgtol=1.5e-14')
TR3='tran 4u 480m 0 8u uic'
FINE=[(482,550,.08),(160010,160018,.008),(160013.4,160015.2,.001),
      (162008,162019,.025),(162390,162470,.08),
      (320013,320023,.005),(320017,320019.5,.001),
      (322007,322019,.02),(322010,322014,.002),(322011.55,322013.15,.00025),(322390,322470,.08)]
# Apply the same five-nanosecond grid to three 45 us read intervals.
# The grid is unconnected to the circuit. Compare a 2 x 2 grid/charge experiment.
EXTRA_5NS=[(502,547,.005),(162415,162460,.005),(322416,322461,.005)]
BASE_TESTS=('base5','guard5','base10')
KLU_TESTS={'K0':None,'K5':'base5','KG':'guard5','KF':True}
def near_primary(mode):
    # Keep all the existing time marks and their decimal representation.
    # Add read frames independently of the limiter at the VH ripple transition.
    s=source_of('BiasIC_Main')
    check_main(s)
    mark0=next(t for t in s.splitlines() if t.startswith('Vlocalmesh '))
    spans=[(a,b,.010 if mode=='base10'else dt)for a,b,dt in EXTRA_5NS]
    if mode!='base5':
        spans += [(322012.38,322012.55,.0001),(322012.45,322012.48,.00001),(322012.463,322012.467,.000002)]
    old={int(round(float(t)*1e6)) for t in re.findall(r' ([0-9.]+)u [01]',mark0)}
    assert len(old)==mark0.count('u ') and len(old)>9000
    times=old|{int(i)for i in re.findall(r' ([0-9]+)p [01]',mark(spans))}
    def mesh(points):
        vals=[f'{t//1000000}.{t%1000000:06d}'.rstrip('0').rstrip('.')+'u '+str(1-j%2) for j,t in enumerate(sorted(points))]
        return 'Vlocalmesh isolated_grid 0 PWL(0 0 '+' '.join(vals)+')'
    assert mesh(old)==mark0
    q=change(s,'Vlocalmesh ',mesh(times))
    assert strip(q)==strip(s)
    if mode=='base10':
        assert q.count('chgtol=2e-14')==1
        q=q.replace('chgtol=2e-14','chgtol=1e-14')
    return q
def create_source(focused=False):
    if focused in KLU_TESTS:
        mode=KLU_TESTS[focused]
        s=source_of('BiasIC_Main') if mode is None else create_source(mode)
        assert s.count('.options method=gear ')==1
        q=s.replace('.options method=gear ','.options klu method=gear ')
        assert q.replace('.options klu ','.options ')==s
        return q
    if focused in BASE_TESTS:return near_primary(focused)
    z=(BASE/'BiasIC_Main_export.cir').read_text('utf8')
    check_main(z)
    assert z.count(OPT0)==1 and z.count('tran 12u 480m 0 12u uic')==1
    if focused in ('mesh40','mesh20'):
        ref=create_source(True if focused=='mesh40' else 'charge')
        u=change(ref,'Vlocalmesh ',mark(FOCUS+EXTRA_5NS))
        assert strip(u)==strip(ref)
    elif focused=='charge':
        u=create_source(True).replace('chgtol=4e-14','chgtol=2e-14')
        assert u.count('chgtol=2e-14')==1 and u.replace('chgtol=2e-14','chgtol=4e-14')==create_source(True)
    elif focused=='fine':
        u=change(z,'Vlocalmesh ',mark(FINE)).replace(OPT0,OPT3).replace(TR0,TR3)
        assert strip(u.replace(OPT3,OPT0).replace(TR3,TR0))==strip(z)
    elif focused:
        u=change(z,'Vlocalmesh ',mark(FOCUS)).replace(OPT0,OPT2).replace(TR0,TR2)
        assert strip(u.replace(OPT2,OPT0).replace(TR2,TR0))==strip(z)
    else:
        u=change(z,'Vlocalmesh ',mark(RANGES)).replace(OPT0,OPT1)
        assert strip(u.replace(OPT1,OPT0))==strip(z)
    return u
def control(check=False,focused=False):
    source=create_source(focused)
    name='Main_'+focused if focused in BASE_TESTS+tuple(KLU_TESTS)+('mesh40','mesh20') else 'Main_charge' if focused=='charge' else 'Main_fine' if focused=='fine' else 'Main_focus' if focused else 'Main_resolution'
    d=augment(launch(name,source,DEST,check))
    r,tx,lk,cut=inspect('main',True,True,d)
    from counter_audit import probe
    states=probe(name,'main',DEST)
    assert len(states)==3 and all(s['checked']==41 for s in states)
    pins=[pin(d,name,i+1,*q)for i,q in enumerate(frames(d,1.8))]
    assert len(pins)==len(lk)==len(tx)==3 and len(cut)==2
    for k,v in zip(('systems','transactions','locks','cut','pins'),[[r],tx,lk,cut,pins]):
        for row in v:row['source']=name
        write('results/'+name.lower()+'_'+k+'.csv',v)
    print('Clock checks',[(q['word'],q['n_sck'])for q in pins],flush=True)
    return [tx,lk,cut]
def compare(focused=False):
    refs=control(True,focused)
    prod=inspect('main',True,True)[1:]
    assert len(prod)==len(refs)==3
    differences=[]
    for a,b,keys in zip(refs,prod,[('select_us','wait_from_pgd_us','CS_high_us'),
                       ('lock_ms','valid_after_us','last_phase_error_deg','monitor_uW','heater_mW'),
                       ('pg_fall_us','valid_fall_us','heater_100uW_us')]):
        assert len(a)==len(b)
        for i,(x,y) in enumerate(zip(a,b)):
            for key in keys:
                differences.append(dict(measure=key,occurrence=i+1,primary=y[key],control=x[key],absolute_difference=abs(x[key]-y[key])))
    write('results/main_'+(focused if focused in BASE_TESTS+tuple(KLU_TESTS)+('mesh40','mesh20') else 'charge' if focused=='charge' else 'fine' if focused=='fine' else 'focus' if focused else 'resolution')+'_comparison.csv',differences)
    print('Largest edge time difference (us)',max(q['absolute_difference']for q in differences if q['measure'].endswith('_us')))
    return differences
if __name__=='__main__':
    mode=('mesh40'if 'mesh40'in sys.argv else 'mesh20') if any(k in sys.argv for k in ('mesh40','mesh20')) else 'charge' if 'charge'in sys.argv else 'fine' if 'fine'in sys.argv else 'focus'in sys.argv
    mode=next((x for x in BASE_TESTS+tuple(KLU_TESTS) if x in sys.argv),mode)
    if 'compare'in sys.argv:compare(mode)
    else:control('--check'in sys.argv,mode)

