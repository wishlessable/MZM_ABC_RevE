"""Map each physical square MIM cell to the PDK parallel factor mf.
The original timing goal was 13.49 pF with 2.776 pF for power qualification.
The PDK documents a 4 ... 30 um range in each dimension in the 2T, 2.0 fF family.
"""
from envu import *
MIMS={'Cd':(26.81,2),'Store':(27.87,9),'Timer':(27.87,9),'Extra':(27.87,9)}
LIB=PROJECT.parent/'user_lib'/'MZMUVLO.lib'
def install():
    src=D/'MZMUVLO.lib'
    if not LIB.exists():LIB.write_bytes(src.read_bytes())
    if LIB.read_bytes()!=src.read_bytes():raise FileExistsError('Existing user library was not replaced: '+str(LIB))
    print('Registered native MIM bank',LIB)
def component(n,w,l):
    a,t=MIMS[n]
    assert 4<=w<=30 and 4<=l<=30 and abs(l-w)<.00001
    return f'mimcap_2p0_sin_3ds lt={l:g}u wt={w:g}u mf={t}'
def check_part(n,w,l):
    a,t=MIMS[n]
    assert w==l==a,(w,l,a)
    return ['MZMUVLO_MimArray',f'Lt={l:g}U',f'Wt={w:g}U',f'Npar={t}']
def adjust(s):
    # Upgrade either an original drawing or a fresh native rendering before saving it.
    def each(m):
        line=m[0]
        if 'MZMUVLO' in line:return line
        n=m[1];side,count=MIMS[n]
        q=LIB.with_suffix('').as_posix()
        assert 'TSMC18" 0 "Cmim"' in line
        return line.split('"')[0]+f'"{q}" 0 "MimArray" 0 "{side:g}u" 0 "{side:g}u" 0 "{count}" 0>'
    s=re.sub(r'(?m)^  <Lib (?:' + '(' + '|'.join(MIMS) + ')) '+r'[^\n]+?"Cmim"[^\n]+$',each,s)
    for a,b in [
        ('单只 84 × 84 µm 片上 MIM','一组 MIM，9 个单元并联'),('并联第二只 84 × 84 µm 片上 MIM','并联第二组 MIM，共 18 个单元'),
        ('片上 MIM 为 84 × 84 µm。','片上 MIM 为 9 个单元并联。'),
        ('片上计时电容为 84 × 84 µm。','片上计时采用 9 个边长 27.87 µm 的 MIM 单元。'),
        ('84 × 84','9 × 27.87²'),('38 × 38','2 × 26.81²'),
        ('等待电容为 84 µm','等待电容由 9 个单元组成'),
        ('第二只片上 MIM','第二组片上 MIM'),('另一只 MIM','另一组 MIM'),
        ('一只和两只计时电容','一组和两组计时电容'),('双电容','双组电容'),('单电容','单组电容'),
        ('一只 MIM','一组 MIM'),('两只 MIM','两组 MIM')]:
        s=s.replace(a,b)
    return s
def retrofit():
    from uview import save
    install()
    base=D/'diagnostics'/'single_plate'/'Qucs'
    for original in base.iterdir():
        if original.suffix not in ('.sch','.dpl'):continue
        old=original.read_text('utf8')
        new=adjust(old)
        if old!=new:
            assert adjust(new)==new
            print('native',original.name)
            save(original.name,new)
    assert sum(p.read_text('utf8').count('MimArray"')for p in SNAP.glob('*.sch'))==5
if __name__=='__main__':retrofit()
def canonical(src):
    """For a comparison to the quarantined prototype, undo exactly the explicit MIM substitution.
    Sorting independent subcircuit definitions allows the library inclusion order to change.
    This is *not* used in SPICE or for any measurement.
    """
    units={};top=[];block=None;key=''
    for ln in src.splitlines():
        if not ln.strip():continue
        if ln.lower().startswith('.subckt '):
            assert block is None
            block=[];key=ln.split()[1]
        if ' MZMUVLO_MimArray ' in ln and ln.startswith('X'):
            n=ln.split()[0][1:]
            a,rep=MIMS[n]
            lhs=' '.join(check_part(n,a,a))
            assert ln.endswith(lhs),ln
            old=38 if n=='Cd'else 84
            ln=ln.replace(lhs,f'TSMC18_Cmim Lt={old}U Wt={old}U')
        if block is not None:
            block.append(ln)
            if ln.lower().startswith('.ends'):
                if key=='MZMUVLO_MimArray':
                    assert '\n'.join(block) in LIB.read_text('utf8')
                else:
                    assert key not in units
                    units[key]=tuple(block)
                block=None
        else:top.append(ln)
    assert block is None
    return (tuple(top),tuple(sorted(units.items())))
def same_without_arrays(before,current):
    assert 'MZMUVLO_MimArray' not in before and 'MZMUVLO_MimArray' in current
    u,v=canonical(before),canonical(current)
    assert u==v,'Unexpected device, stimulus, or wiring change after conversion to MIM banks.'
    return True
