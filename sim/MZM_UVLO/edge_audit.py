"""Detect counter transitions BETWEEN samples. Reject skipped counts, duplicate edges,
transitions away from CLK and unexpected direction/order. A 40 ns observation window
is the same one used in counter_audit.probe. Keep numerical controls in separate CSVs.
"""
from clock_detail import *
from collections import Counter
from itertools import groupby
from counter_audit import EXTRA,DIAG

def check_edges(tag,folder,labels,scope,data=None,*,rail=None):
    d=raw(tag,folder) if data is None else data
    t=d['time_s']
    v=rail if rail is not None else (1.89 if 'Ramp' in tag or 'extended' in tag else 1.80)
    ic=d[TAG+'clk']
    if 'Hot' in tag or 'hotfast' in tag:
        d={k:z[t<.160] for k,z in d.items()};t=d['time_s'];ic=d[TAG+'clk']
    falls=edge(t,ic,v/2,False)
    tx=list(frames(d,v))
    assert len(tx)==len(labels),(tag,len(tx),len(labels))
    changes=sorted((x,j,int(up))for j in range(6)for up in [False,True]for x in edge(t,d[TAG+'q'+str(j)],v/2,up))
    summary=[];allx=[]
    for i,((a,b,up,dn,cmd,img),row) in enumerate(zip(tx,labels),1):
        assert int(row['frame'])==i and row['source']==tag
        assert len(up)==int(row['SCK_up']) and len(dn)==int(row['SCK_down'])
        partial=str(row['partial'])=='True'
        n=int(row['checked'])
        fc=falls[(falls>=a)&(falls<b+70e-9)]
        assert len(fc)==int(row['CLK_falling'])
        assert len(fc)>=n>0 and (partial or n==len(fc))
        fc=fc[:n]
        end=fc[-1]+40e-9
        assert end<b-10e-9+1e-15 if partial else end<t[-1]
        if not partial:end=max(end,b)
        expected=[]
        for k in range(1,n+1):
            for j in range(6):
                if (k^(k-1))&(1<<j):
                    expected.append((k,j,(k>>j)&1))
        got=[];times=[];outside=[]
        for x,j,rise in changes:
            if x<a or x>end:continue
            prev=int(np.searchsorted(fc,x,'right'))
            dt=(x-fc[prev-1])*1e9 if prev else None
            late=(not prev or dt>40)
            seqidx=None if late else prev
            y=(seqidx,j,rise)
            got.append(y)
            if not late:times.append(dt)
            s=np.searchsorted(t,x)
            nxt=prev+1 if prev<n else None
            e=dict(scope=scope,source=tag,frame=i,transition_us=x*1e6,bit=j,level=rise,prior_fall=prev or None,after_prior_ns=dt,
                next_fall=nxt,before_next_ns=(fc[prev]-x)*1e9 if nxt else None,outside_40ns=late,
                clk0_V=ic[s-1],clk1_V=ic[s],go0_V=d['go'][s-1],go1_V=d['go'][s],
                bit_before_V=d[TAG+'q'+str(j)][s-1],bit_after_V=d[TAG+'q'+str(j)][s],sample_width_ns=(t[s]-t[s-1])*1e9)
            allx.append(e)
            if late:outside.append(e)
        correct=(got==expected)
        misses=Counter(expected)-Counter(got)
        extra=Counter(got)-Counter(expected)
        fbad=outside[0] if outside else {}
        q=dict(scope=scope,source=tag,frame=i,partial=partial,count_checked=n,external_SCK=len(up),expected_changes=len(expected),
            changes=len(got),missing=sum(misses.values()),unexpected=sum(extra.values()),outside=len(outside),
            first_outside_bit=fbad.get('bit'),first_outside_us=fbad.get('transition_us'),
            before_fall_ns=fbad.get('before_next_ns'),next_fall=fbad.get('next_fall'),
            min_delay_ns=min(times)if times else None,max_delay_ns=max(times)if times else None,
            ordered=correct,passed=correct and str(row['passed'])=='True')
        summary.append(q)
    return summary,allx

def reference():
    vals=read('results/counter_states.csv');reports=[];edges=[]
    for n,rows in groupby(vals,lambda x:x['source']):
        r,z=check_edges(n,EXTRA if n.startswith('C2_')else PREVIEW,list(rows),'primary')
        reports+=r;edges+=z
    write('results/logic_frames.csv',reports)
    write('results/logic_transitions.csv',edges)
    print('formal',len(reports),'frames',len(edges),'edges',sum(int(x['outside_40ns'])for x in edges),'away from clock',flush=True)
    for j in reports:
        if not j['passed']:print('Exception',j,flush=True)
    assert len(reports)==43 and all(q['passed']for q in reports)
    print('ns',min(x['min_delay_ns']for x in reports),max(x['max_delay_ns'] for x in reports),flush=True)
    return reports

