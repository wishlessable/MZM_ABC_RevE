"""Boot and clamp transient benches, physical clock path and active return SPI model."""
from local import *
from cells import cells,net
from coding import pack,decode
from eeprom import fixture,device,stored
from dataclasses import dataclass,replace,asdict
@dataclass(frozen=True)
class Case:
    co:str='tt'
    temp:float=27
    v:float=1.8
    rise:float=100
    cap:float=330
    ks:tuple=(7,8,8)
    image:str=''
    late:float=24
    err:str='1e-5'
    step:str='5u'
    stop:str='1m'
    mc:int=0
    mode:str='full'
    seq:str='cold'
    load:float=15
    extra:str=''
    tau:float=.5
    cp:float=3
    ratio:float=.5
    light:float=1
    drift:float=0
    def img(self):return bytes.fromhex(self.image) if self.image else pack(self.ks)
def powers(c):
    v=c.v;r=c.rise
    pg=r+10
    return f'Vdd vdd 0 PWL(0 0 {us(r)} {v})\nVpgd pgd 0 PWL(0 0 {us(pg)} 0 {us(pg+.1)} {v})\n'
def attach(c):
    lm=c.mode in ('full','loop')
    block='BtBoot' if lm else 'BtMaster'
    s=net([block],bool(c.mc))
    pins=cells[block].ports[1:]
    s+='Vdig vdd vp 0\n'
    s+=f'Xboot vp {" ".join(pins)} {block}\n'
    s+=f'Cdel waitn 0 {c.cap:g}p\n'
    s+=fixture().replace(' 15p',f' {c.load:g}p')
    s+=device(c.img(),late=c.late)
    if c.mode=='full':
        for n in ['valid','fault','safe']+[p for p in pins if p[:-1] in ['cold','norm','high']]:
            s+=f'Cl{n} {n} 0 60f\n'
    if not lm:s+='Cck ck 0 205f\nCcb cb 0 205f\nCgo go 0 20f\n'
    return s
def vectors(c):
    keys='vdd pgd waitn go rc csb sck si so ack word done'.split()
    base='xboot.'+('xmaster.' if c.mode!='master' else '')
    keys+=[base+x for x in ['clk','q0','q1','q2','q3','q4','q5']]
    if c.mode!='master':keys+=cells['BtStore'].outs
    return keys
