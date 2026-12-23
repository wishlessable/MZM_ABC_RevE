"""Report the outcomes for ALL numerical controls, including wrong clock counts.
Preserve unsuccessful decks and raw observations. Only compare lock time for structurally
identical circuits with three complete, valid reads and three independently checked locks.
"""
from main_resolution import *
from counter_audit import probe
tests=[('Main_resolution',False),('Main_fine','fine'),('Main_focus',True),('Main_charge','charge'),('Main_mesh40','mesh40'),('Main_mesh20','mesh20')]+[('Main_'+q,q) for q in BASE_TESTS]
def norm(z):
    # The only differences allowed in the input are numerical.
    return [l for l in z.splitlines() if not l.startswith(('Vlocalmesh ','.options ','tran '))]
def summary(n,s,where,opt=None,*,input_only=False):
    tag=n if where==DEST else 'BiasIC_Main'
    path=where/(tag+'_run.raw')
    ch=next(x for x in s.splitlines()if x.startswith('.options ')and 'reltol='in x)
    val=lambda k:float(re.search(k+r'=([0-9eE.+-]+)',ch)[1])
    trans=next(x for x in s.splitlines()if x.startswith('tran '))
    data=dict(test=tag,options=ch,tran=trans,reltol=val('reltol'),abstol=val('abstol'),trtol=val('trtol'),chgtol=val('chgtol'),
              source_hash=digest(s),raw_hash=None,status=None,solver_stop_ms=None,reported_partial_rows=None,points=0,PGD_rises=None,GO_rises=None,validated=None,faults=None,peak_heat_mW=None,
              clk_count=None,sck_count=None,received_bytes=None,passes_timing=None,max_reselect_delta_us=None,max_valid_delta_us=None,
              max_cut_delta_us=None,max_lock_delta_ms=None,max_phase_delta_deg=None)
    if input_only:
        assert not path.exists()
        return data,[]
    if not path.is_file():
        log=(where/(n+'.log')).read_text('utf8')
        assert 'timestep too small' in log.lower()
        data['status']='solver stopped'
        x=re.search(r'time =\s*([0-9.eE+-]+)',log);count=re.search(r'No. of Data Rows\s*:\s*(\d+)',log)
        data['solver_stop_ms']=float(x[1])*1000 if x else None
        data['reported_partial_rows']=int(count[1]) if count else None
        return data,[]
    d=raw(tag,where);t=d['time_s']
    assert abs(t[-1]-.480)<1e-10
    inst=lambda key:len(edge(t,d[key],.9))
    frames_read=probe(tag,'main',where,False)
    from edge_audit import check_edges
    details,transitions=check_edges(tag,where,frames_read,'480 ms',data=d)
    passed=all(p['passed']for p in details) and all(p['passed'] for p in frames_read)
    when=[a for a,b,*_ in frames(d,1.80)]
    for i,(p,q)in enumerate(zip(frames_read,details)):
        start=when[i];end=when[i+1] if i+1<len(when)else t[-1]
        ix=(t>=start)&(t<end)
        assert np.count_nonzero(ix)>0
        trip=bool(max(d['fault'][ix])>.9)
        v=bool(max(d['valid'][ix])>.9)
        block=max(d['heatmw'][ix])if not v else None
        expected=bool(q['passed'] and p['word_or_prefix']=='036324')
        p.update(dict(valid_observed=v,fault_observed=trip,expected_frame=expected,frame_signals_match=v==expected and trip!=v,
                      peak_if_invalid_mW=block,first_bit_outside=q['first_outside_bit'],out_of_window=q['outside'],ordered=q['ordered']))
    data.update(dict(points=len(t),PGD_rises=inst('pgd'),GO_rises=inst('go'),validated=inst('valid'),faults=inst('fault'),peak_heat_mW=max(d['heatmw']),
                     clk_count='/'.join(str(p['CLK_falling'])for p in frames_read),sck_count='/'.join(str(p['SCK_up'])for p in frames_read),
                     received_bytes='/'.join(p['word_or_prefix']for p in frames_read),raw_hash=digest(path.read_bytes())))
    ok=passed and all(p['frame_signals_match']for p in frames_read) and data['validated']==3 and data['faults']==0 and len(frames_read)==3 and all(p['word_or_prefix']=='036324' for p in frames_read)
    data['status']='verified frames' if ok else 'rejected waveform'
    if where==PREVIEW:
        assert ok
        return data,frames_read
    if ok:
        r=compare(opt)
        maximum=lambda k:max(q['absolute_difference']for q in r if q['measure']==k)
        data.update(dict(max_reselect_delta_us=maximum('select_us'),max_valid_delta_us=maximum('valid_after_us'),max_cut_delta_us=maximum('heater_100uW_us'),
                         max_lock_delta_ms=maximum('lock_ms'),max_phase_delta_deg=maximum('last_phase_error_deg')))
        data['passes_timing']=max(data['max_reselect_delta_us'],data['max_valid_delta_us'])<2 and data['max_cut_delta_us']<.5 and data['max_lock_delta_ms']<.3 and data['max_phase_delta_deg']<.002
    return data,frames_read
def check_all():
    src=source_of('BiasIC_Main');check_main(src)
    a,b=summary('BiasIC_Main',src,PREVIEW);all_cases=[a];all_frames=[*b]
    for n,mode in tests:
        s=(DEST/(n+'.cir')).read_text('utf8')
        assert create_source(mode)==s and norm(src)==norm(s)
        a,b=summary(n,s,DEST,mode)
        all_frames.extend(b);all_cases.append(a)
    # The off-grid (Main_focus and Main_charge) and gridded pair differ in one numerical setting only.
    for p40,p20 in ((True,'charge'),('mesh40','mesh20')):
        assert create_source(p40).replace('chgtol=4e-14','chgtol=2e-14')==create_source(p20)
    for p,mode in ((True,'mesh40'),('charge','mesh20')):
        assert strip(create_source(p))==strip(create_source(mode))
    write('results/main_numerical.csv',all_cases)
    write('results/main_counter_states.csv',all_frames)
    for q in all_cases:print(q['test'],q['status'],q['sck_count'],q['validated'],q['faults'],q['passes_timing'],flush=True)
    assert any(r['status']=='rejected waveform' for r in all_cases)
    return all_cases
if __name__=='__main__':check_all()

