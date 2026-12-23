from sensor import *
# Initial and low-current variants. Upper divider stages are fitted for the same trip temperatures.
A=replace(CFG,top=214,mid=66.5,preP=.6,preN=1.2,preL=4)
def scaled(x,delta=0,dm=0,**kw):
    return replace(A,bias=x*500,top=round((214+delta)*x,2),mid=round((66.5+dm)*x,2),fbw=9*x,fbh=11*x,bot=x*2400,rb=min(900*x,2400),**kw)
def area(cfg):
    z=sensor(cfg)
    res=sum(x*y for k,n,_,x,y in z if k=='R')
    mos=sum(x*y for k,n,_,x,y in z if k in ('P','N'))
    return res,mos
def extract(rr,vdd):
    ww,wh=pick(rr[0],vdd)[0],pick(rr[1],vdd)[0]
    hh,hl=pick(rr[1],vdd)[1],pick(rr[2],vdd)[1]
    if not len(ww)==len(wh)==len(hh)==len(hl)==1:raise ValueError([ww,wh,hh,hl])
    return np.array([ww[0],wh[0],hh[0],hl[0]])
def spot(cfg):
    (rr,),_=twoway(cfg,openfb=True,step=.5)
    pwr=[-rr[i][int((t+30)*2),-1]*1.8e6 for i,t in enumerate(ANCHORS)]
    r,m=area(cfg)
    t=extract(rr,1.8)
    return dict(top=cfg.top,mid=cfg.mid,Rbias=cfg.bias,Rbot=cfg.bot,TRg=cfg.rb,tail=cfg.tail,Wn=cfg.in_,Wp=cfg.ip,Wu=cfg.preP,WL_MOS=m,WL_poly=r,
      warm_rise=t[0],warm_fall=t[1],hot_rise=t[2],hot_fall=t[3],cold_uW=pwr[0],room_uW=pwr[1],hot_uW=pwr[2])
B=scaled(2,5.5,2.75)
C=scaled(3,9,4.5)
cases={'init':CFG,'A':A,'B':B,'C':C}
def compare(job):
    label,ss=job
    cfg=cases[label]
    blocks,_=twoway(cfg,mc=True,seeds=ss,openfb=True,step=1,low=-25,high=80)
    return [dict(candidate=label,seed=seed,**dict(zip(['W_up','W_dn','H_up','H_dn'],extract(rs,1.8))),power_uW=-1.8e6*rs[1][52,-1]) for seed,rs in zip(ss,blocks)]
if __name__=='__main__':
    result=[dict(name=lab,**z) for lab,z in zip(cases,jobs(spot,list(cases.values())))]
    write('sensor_candidates.csv',result)
    for z in result:print(z,flush=True)
    allrows=[]
    for lab in ('A','B','C'):
        z=[x for block in jobs(compare,[(lab,list(ss)) for ss in ranges(list(range(38210,38242)),4)],4) for x in block]
        allrows+=z;write('sensor_screen.csv',allrows)
        print(lab,len(z),'sample SD',np.std([[x[k] for k in ['W_up','W_dn','H_up','H_dn','power_uW']] for x in z],axis=0,ddof=1),flush=True)
