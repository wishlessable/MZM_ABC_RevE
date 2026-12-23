"""Connect the validated revision-C analog SPICE deck to the new boot circuitry.
No active temperature words, data or latch voltages are forced in the full version."""
from bench_boot import *
import revc
from revc import C,assembled,LINK
def analog(c):
    mode='wide' if c.mc else 'primitive'
    s=assembled(mode,c.co,c.temp,c.ratio,c.ks,c.cp,c.tau,cfg=C,mc=bool(c.mc),extra=LINK,supply=c.v,tuned=True)
    s=re.sub(r'(?m)^(?:\.param kc=|B(?:cold|norm|high)\d |VDD |VHH |Vdrift |Vflux ).*\n','',s)
    s=s.replace('abstol=1e-12','abstol=1e-10')
    assert 'kc=' not in s and 'Bnorm' not in s
    return s
CLAMP='''XMbootH 0 ctrl safe 0 0 TSMC18_NMOS33 W=2u L=2u
XMbootC 0 capx safe 0 0 TSMC18_NMOS33 W=6u L=1.2u
'''
def supply(c):
    r=c.rise;v=c.v; level=c.light
    sv=powers(c)
    vh=f'VHH vh 0 PWL(0 0 {us(r)} 3.3)\n'
    vf=f'Vflux flux 0 PWL(0 0 {us(r)} 0 {us(r+100)} {level})\n'
    dr=f'Vdrift drift 0 DC 0 AC 1 PWL(0 0 {us(r)} {c.drift})\n'
    if c.seq=='long':
        vf='Vflux flux 0 PWL(0 0 100u 0 200u 1 260m 1 260.1m 0.75 310m 0.75 310.1m 1.15 360m 1.15 360.1m 0 380m 0 380.1m 1)\n'
        dr='Vdrift drift 0 DC 0 AC 1 PWL(0 0 160m 0 160.1m .35 210m .35 210.1m -.25)\n'
    if c.seq in ('reboot','trip','brown','retry','interrupt','failreboot','drop','dark','absent','slow','earlyvh','latevh','noimage'):
        if c.seq=='reboot':
            sv=f'''Vdd vdd 0 PWL(0 0 {us(r)} {v} 161m {v} 161.1m 0 671.1m 0 671.2m {v})
Vpgd pgd 0 PWL(0 0 {us(r+10)} 0 {us(r+10.1)} {v} 160m {v} 160.0001m 0 671.21m 0 671.2101m {v})
'''
            vh=f'VHH vh 0 PWL(0 0 {us(r)} 3.3 160.5m 3.3 160.6m 0 671.1m 0 671.2m 3.3)\n'
            vf=f'Vflux flux 0 PWL(0 0 {us(r)} 0 {us(r+100)} {level} 160.5m {level} 160.6m 0 671.2m 0 671.3m {level})\n'
        if c.seq in ('trip','failreboot','brown'):
            sv=f'''Vdd vdd 0 {f'PWL(0 0 {us(r)} {v} 160.1m {v} 160.2m 1.71 161.8m 1.71 161.9m {v})' if c.seq=='brown' else f'PWL(0 0 {us(r)} {v})'}
Vpgd pgd 0 PWL(0 0 {us(r+10)} 0 {us(r+10.1)} {v} 160m {v} 160.0001m 0 162m 0 162.0001m {v})
'''
        if c.seq in ('interrupt','retry'):
            # PG loss mid-read while device supply remains within spec. CS must return high.
            stop=330 if c.seq=='interrupt' else 700
            sv=f'Vdd vdd 0 PWL(0 0 {us(r)} {v})\nVpgd pgd 0 PWL(0 0 {us(r+10)} 0 {us(r+10.1)} {v} {us(stop)} {v} {us(stop+.1)} 0 900u 0 900.1u {v})\n'
        if c.seq=='drop':
            sv=f'Vdd vdd 0 PWL(0 0 {us(r)} {v})\nVpgd pgd 0 PWL(0 0 {us(r+10)} 0 {us(r+10.1)} {v} 160m {v} 160.0001m 0)\n'
        if c.seq=='absent':sv=f'Vdd vdd 0 PWL(0 0 {us(r)} {v})\nVpgd pgd 0 0\n'
        if c.seq=='dark':vf='Vflux flux 0 PWL(0 0 10m 0 10.1m 1)\n'
        if c.seq=='earlyvh':vh='VHH vh 0 PWL(0 0 20u 3.3)\n'
        if c.seq=='latevh':vh='VHH vh 0 PWL(0 0 2m 0 2.1m 3.3)\n'
    return sv+vh+vf+dr
def with_fault(c,s):
    if c.seq=='noimage':s=s.replace('Xext vdd csb sck si so ack','Xext vdd csb sck si orphan ack')+'Ropen orphan 0 47k\n'
    if c.seq in ('failreboot','retry'):
        # Fault generator external to the die, after the EEPROM's serial output.
        s=s.replace('Xext vdd csb sck si so ack','Xext vdd csb sck si memso ack')
        s+=('Vallow allow 0 PWL(0 1 161m 1 161.01m 0)\n' if c.seq=='failreboot' else 'Vallow allow 0 PWL(0 0 800u 0 801u 1)\n')
        s+='Rorphan memso 0 1meg\nCpin memso 0 1p\nBconn so 0 I=v(allow)*(v(so)-v(memso))/100\n'
    return s
AX=['pbit0','pbit1','pbit2','pbit3','warm','hot','los','ctrl','capx','vh','hd','phi','flux','drift','ref','sense']
def make(c):
    lm=c.mode=='loop'
    a=analog(c) if lm else 'EEPROM boot\n'+PDK.format(co=c.co,temp=c.temp)
    s=a+(supply(c) if lm or c.seq!='cold' else powers(c))+with_fault(c,attach(c))
    if lm:s+=CLAMP
    s+=f'.options reltol={c.err} trtol=1 abstol=1e-10\n'+c.extra+'\n'
    vn=vectors(c)+(AX if lm else [])
    inames=['vdd','vdig','vpgd']+(['vhh'] if lm else [])
    vec=' '.join([f'v({n})' for n in vn]+[f'i({n})' for n in inames])
    ctrl=control(c.stop,c.step,vec,c.mc)
    save='\n'.join('save '+' '.join(vec.split()[i:i+9]) for i in range(0,len(vec.split()),9))
    # Repeated save commands append variables in ngspice. Use a single line to avoid frontend state leakage.
    ctrl=ctrl.replace('tran '+c.step,'save '+vec+'\ntran '+c.step)
    return s+ctrl,['time_s']+vn+['i'+n for n in inames]
