"""Offline code selection using only measured voltages and current. No hardware I/O."""
import csv,sys
import numpy as np
from scipy.optimize import least_squares
def fit(pmw,sense):
    # Learn vertical offset, modulation amplitude, slope and cold offset.
    # Units mW and V. No known Ppi, optical ratio, phase or photocurrent request.
    p=np.asarray(pmw);y=np.asarray(sense)
    ok=(p>=.5)&(p<=40)
    x=p[ok];y=y[ok]
    if len(x)<15 or np.ptp(x)<25 or np.ptp(y)<.10:raise ValueError('Insufficient span')
    # Trig regression on a broad frequency grid to initialize the fit.
    rates=np.linspace(np.pi/100,np.pi/25,32)
    m=np.stack([np.ones((len(rates),len(x))),np.cos(rates[:,None]*x),np.sin(rates[:,None]*x)],axis=2)
    params=np.linalg.pinv(m)@y
    j=int(np.argmin(np.linalg.norm((m@params[:,:,None])[:,:,0]-y,axis=1)))
    dc,c,d=params[j]
    z=least_squares(lambda r:r[0]+r[1]*np.cos(r[2]*x+r[3])-y,[dc,np.hypot(c,d),rates[j],np.arctan2(-d,c)],
         bounds=([0,.03,np.pi/100,-np.pi],[1.8,.70,np.pi/25,np.pi]),gtol=1e-11)
    dc,amp,w,ph=z.x
    qp=(np.pi/2-ph)/w
    rmse=np.mean(z.fun**2)**.5
    if not (z.success and rmse<.0005 and min(x)+2<qp<max(x)-2 and .05<amp<.6):
        raise ValueError(('Unqualified scan',z.x,qp,rmse))
    return dict(target_V=dc,ampl_V=amp,fit_Ppi_mW=np.pi/w,cold_rad=ph,quadrature_mW=qp,fit_rms_uV=1e6*rmse,nfit=len(x))
def select(fitres,readout):
    values=np.asarray(readout)
    if not (len(values)==16 and np.all(np.diff(values)>0)):raise ValueError('Code scan not monotone')
    target=fitres['target_V']
    return int(np.argmin(abs(values-target))),bool(values[0]<=target<=values[-1])
def readfile(path,columns):
    with open(path,encoding="utf-8-sig",newline="") as f:
        reader=csv.DictReader(f)
        a=np.asarray([[float(row[k]) for k in columns] for row in reader])
    if a.size==0 or not np.isfinite(a).all():raise ValueError("Empty or invalid data")
    return a.T
def estimate(scanfile,codefile):
    u,i,y=readfile(scanfile,['Vheater_V','Iheater_mA','sense_V'])
    k,z=readfile(codefile,['code','sense_V'])
    if not np.array_equal(k,np.arange(16)):raise ValueError('Need one scan ordered 0 to 15')
    power=u*i
    if np.min(power)<0 or np.any(np.diff(power)<0):raise ValueError('Check polarity and heater sweep order')
    f=fit(power,y)
    if not y[0]>f['target_V']>y[-1]:raise ValueError('No falling-branch crossing')
    winner,span=select(f,z)
    if not span:raise ValueError('Insufficient code range')
    return dict(code=winner,sense_V=z[winner],residual_mV=1000*(z[winner]-f['target_V']),**f)
if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description='Offline fit of one heater sweep and one 16-code scan at the same flux and temperature.')
    parser.add_argument('scan',nargs='?',default='example_scan.csv')
    parser.add_argument('codes',nargs='?',default='example_codes.csv')
    args=parser.parse_args()
    try:
        result=estimate(args.scan,args.codes)
    except (ValueError,KeyError,OSError) as exc:
        sys.exit('REJECTED  '+str(exc))
    print('K = {code}    sense = {sense_V:.7f} V    target = {target_V:.7f} V'.format(**result))
    print('Residual = {residual_mV:.4f} mV    fit RMS = {fit_rms_uV:.2f} uV    estimated Ppi = {fit_Ppi_mW:.3f} mW'.format(**result))
