"""Physical temperature detector and 3-word mux attached to the analog MZM controller.
The only behavioral sources in the select path are the 12 stored input bits. The switch control
nodes pbit/nbit are driven by transistors. Vprobe is a 0 V test link unless specified.
"""
from window import *
def muxparts(tuned=False):
    allm=[]
    def inv(name,vin,out,wn,wp,l):
        allm.extend([('N',name+'n',(out,vin,'0','0'),wn,l),('P',name+'p',(out,vin,'vdd','vdd'),wp,l)])
    def tg(name,sig,en,enb,y):
        allm.extend([('N',name+'n',(y,en,sig,'0'),2,.36),('P',name+'p',(y,enb,sig,'vdd'),4,.36)])
    inv('LSw','warm','warmb',2,4,.36)
    inv('LSh','hot','hotb',2,4,.36)
    for i in '0123':
        tag='LU'+i
        x='ux'+i;y='uy'+i
        tg(tag+'a','cold'+i,'warmb','warm',x)
        tg(tag+'b','norm'+i,'warm','warmb',x)
        tg(tag+'c',x,'hotb','hot',y)
        tg(tag+'d','high'+i,'hot','hotb',y)
        if tuned:
            inv(tag+'e',y,'nbit'+i,.5,.7,3)
            inv(tag+'f','nbit'+i,'pbit'+i,.5,.8,5)
        else:
            inv(tag+'e',y,'nbit'+i,2,4,.36)
            inv(tag+'f','nbit'+i,'pbit'+i,3,6,.36)
    return allm
def initwords(ks):
    assert len(ks)==3 and all(0<=k<=15 and int(k)==k for k in ks)
    s=f'.param kc={ks[0]} km={ks[1]} kh={ks[2]}\n'
    for code,pfx in [('kc','cold'),('km','norm'),('kh','high')]:
        for i in range(4):
            s+=f'B{pfx}{i} {pfx}{i} 0 V=v(vdd)*(floor({code}/{2**i})-2*floor({code}/{2**(i+1)}))\n'
    return s
def modules(ks,probe='0',cfg=SEL,mc=False,extra='',tuned=False):
    out='VSEN vdd vsen 0\nVMUX vdd vmux 0\n'
    out+=re.sub(r'\bvdd\b','vsen',render(sensor(cfg,False,True),mc))
    out+=re.sub(r'\bvdd\b','vmux',render(muxparts(tuned),mc))
    out+='Vprobe te '+('et' if cfg.tap else 'eb')+' '+probe+'\n'+initwords(ks)+extra
    return out
def assembled(group='primitive',co='tt',temp=27,ratio=.5,ks=(7,8,8),cp=3,tau=.5,cfg=SEL,probe='0',mc=False,extra='',supply=1.8,tuned=False):
    main=loop(group,ratio,co,temp,cp,tau).split('.control')[0]
    main=re.sub(r'(?m)^(?:Bpb\d |Bnb\d |\.param ktrim=).*?\n','',main)
    if supply!=1.8:main=main.replace('DC 1.8 PWL(0 0 100u 1.8)',f'DC {supply} PWL(0 0 100u {supply})')
    return main+modules(ks,probe,cfg,mc,extra,tuned)
def code_calc():
    return '(v(pbit0)+2*v(pbit1)+4*v(pbit2)+8*v(pbit3))/(v(vdd)+1e-12)'
def static_point(job):
    group,co,temp,ratio,ks,seed,mc=job
    dcvec='v(ea) v(eb) v(warm) v(hot) v(pbit0) v(pbit1) v(pbit2) v(pbit3) v(phi) v(ref) v(sense) i(vsen) i(vmux) i(vdd)'
    s=assembled(group,co,temp,ratio,ks,mc=mc)+CTRL
    try:
        ((data,),),m=batch(s,[('op',dcvec)],[seed])
    except RuntimeError:
        ((data,),),m=batch(s.replace('.control','.nodeset v(tpg)=1.25 v(ea)=.70 v(eb)=.62 v(ctrl)=1.2 v(therm)=1.5 v(pd0)=.82 v(pd1)=.83 v(ref)=1.05 v(sense)=1.05 v(ap)=.95 v(an)=.95\n.control'),[('op',dcvec)],[seed])
    e=data[0,1:]
    code=int(np.round(e[4:8]@[1,2,4,8]/1.8))
    return dict(group=group,seed=seed,mc=mc,corner=co,temp_C=temp,ratio=ratio,code=code,ea=e[0],eb=e[1],warm=e[2],hot=e[3],err_deg=np.degrees(e[8])-90,ref=e[9],sense=e[10],sens_uW=e[11]*1.8e6,mux_uW=e[12]*1.8e6,core_uW=-e[13]*1.8e6)
if __name__=='__main__':
    result=jobs(static_point,[(g,'tt',t,.475,ks,seed,mc) for g,seed,ks in [('primitive',10,(3,3,4)),('wide',41143,(4,4,5))] for t in ANCHORS for mc in [False,True]],3)
    for r in result:
        print(r['group'],r['mc'],r['temp_C'],r['code'],*(round(r[x],6) for x in ['err_deg','ref','sens_uW','mux_uW','core_uW']))
    print('sensor MOS',sum(x[0] in ('P','N') for x in sensor(SEL)),'mux MOS',len(muxparts()))
