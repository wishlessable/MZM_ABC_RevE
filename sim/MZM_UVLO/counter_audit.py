"""Check internal sequencer states, one count per CLK falling edge.
Keep post-fault examples separate. The EEPROM sees 40 rising and falling edges of SCK.
The internal FSM also needs one final cycle and normally stops at count 41.
"""
from event_evidence import jobs
from measure_u import *
EXTRA=D/'c2_cases'
DIAG=D/'diagnostics'/'solver'
def probe(name,key,folder=PREVIEW,require=True,data=None,*,rail=None):
    d=raw(name,folder) if data is None else data
    t=d['time_s']
    v=rail if rail is not None else (1.89 if key=='extended'else 1.8)
    prefix='xboot.xmaster.'
    if prefix+'clk'not in d:
        assert (key in ('standby','nocore','novh') or name.startswith('BiasUV_'))and folder==PREVIEW
        return []
    allclk=edge(t,d[prefix+'clk'],v/2,False)
    js=list(range(6))
    def state(when):
        return sum((1<<j)*(np.interp(when,t,d[prefix+'q'+str(j)])>v/2)for j in js)
    if key=='hotfast':d0={k:z[t<.160] for k,z in d.items()}
    elif key=='standby':
        assert not len(allclk)
        return []
    else:d0=d
    out=[]
    for j,(a,b,up,down,cmd,img) in enumerate(frames(d0,v),1):
        fc=allclk[(allclk>=a)&(allclk<b+70e-9)]
        sample=fc+40e-9
        counts=state(sample)
        before=int(state(a-15e-9))
        partial=j==1 and key in ('interrupt','abort')
        allow=(sample<=b-10e-9)if partial else np.ones(len(fc),dtype=bool)
        use=counts[allow]
        lost=np.flatnonzero(use!=np.arange(1,len(use)+1))
        expect=(len(up)==len(down)==40 and len(use)==41 and cmd==0x300) if not partial else 0<len(use)<=len(up)<40
        passed=(before==0 and len(lost)==0 and expect)
        row=dict(source=name,frame=j,partial=partial,SCK_up=len(up),SCK_down=len(down),CLK_falling=len(fc),
                 initial=before,checked=len(use),first_miscount=1+int(lost[0])if len(lost)else None,
                 observed_at_miscount=int(use[lost[0]])if len(lost)else None,last_count=int(use[-1]) if len(use)else None,
                 command_or_prefix=f'{cmd:04X}',word_or_prefix=f'{img:06X}',counter_sequence='/'.join(str(x)for x in use),passed=passed)
        if require:assert passed,row
        out.append(row)
    return out
def inspect_sequence(release):
    failed='C2_core_first_d'
    bad=probe(failed,'start',DIAG,False)
    assert len(bad)==1 and bad[0]['first_miscount']==3 and not bad[0]['passed']
    from seq_c2 import produce
    def clean(z):
        return [l for l in z.splitlines() if not l.startswith(('.options ','Vlocalmesh ','tran '))]
    old=(DIAG/(failed+'.cir')).read_text('utf8')
    assert old==produce('core','d')
    rows=[]
    for name,folder in [(failed,DIAG),('C2_core_first_h',DIAG)]+[(n,p)for n,p in release]:
        src=(folder/(name+'.cir')).read_text('utf8')
        assert clean(src)==clean(old)and ' 155m 0 ' in src
        d=raw(name,folder);t=d['time_s']
        v=edge(t,d['valid'],.9);fail=edge(t,d['fault'],.9)
        assert abs(t[-1]-.155)<1e-10
        assert src==produce('core',name[-1])
        p=probe(name,'start',folder,False)[0]
        if p['passed']:
            assert len(v)==1 and len(fail)==0 and p['word_or_prefix']=='036324'
        else:
            if name.endswith('_h'):assert p['first_miscount']==8 and p['SCK_up']==35
            assert folder==DIAG
            assert len(fail)==1 and not len(v)and max(d['heatmw'])<.01
        end=v[0]-1e-9 if len(v)else t[-1]
        opts=next(line for line in src.splitlines() if line.startswith('.options ')and 'reltol'in line)
        def one(k):return float(re.search(k+r'=([0-9.eE+-]+)',opts)[1])
        q=dict(**p,reltol=one('reltol'),abstol=one('abstol'),chgtol=one('chgtol'),pg_us=edge(t,d['pgd'],.9)[0]*1e6,go_us=edge(t,d['go'],.9)[0]*1e6,
              valid_us=v[0]*1e6 if len(v)else None,fault_us=fail[0]*1e6 if len(fail)else None,
              lock_from_both_ms=stay(t,d['errdeg'],.0051,.155) if len(v)else None,
              before_valid_max_mW=max(d['heatmw'][t<end]),last_error_deg=mean(t,d['errdeg'],.15,.155),source_sha=digest(src))
        rows.append(q)
    write('results/c2_sequence_resolution.csv',rows)
    return rows
def collect(pilot=False):
    rows=[]
    for name,key in jobs.items():
        if pilot and not (PREVIEW/(name+'_run.raw')).exists():continue
        rows.extend(probe(name,key))
    if pilot:
        for p in sorted(EXTRA.glob('C2_*_run.raw')):
            n=p.name[:-8]
            if 'first' in n and n!='C2_heater_first_a':continue
            rows.extend(probe(n,n.split('_')[1],EXTRA))
        print('Checked',len(rows),sum(int(x['checked'])for x in rows))
        print('Partial',[(x['source'],x['checked'],x['SCK_up'])for x in rows if x['partial']])
        return
    for z in read('results/c2_full_systems.csv'):
        rows.extend(probe(z['source'],z['key'],EXTRA))
    for z in read('results/c2_sequence_systems.csv'):
        rows.extend(probe(z['source'],'start',EXTRA))
    full=sum(not x['partial']for x in rows)
    print('State sequence',len(rows),'full',full,'verified internal cycles',sum(int(x['checked'])for x in rows),flush=True)
    assert len(rows)>20 and len(rows)==len(set((q['source'],q['frame'])for q in rows))
    pins=[q for n in ('pins','c2_full_pins','c2_sequence_pins') for q in read('results/'+n+'.csv')]
    assert {(q['source'],str(q['frame'])) for q in rows if not q['partial']}=={(q['sheet'],q['frame'])for q in pins}
    write('results/counter_states.csv',rows)
    chosen=[(q['source'],EXTRA)for q in read('results/c2_sequence_systems.csv')if q['first']=='core']
    alt=sorted(DIAG.glob('C2_core_first_?_run.raw'))
    for p in alt:
        name=p.name[:-8]
        if name[-1] in 'dh':continue
        chosen.append((name,DIAG))
    cmp=inspect_sequence(chosen)
    assert cmp[2]['passed']
    valid=[x for x in cmp if x['passed']]
    assert len(valid)>=2 and all(q['SCK_up']==40 and q['last_count']==41 for q in valid)
    assert np.ptp([q['valid_us']for q in valid])<.05 and np.ptp([q['lock_from_both_ms']for q in valid])<.05
    print('Core first cross-check',len(valid),'of',len(cmp),'completed frames without miscount',flush=True)
    return rows
if __name__=='__main__':collect('--pilot'in sys.argv)

