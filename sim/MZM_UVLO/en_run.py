"""Audit and simulate the optional supervisor interlock from an actual Qucs-S export."""
from en_design import *
from trunc_u import batch
from counter_audit import probe
from edge_audit import check_edges
def draftsource(n):
    s=(DRAFT/(n+'_export.cir')).read_text('utf8')
    expect='* Qucs 26.2.0  '+(DRAFT/'PreviewEN_prj'/(n+'.sch')).as_posix()
    assert s.splitlines()[0]==expect,s.splitlines()[0]
    return '* Qucs 26.2.0  '+(PRD/(n+'.sch')).as_posix()+'\n'+s.split('\n',1)[1]
def audit(n,s):
    b=(PD/'BiasIC_Drive_export.cir').read_text('utf8')
    aa,orig=macros(b);bb,actual=macros(s)
    assert bb.pop(CELL)==['.SUBCKT UvPermitD vd pgd ready arm','XRpd 0 0 ready TSMC18_Rpoly L=2400U W=2.5U',
            'XPair vd pgd ready holdb BtNd2','XArm vd holdb arm BtInv4','.ENDS']
    for k,v in bb.items():assert aa[k]==v,k
    if n==SYS:
        assert aa==bb
        v,h,r=en_signals(110000)
        assert 'Vrdy ready  0 '+r in actual and 'XPermit vmon pgd ready arm UvPermitD'in actual
        extra=['Vrdy ','XPermit ','let rdyuw=']
        check=[x for x in actual if not x.startswith(tuple(extra))]
        assert len(check)==len(orig)
        for a,y in zip(orig,check):
            a=a.replace('Xboot vp pgd','Xboot vp arm').replace('480m 0 12u','111m 0 12u')
            if a.startswith('save '):a=a.replace('v(vdd) ','v(vdd) v(ready) v(arm) i(vrdy) ')
            if a.startswith('write '):a=a.replace('v(vdd) ','v(vdd) v(ready) v(arm) rdyuw ')
            if a.startswith('Vlocalmesh '):
                assert y.startswith('Vlocalmesh isolated_grid 0 ')and s.count('isolated_grid')==1
                continue
            if a.startswith('VDD '):a='VDD vdd  0 '+v
            if a.startswith('VHH '):a='VHH vh  0 '+h
            assert a==y,(a[:210],y[:210])
        assert 'let rdyuw=-1e6*v(ready)*i(vrdy)'in actual
    print(n,'hierarchy and VDD domain checked',flush=True)
def start(check=False):
    s=draftsource(SYS)
    audit(SYS,s)
    print('run',digest(s)[:16],flush=True)
    result=batch(SYS,s,check,12200,TRIAL,False)
    print('result',result,flush=True)
    if result!='complete':return result
    x=raw(SYS,TRIAL);t=x['time_s']
    assert np.isclose(t[-1],.111,rtol=1e-9)
    for k in ['pgd','arm','go','valid','csb','sck','fault','ready','brake','heatmw']:
        z=edge(t,x[k],.9);f=edge(t,x[k],.9,False)
        print(k,len(z),z[:2]*1e6,'off',f[:2]*1e6,flush=True)
    return result
if __name__=='__main__'and 'start'in sys.argv:start('--check'in sys.argv)

def checkcmp(src):
    audit(CMP,src)
    assert all(z in src for z in ['XSense1 vdd vh oc1 oh1 pg1 UvGuardD',
            'XWait1 vdd pg1 ct1 go1 IcWaitD','XSense2 vdd vh oc2 oh2 pg2 UvGuardD',
            'XPermit vdd pg2 ready arm UvPermitD','XWait2 vdd arm ct2 go2 IcWaitD'])
    for net,exp in zip(['VDD vdd  0 ','VHH vh  0 ','Vrdy ready  0 '],pair_sources()):
        assert net+exp in src
    assert 'Cl1 0 go1  180F'in src and 'Cl2 0 go2  180F'in src and 'tran 1u 4.01m 0 1u uic'in src
def trial_pair(check=False):
    src=draftsource(CMP);checkcmp(src)
    r=batch('Ready_pair',src,check,600,D/'diagnostics'/'permit_runs',False)
    print('pair',r,flush=True)
    if r=='complete':return evaluate_pair('Ready_pair',D/'diagnostics'/'permit_runs')
def evaluate_pair(n,folder):
    a=raw(n,folder);t=a['time_s']*1.e6
    assert abs(t[-1]-4010)<1.e-5
    rec=dict(name=n,n_points=len(t))
    for key in ('pg1','pg2','arm','ready','go1','go2'):
        up=edge(t,a[key],.945)
        down=edge(t,a[key],.945,False)
        print(key,'up',up,'down',down,flush=True)
        assert len(up)==len(down)==(2 if key in ('arm','ready','go2')else 1)
        for j,(p,q)in enumerate(zip(up,down)):
            rec[key+'_up'+str(j+1)+'_us']=p
            rec[key+'_off'+str(j+1)+'_us']=q
    rec.update(wait1_us=rec['go2_up1_us']-rec['ready_up1_us'],wait2_us=rec['go2_up2_us']-rec['ready_up2_us'],
        max_before_V=max(a['go2'][t<=1710]),ct_cleared_V=np.interp(2955.,t,a['ct2']),
        lead_ns=(4000.-rec['go2_off2_us'])*1000.,power_input_uW=np.mean(a['rdyuw'][(t>2500)&(t<2850)]))
    assert rec['go1_up1_us']<1600 and rec['go1_off1_us']>4000.
    assert rec['max_before_V']<.1 and rec['ct_cleared_V']<.01
    assert rec['wait1_us']>100 and rec['wait2_us']>100 and 0<rec['lead_ns']<500
    print('wait',rec['wait1_us'],rec['wait2_us'],'lead',rec['lead_ns'],'input',rec['power_input_uW'],'uW',flush=True)
    rec['passed']=True
    if n==CMP:write('results/en_compare.csv',[rec])
    return rec
if __name__=='__main__'and 'pair'in sys.argv:trial_pair('--check'in sys.argv)

