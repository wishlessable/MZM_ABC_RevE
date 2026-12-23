"""Gate slew options for Rpoly bypass switches. Do not change static trim sizes."""
from edge import *
def change(s,style):
    if style=='raw':return s
    if style.startswith('R'):
        un,up=map(float,style[1:].split('_'))
        for j in range(4):
            s=re.sub(fr'(?m)^(XLU{j}[ef][np] .*)$',lambda m:m[1].replace('nbit','dn').replace('pbit','dp'),s)
            new=''
            for k,dim in [('n',un),('p',up)]:
                new+=f'XG{k}{j} d{k}{j} {k}bit{j} rppolyhri L={dim:g}U W=2.5U mismatchflag=1\n'
            s=s.replace('.control',new+'.control')
    elif style.startswith('Y'):
        le,lf,en,ep,fn,fp=map(float,style[1:].split('_'))
        for key,l,wn,wp in [('e',le,en,ep),('f',lf,fn,fp)]:
            def resize(m):
                ww=wp if m[2]=='p' else wn
                return m[1]+f'W={ww:g}U L={l:g}U'
            s=re.sub(r'(?m)^(XLU[0-3]'+key+r'([np]) .*?)W=\S+ L=\S+',resize,s)
    elif style.startswith('L'):
        le,lf,we,wf=map(float,style[1:].split('_'))
        for key,l,w in [('e',le,we),('f',lf,wf)]:
            def resize(m):
                ww=w*(2 if m[2]=='p' else 1)
                return m[1]+f'W={ww:g}U L={l:g}U'
            s=re.sub(r'(?m)^(XLU[0-3]'+key+r'([np]) .*?)W=\S+ L=\S+',resize,s)
    else:raise ValueError(style)
    return s
def measure(sample):
    name,style,dt=sample
    src=D/('edge_'+name+'_1ns.cir')
    s=change(src.read_text(encoding='ascii'),style)
    s=s.replace('tran 1n 5u 0 1n',f'tran {dt:g}n 6u 0 {dt:g}n')
    old=next(x for x in s.splitlines() if x.startswith('.nodeset'))
    options=[old,'','.nodeset v(ctrl)=1.227 v(los)=0 v(sense)=.97824 v(ref)=.97893 v(therm)=1.818 v(pd0)=.83 v(pd1)=.83 v(tpg)=1.15 v(ea)=.75 v(eb)=.7 v(warm)=1.8 v(hot)=0']
    for ns in dict.fromkeys(options):
        try:
            ns2=s.replace(old,ns)
            (v,),m=run(ns2,['fast.dat'],150);break
        except RuntimeError as e:
            last=str(e)
    else:raise RuntimeError((sample,last[:175]))
    tag=name+'_'+style+'_'+str(dt).replace('.','p')
    if dt<=1:
        (D/('slew_'+tag+'.cir')).write_text(ns2,encoding='ascii')
        np.savez_compressed(D/('slew_'+tag+'.npz'),data=v)
    t=v[:,0];ref=v[:,8];bits=v[:,4:8]
    codes=(bits>.9).astype(int)@np.array([1,2,4,8])
    s0=int(codes[0]);s1=int(codes[-1]);ts=[]
    assert abs(s0-s1)==1 and abs(t[-1]-6e-6)<1e-10,(s0,s1,name,style)
    for f in bits.T:
        ts.extend(list(edges(t,f)))
    lead=max(min(ref[0],ref[-1])-min(ref),max(ref)-max(ref[0],ref[-1]))
    bad=np.flatnonzero(abs(ref-ref[-1])>.0005)
    sq=(np.abs(v[:,13])+np.abs(v[:,14]))
    item=dict(case=name,driver=style,maxstep_ns=dt,K0=s0,K1=s1,skew_ns=np.ptp(ts)*1e9,extra_mV=1e3*lead,ref_min_V=min(ref),ref_max_V=max(ref),ctrl_pp_mV=1e3*np.ptp(v[:,10]),
             peak_LOS_mV=1e3*max(v[:,12]),phase_pp_deg=np.ptp(np.degrees(v[:,11])),peak_mux_uA=1e6*max(v[:,14]),relax_us=(t[bad[-1]+1]-min(ts))*1e6 if len(bad) else 0,
             mux_energy_pJ=1e12*1.8*np.trapz(v[:,14]-v[0,14],t),max_power_uW=1.8e6*max(sq))
    print(name,style,dt,'mV',round(item['extra_mV'],3),'uA',round(item['peak_mux_uA'],1),'ns',round(item['skew_ns'],3),flush=True)
    return item
def panel(samples,fn,n=3):
    rows=[]
    for part in ranges(samples,n):
        rows+=jobs(measure,part,n)
        write(fn,rows)
    return rows
if __name__=='__main__':
    variants=['raw','L1_1_1_1.5','L2_2_0.5_1','L4_4_0.5_1','L8_8_0.5_1','R40_20','R100_50','R200_100','R400_200','R800_400']
    panel([(k,v,2) for v in variants for k in ['hot7to8','cold8to7','hot41143']],'slew_scan.csv')