def details(all_done):
    controls=[];crossings=[];startup=[]
    def collect(n,p,scope):
        result=probe(n,'main',p,False)
        r,z=check_edges(n,p,result,scope)
        print([n,[(x['passed'],x['external_SCK'],x['outside'],x['first_outside_bit'],x['before_fall_ns'])for x in r]],flush=True)
        controls.extend(r);crossings.extend(z)
        return r,result
    for q in read('results/c2_sequence_resolution.csv'):
        if q['source'].endswith('_g'):continue
        collect(q['source'],DIAG,'5 ms separation')
    for n,mode in tests:
        if not (DEST/(n+'_run.raw')).exists():
            if all_done:assert (DEST/(n+'.log')).exists() and 'timestep too small' in (DEST/(n+'.log')).read_text('utf8').lower()
            continue
        collect(n,DEST,'480 ms')
    for k,(tol,dt)in SPEC.items():
        n='Clock_'+k
        if not all_done and not (HERE/(n+'_run.raw')).is_file():continue
        run_case(k,True)
        h,g=collect(n,HERE,'560 us')
        d=raw(n,HERE);t=d['time_s']
        valid=edge(t,d['valid'],.9);fault=edge(t,d['fault'],.9)
        ok=h[0]['passed'] and len(valid)==1 and not len(fault) and g[0]['word_or_prefix']=='036324'
        assert ok or (not len(valid) and len(fault)==1 and max(d['heatmw'])<.01)
        original=case(k)
        startup.append(dict(source=n,source_sha=digest(original),chgtol_fC=float(tol)*1e15,added_SPI_grid_ns=dt*1000 or None,
             n_points=len(t),SCK_up=g[0]['SCK_up'],command=g[0]['command_or_prefix'],reply=g[0]['word_or_prefix'],
             first_miscount=g[0]['first_miscount'],observed=g[0]['observed_at_miscount'],unexpected=h[0]['unexpected'],
             outside=h[0]['outside'],first_outside_us=h[0]['first_outside_us'],valid_us=valid[0]*1e6 if len(valid) else None,
             fault_us=fault[0]*1e6 if len(fault)else None,max_heat_mW=max(d['heatmw']),passed=ok))
    if all_done:
        write('results/logic_controls.csv',controls)
        write('results/logic_other_transitions.csv',crossings)
        write('results/logic_startup.csv',startup)
        assert len(startup)==len(SPEC)
    return controls,startup
def check_prefix():
    rows=[]
    for k,tag,mode in [('loose','Main_focus',True),('medium','Main_charge','charge'),('mesh5','Main_mesh40','mesh40')]:
        if not (DEST/(tag+'_run.raw')).is_file():continue
        name='Clock_'+k
        short=case(k).replace('560u 0 15u uic','480m 0 15u uic')
        if k=='mesh5':
            # The later two read windows have no effect on the input before 560 us.
            assert change(short,'Vlocalmesh ',mark(FOCUS+EXTRA_5NS))==create_source(mode)
            assert change(short,'Vlocalmesh ',mark(FOCUS+[EXTRA_5NS[0]]))==short
        else:assert short==create_source(mode)
        old=raw(tag,DEST);d=raw(name,HERE)
        assert set(d)==set(old) and len(d)==52
        # The last short-run step is clipped at its requested stop, compare the common prefix.
        same=d['time_s'][:-1]==old['time_s'][:len(d['time_s'])-1]
        n=len(same) if np.all(same) else int(np.flatnonzero(~same)[0])
        exact=all(np.array_equal(z[:n],old[q][:n])for q,z in d.items())
        words=probe(name,'main',HERE,False)[0];ref=probe(tag,'main',DEST,False)[0]
        alike=all(words[q]==ref[q]for q in ('counter_sequence','SCK_up','SCK_down','word_or_prefix','command_or_prefix'))
        rows.append(dict(short=name,full=tag,matched_rows=n,points_short=len(same)+1,cols=len(old),exact_prefix=exact,through_penultimate=n==len(same),same_frame=alike))
        if k=='loose':assert exact and alike and n==len(same)==11039
    write('results/logic_prefix.csv',rows)
    print(rows,flush=True)
def first_fall():
    snippets=[];risetime=[]
    for n,where in [('BiasIC_Main',PREVIEW),('Main_focus',DEST)]:
        d=raw(n,where);t=d['time_s']
        when=edge(t,d[TAG+'clk'],.9,False)[0]
        up=edge(t,d[TAG+'q0'],.9)[0]
        s=slice(max(0,np.searchsorted(t,when-35e-9)-1),np.searchsorted(t,when+10e-9)+1)
        for j in range(s.start,s.stop):
            snippets.append(dict(source=n,time_us=t[j]*1e6,from_first_fall_ns=(t[j]-when)*1e9,
                go_V=d['go'][j],CLK_V=d[TAG+'clk'][j],Q0_V=d[TAG+'q0'][j],Q1_V=d[TAG+'q1'][j]))
        k=np.searchsorted(t,up)
        risetime.append(dict(source=n,first_fall_us=when*1e6,first_q0_up_us=up*1e6,offset_ns=(up-when)*1e9,
            first_q0_clk_min_V=min(d[TAG+'clk'][k-1:k+1]),first_q0_clk_max_V=max(d[TAG+'clk'][k-1:k+1]),
            Q0_at_40ns_V=np.interp(when+40e-9,t,d[TAG+'q0']),Q1_at_40ns_V=np.interp(when+40e-9,t,d[TAG+'q1'])))
    assert 0<risetime[0]['offset_ns']<1 and risetime[1]['offset_ns']<-19 and risetime[1]['first_q0_clk_min_V']>1.79
    write('traces/first_fall.csv',snippets)
    write('results/first_fall.csv',risetime)
    print('First falling edge',risetime,flush=True)
if __name__=='__main__':
    if 'controls'not in sys.argv:
        reference()
        first_fall()
    if 'primary'not in sys.argv:details('release'in sys.argv)
    if 'release'in sys.argv:check_prefix()

