"""Check the full reference, the readout-only grid, and the two CHGTOL controls.
For circuit variants, apply the exact same frame and pin checks. Invalid frames are retained.
"""
from main_assess import *
from trunc_u import batch
from edge_audit import check_edges
FOL=D/'diagnostics'/'pair_control'
def input_charge(mode):
    assert mode in ('normal','grid')
    s=source_of('BiasIC_Main') if mode=='normal' else near_primary('base5')
    assert s.count('chgtol=2e-14')==1
    f=s.replace('chgtol=2e-14','chgtol=1e-14')
    assert norm(s)==norm(f)
    return 'C2_10fC_'+mode,f
def evaluate(name,s,where,check=False,key='main',limit=12000,tag='CHGTOL',to_disk=True,expected=.48):
    print('Start',name,digest(s)[:16],flush=True)
    status=batch(name,s,check,limit,where,False)
    info=(where/(name+'.log')).read_text('utf8')
    assert 'Using SPARSE 1.3 as Direct Linear Solver'in info
    result=dict(source=name,tag=tag,model=key,status=status,deck_sha=digest(s),raw_sha=None,stop_ms=None,points=None,
                pgd=None,go=None,valid=None,fault=None,clk=None,sck=None,data=None,observed_frames=None,outside=None,passed=None,
                initial_valid_us=None,off1_us=None,off2_us=None,lock1_ms=None,lock2_ms=None,lock3_ms=None,final_error_deg=None,mon_uW=None,total_mW=None)
    if status!='complete':
        u=re.search(r'time =\s*([0-9.eE+-]+)',info) or re.search(r'Last progress_s\s+([0-9.eE+-]+)',info)
        result['stop_ms']=float(u[1])*1e3 if u else None
        print(status,name,result['stop_ms'],flush=True)
        return result,{}
    d=augment(raw(name,where));t=d['time_s']
    assert abs(t[-1]-expected)<1e-10
    counts=probe(name,key,where,False,data=d)
    fs,ev=check_edges(name,where,counts,tag,data=d)
    vdd=1.89 if key=='extended'else 1.80
    rise=lambda k:len(edge(t,d[k],vdd/2))
    result.update(points=len(t),raw_sha=digest((where/(name+'_run.raw')).read_bytes()),pgd=rise('pgd'),go=rise('go'),valid=rise('valid'),fault=rise('fault'),
        clk='/'.join(str(q['CLK_falling'])for q in counts),sck='/'.join(str(q['SCK_up'])for q in counts),
        data='/'.join(q['word_or_prefix']for q in counts),observed_frames=len(fs),outside=sum(f['outside']for f in fs))
    print('Clocks',result['sck'],result['data'],'valid',rise('valid'),'fault',rise('fault'),flush=True)
    tables=dict(counter=counts,frames=fs,transitions=ev)
    expect=3 if key=='main'else (2 if key=='quiet' else 1)
    ok=(len(fs)==expect and all(f['passed']for f in fs) and all(q['word_or_prefix']=='036324'for q in counts)
        and rise('valid')==rise('pgd')==rise('go')==expect and rise('fault')==0)
    starts=[q[0]for q in frames(d,vdd)]
    for j,(p,q) in enumerate(zip(counts,fs)):
        ix=(t>=starts[j])&(t<(starts[j+1] if j+1<len(starts) else expected))
        fail=max(d['fault'][ix])>.9;vld=max(d['valid'][ix])>.9
        p.update(valid_observed=vld,fault_observed=fail,peak_if_invalid_mW=None if vld else max(d['heatmw'][ix]))
    if ok:
        assert len(ev)==79*expect
        sysrow,tx,lk,cut=inspect(key,True,True,d)
        pins=[pin(d,'BiasIC_Ramp'if key=='extended'else name,j+1,*q)for j,q in enumerate(frames(d,vdd))]
        for row in pins:row['sheet']=name
        for row in [sysrow,*tx,*lk,*cut,*pins]:row['source']=name
        tables.update(summary=[sysrow],transactions=tx,locks=lk,cut=cut,pins=pins)
        result.update(status='verified frames',passed=True,initial_valid_us=lk[0]['valid_after_us'],off1_us=cut[0]['heater_100uW_us']if cut else None,
                     off2_us=cut[1]['heater_100uW_us']if len(cut)>1 else None,lock1_ms=lk[0]['lock_ms'],
                     lock2_ms=lk[1]['lock_ms']if len(lk)>1 else None,lock3_ms=lk[2]['lock_ms']if len(lk)>2 else None,
                     final_error_deg=lk[-1]['last_phase_error_deg'],mon_uW=lk[-1]['monitor_uW'],total_mW=lk[-1]['total_mW'])
    else:
        result.update(status='rejected waveform',passed=False)
    if to_disk:
        for k,v in tables.items():
            if v:write('results/'+name.lower()+'_'+k+'.csv',v)
    print(result['status'],result['initial_valid_us'],result['off1_us'],result['off2_us'],result['lock1_ms'],flush=True)
    return result,tables
def charge(mode,check=False):
    n,s=input_charge(mode)
    r,v=evaluate(n,s,FOL,check)
    write('results/'+n.lower()+'_status.csv',[r])
    return r,v
if __name__=='__main__':charge(sys.argv[1],'--check'in sys.argv)

