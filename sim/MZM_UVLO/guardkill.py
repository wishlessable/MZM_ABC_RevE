"""The auxiliary pull-downs have no dc path from 3V3 to the core."""
from topu import *
def hot():
    # Supply port 1 is the heater supply. Gates and drains use the 3.3 V devices.
    a=Sheet('UvBrake','valid ctrl capx','brake')
    a.r('Rtop','vd','split',2400)
    a.r('Rlow','split','brake',2400)
    a.add('N3','Allow','brake valid 0 0',6,.6)
    a.add('N3','Gate','ctrl brake 0 0',2,2)
    a.add('N3','Cap','capx brake 0 0',6,1.2)
    return a
def gate_bench(item):
    co,temp,en,duration=item
    rows=[]
    s="HV self-powered discharge\n"+PDK.format(co=co,temp=temp)
    s+=hot().spice()+'XH vh valid ctrl capx brake UvBrake\n' if en else 'Rnoop brake 0 10meg\n'
    # Only used to isolate the gate / Cint discharge. Full loop sim drives these pins independently.
    s+=f'''Vh vh 0 3.3
Vdd vdd 0 PWL(0 1.8 2u 1.8 {u(2+duration)} 0)
Vvalid valid 0 PWL(0 1.8 2u 1.8 {u(2+duration)} 0)
Vsafe safe 0 0
Mhold ctrl safe 0 0 nch3 W=2U L=2U
Mhold2 capx safe 0 0 nch3 W=6U L=1.2U
Mheat hd ctrl 0 0 nch3 W=600U L=0.6U
Rh vh hd 200
Rz capx ctrl 2.7meg
Cint 0 capx 1n
.ic v(ctrl)=1.1 v(capx)=1.1 v(hd)=1.0 v(brake)=0
'''+ctrl('100u','.04u','v(vdd) v(brake) v(ctrl) v(capx) v(hd) i(vh)')
    m=run(s,stats={})
    t,v,b,x,y,z,ih=m.T;t*=1e6
    def time_to(q,l):
        a=np.flatnonzero((t>2)&(q<l))
        return round(t[a[0]]-2,6) if len(a) else '>98'
    return dict(co=co,temp=temp,aux=en,fall_us=duration,ctrl_end_V=x[-1],capx_end_V=y[-1],ctrl_below_100mV_us=time_to(x,.1),capx_below_100mV_us=time_to(y,.1),heater_final_uW=5000*(3.3-z[-1])**2)
if __name__=='__main__':
    rows=pool(gate_bench,list(itertools.product(CO,TC,(0,1),(.01,1,10))),3)
    print(rows[:6]);write('brake_gate.csv',rows)

