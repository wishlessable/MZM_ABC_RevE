"""Pin-level verification for the added optional ready gate.
Every read is on the 1.89 V plateau. Reuse the original 1.89 V ('extended')
decoder thresholds, pre-cut counter sampling and pin-time budget only.
All sources are actual recorded values. No conclusions about pad reliability.
"""
from en_replay import *
from measure_u import stay,mean,frames
from pin_metrics import pin
def examine(d,name=SYS):
    t=d['time_s'];pre=t<.10999949
    assert len(t)>5000 and abs(t[-1]-.111)<1.e-10 and np.all(np.diff(t)>=0)
    assert all(len(q)==len(t) and np.isfinite(q).all() for q in d.values())
    assert abs(np.interp(.0015,t,d['vdd'])-1.8)<1e-6 and abs(np.interp(.002,t,d['vdd'])-1.89)<1e-6
    old={k:z[pre]for k,z in d.items()}
    f=list(frames(old,1.89))
    assert len(f)==1,(name,len(f))
    a,b,clk,fall,cmd,img=f[0]
    assert cmd==0x300 and img==0x036324 and len(clk)==len(fall)==40
    z=pin(old,'BiasIC_Ramp',1,*f[0]);z['sheet']=name
    assert z['passed'] and z['min_supply_V']>1.88999
    tag=name+'_extended'
    cc=probe(tag,'extended',TRIAL,False,data=old)
    assert len(cc)==1 and cc[0]['passed'] and cc[0]['word_or_prefix']=='036324'
    ct,bits=check_edges(tag,TRIAL,cc,'1.89 V ready',data=old)
    assert len(ct)==1 and ct[0]['passed'] and len(bits)==79
    for rec in cc+ct+bits:
        if 'source'in rec:
            assert rec['source']==tag
            rec['source']=name
    def cross(k,up=True,lev=.945):
        x=edge(t,d[k],lev,up)
        assert len(x)==1,(name,k,lev,up,x)
        return float(x[0])
    pg=cross('pgd');rd=cross('ready');arm=cross('arm')
    g=cross('go');vl=cross('valid');exp=.1099995
    rdn=cross('ready',False);adn=cross('arm',False);gdn=cross('go',False);vdn=cross('valid',False)
    assert pg<.0002<.0017<rd<arm<g<a<b and b-70e-9<vl<.0026
    assert abs(rd-.001710005)<1.e-11 and abs(rdn-.109999505)<1.e-11
    assert a-rd>=.0001 and a-.0017>=.0001 and max(d['go'][t<rd])<.1
    assert max(d['valid'][t<rd])<.1 and max(d['sck'][t<rd])<.1 and max(d['fault'])<.1
    assert max(d['sck'][t>.01])<.1 and max(d['ack'][t>.01])<.1
    assert max(abs(d['csb'][t<rd]-d['vdd'][t<rd]))<.05
    assert max(d['heatmw'][t<vl-1e-9])<.01
    assert abs(np.interp(.10,t,d['kact'])-4)<.08
    assert exp<adn<gdn<vdn<.110
    brake=edge(t,d['brake'],1.65,True);br=brake[brake>exp]
    off=edge(t,d['heatmw'],.1,False);cut=off[off>exp]
    assert len(cut)==len(br)==1 and br[0]<.110 and cut[0]<.110 and cut[0]>exp
    assert min(d['vdd'][(t>=exp)&(t<=cut[0])])>1.88999
    assert max(d['heatmw'][t>=.110])<.01 and min(d['brake'][t>=.110])>3.2
    assert min(d['vh'][t>=.110])>3.29999
    lk=stay(t,d['errdeg'],0.,exp-1e-7)
    assert lk is not None and lk<104.8
    def steady(k):return mean(t,d[k],.104,.109)
    assert abs(steady('errdeg'))<1 and steady('heatmw')>20
    r=dict(source=name,n=len(t),frame_start_us=a*1e6,frame_end_us=b*1e6,clocks=len(clk),word=f'{img:06X}',command=f'{cmd:04X}',
           pgd_us=pg*1e6,ready_us=rd*1e6,arm_us=arm*1e6,go_us=g*1e6,valid_us=vl*1e6,wait_after_rail_us=(a-.0017)*1e6,
           wait_after_ready_us=(a-rd)*1e6,delay_go_ns=(gdn-exp)*1e9,delay_arm_ns=(adn-exp)*1e9,
           delay_valid_ns=(vdn-exp)*1e9,delay_brake_ns=(br[0]-exp)*1e9,delay_heat_ns=(cut[0]-exp)*1e9,
           heat_lead_ns=(.110-cut[0])*1e9,pre_go_max_V=max(d['go'][t<rd]),after_heat_mW=max(d['heatmw'][t>=.110]),
           lock_ms=lk,mean_deg=steady('errdeg'),heat_mW=steady('heatmw'),ready_uW=steady('rdyuw'),
           monitored_uW=steady('monuw'),total_mW=steady('totalmw'),incl_source_mW=steady('totalmw')+.001*steady('rdyuw'),passed=True)
    items=[]
    for label,ts in [('warning',exp),('ready_half',rdn),('arm_half',adn),('go_half',gdn),('valid_half',vdn),('brake_half',br[0]),
                     ('heat_cut',cut[0]),('VDD_fall',.110),('VDD_zero',.1100001),('one_us',.110001)]:
        items.append(dict(source=name,event=label,elapsed_ns=(ts-exp)*1e9,**{k:float(np.interp(ts,t,d[k]))for k in
                          ('vdd','vh','pgd','ready','arm','go','valid','csb','sck','brake','safe','ctrl','capx','heatmw')}))
    return r,dict(pins=[z],counter=cc,frames=ct,bits=bits,events=items)
def validate(tag,where=CASES,save=False):
    d=raw(tag,where)
    r,rows=examine(d,tag)
    print('verified',r,flush=True)
    if save:
        assert tag==SYS and where==TRIAL
        write('results/en_system.csv',[r])
        for k,data in rows.items():write('results/en_'+k+'.csv',data)
    return r,rows
if __name__=='__main__':
    for tag in sys.argv[1:]:
        if tag.startswith('Ready_'):validate(tag)
        if tag==SYS:validate(SYS,TRIAL,True)

