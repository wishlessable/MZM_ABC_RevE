"""Test fixture only. Read 03h, address 00h in SPI mode 0, three bytes MSB first.
The per-edge response comes from incoming SPI pins. There is no scheduled MISO waveform.
"""
from coding import pack
def stored(ks=(3,3,4),fault=0):
    return (int.from_bytes(pack(ks),'big') ^ fault).to_bytes(3,'big')
def setrom(img):
    assert len(img)==3
    return f'.param ec={img[0]} em={img[1]} eh={img[2]}\n'
def chip(prefix=''):
    s=['.subckt BtExtEE vcc csb sck si so ack params: bc=51 bm=51 bh=68 late=24n',
       '* External EEPROM functional model only. Normalized thresholds and high-Z output.',
       'Bss ns 0 V=v(csb)-0.5*v(vcc)+1u',
       'Bcc nc 0 V=v(sck)-0.5*v(vcc)-1u',
       'Bii ni 0 V=v(si)-0.5*v(vcc)-1u',
       'Aadc [ns nc ni] [ss ck si0] adcE',
       '.model adcE adc_bridge(in_low=0 in_high=0)',
       '.model ffs d_dff(clk_delay=1n set_delay=1n reset_delay=1n rise_delay=1n fall_delay=1n ic=0)',
       '.model ffq d_dff(clk_delay={late} set_delay=1n reset_delay=1n rise_delay=1n fall_delay=1n ic=0)',
       '.model gateE d_and(rise_delay=1n fall_delay=1n)',
       '.model orE d_or(rise_delay=1n fall_delay=1n)',
       '.model dacE dac_bridge(out_low=0 out_high=1 out_undef=0 t_rise=4n t_fall=4n)']
    # Sample SI on rising SCK. The input shift register is only used during the first 16 clocks.
    for i in range(16):s.append(f'Asi{i} si{i} ck NULL ss si{i+1} nsi{i+1} ffs')
    # A thermometer code advances on the opposite edge. SO only changes after a falling edge.
    for i in range(1,41):
        src='~ss' if i==1 else f'q{i-1}'
        s.append(f'Ac{i} {src} ~ck NULL ss q{i} nq{i} ffq')
    command=' '.join(('si' if (0x0300>>i)&1 else 'nsi')+str(i+1) for i in range(16))
    s+=['Acmd [q15 nq16 '+command+'] first gateE','Aor [first match] keepp orE',
        'Aflag keepp ~ck NULL ss match matchb ffq',
        'Aoe [match q16 nq40] act gateE',
        'Aou [act '+' '.join('q'+str(j) for j in range(16,41))+'] [ack '+' '.join('v'+str(j) for j in range(16,41))+'] dacE']
    for i,b in enumerate(['bc','bm','bh']):
        terms=[]
        for idx in range(8):
            j=16+8*i+idx
            scale=2**(7-idx)
            bit=f'(floor({b}/{scale})-2*floor({b}/{2*scale}))'
            terms.append(f'{bit}*(v(v{j})-v(v{j+1}))')
        s+=[f'Bdat{i} data{i} 0 V='+'+\n+ '.join(terms)]
    s+=['Bdrive so 0 I=v(ack)*(v(so)-v(vcc)*(v(data0)+v(data1)+v(data2)))/400',
        '.ends BtExtEE']
    return '\n'.join(s)+'\n'
def device(img,bypass=False,late=24):
    return chip()+setrom(img)+f'Xext vdd csb sck si so ack BtExtEE bc={{ec}} bm={{em}} bh={{eh}} late={late:g}n\n'
def fixture():
    return '''Rup vdd csb 10k
Rdn so 0 47k
Ccs csb 0 15p
Csi si 0 15p
Csk sck 0 15p
Cso so 0 15p
'''
def check():
    from local import run,control,edge,np
    for cmd in [0x0300,0x0200,0x0301]:
        image=stored()
        si='PWL(0 0 '
        for j in range(16):
            k=(cmd>>(15-j))&1
            si+=f'{4.5+j}u {k*1.8} {5.42+j}u {k*1.8} '
        s='EEPROM test\nVdd vdd 0 1.8\n'+device(image)+fixture()+"""Vcs csb 0 PWL(0 1.8 3u 1.8 3.01u 0 46u 0 46.01u 1.8)
Vsk sck 0 PULSE(0 1.8 5u 5n 5n 495n 1u)
Vsi si 0 """+si+')\n'+control('48u','20n','v(csb) v(sck) v(si) v(so) v(ack)')
        x=run(s)
        t=x[:,0]
        up=edge(t,x[:,2],.9)
        m=''.join(str(int(z>.9)) for z in np.interp(up,t,x[:,3])[:16])
        d=''.join(str(int(z>.9)) for z in np.interp(up,t,x[:,4])[16:40])
        print('cmd',hex(int(m,2)),'MISO',hex(int(d,2)),'image',image.hex(),'ack',max(x[:,5]))
        assert int(m,2)==cmd
        assert int(d,2)==(int.from_bytes(image,'big') if cmd==0x0300 else 0)
if __name__=='__main__':check()

