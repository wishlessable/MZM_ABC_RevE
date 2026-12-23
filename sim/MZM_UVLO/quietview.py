"""C2 Qucs-S source. Preserve C as a control. No detector or digital logic edits."""
from heatview import *
import qsim
import c2u
OLD='BiasIC_Window'
NEW='BiasIC_Quiet'
STOP='XMStop 0 foot gob 0 0 TSMC18_NMOS18 W=2U L=0.6U'
STOP2=STOP.replace('W=2U',f'W={c2u.WSTOP:g}U')
BUCKET=f'XBucket 0 foot 0 TSMC18_Cmim Lt={c2u.SIDE:g}U Wt={c2u.SIDE:g}U'
def rename(s):
    for item in ('IcWait','IcMaster','IcBoot'):s=s.replace(item,item+'2')
    return s.replace(OLD,NEW).replace('方案 C ','方案 C2 ')
def placed():
    for k in ['IcWait','IcMaster','IcBoot']:
        s=rename((SNAP/(k+'.sch')).read_text('utf8'))
        if k=='IcWait':
            r=next(r for r in s.splitlines() if '<Lib MStop ' in r)
            line=r.replace('"2u" 0 "0.6u"',f'"{c2u.WSTOP:g}u" 0 "0.6u"')
            assert r!=line
            lib=r.split('"')[1]
            cap=f'  <Lib Bucket 1 446 862 26 -23 0 3 "{lib}" 0 "Cmim" 0 "{c2u.SIDE:g}u" 0 "{c2u.SIDE:g}u" 0>'
            s=s.replace(r,line+'\n'+cap+'\n  <GND * 1 446 948 0 0 0 0>')
            prev='  <259 715 259 843 "foot" 281 771 70 "">'
            assert prev in s
            s=s.replace(prev,'''  <259 715 259 770 "" 0 0 0 "">
  <259 770 259 843 "" 0 0 0 "">
  <259 770 446 770 "foot" 334 742 95 "">
  <446 770 446 832 "" 0 0 0 "">
  <446 892 446 948 "" 0 0 0 "">''')
            s=s.replace('<Text 319 879 10 #275790 0 "2 / 0.6">',f'<Text 319 879 10 #275790 0 "{c2u.WSTOP:g} / 0.6">\n  <Text 472 869 10 #00776d 0 "{c2u.SIDE:g} × {c2u.SIDE:g}">')
            s=s.replace('片上计时与欠压复位    /    IcWait2','计时开关瞬态抑制    /    IcWait2')
            s=s.replace('MEn 和 MStop 同时导通才开始计时。','MStop 的宽度从 2 µm 降至 0.4 µm。').replace('gob 变低后切断直流通路。','Bucket 减小 foot 在停表时的负向跳变。')
            s=s.replace('电阻标 L / W，MOS 标 W / L。','电阻标 L / W，MOS 标 W / L，电容标边长。')
        save(k+'2.sch',s)
def full():
    s=rename((SNAP/(OLD+'.sch')).read_text('utf8'))
    s=s.replace('IcWait2 使用片上 MIM 计时，随后发出 go。','IcWait2 的 MStop 已缩窄，foot 增加 MIM。')
    save(NEW+'.sch',s)
    s=rename((SNAP/(OLD+'.dpl')).read_text('utf8'))
    s=s.replace('片上计时与 B 版相同。','计时器改用 IcWait2。')
    save(NEW+'.dpl',s)
def base_net(s):
    assert s.count(BUCKET)==s.count(STOP2)==1 and 'IcMaster2' in s and 'IcBoot2' in s
    q=s.replace(BUCKET+'\n','').replace(STOP2,STOP)
    for name in ['IcMaster','IcBoot','IcWait']:q=q.replace(name+'2',name)
    return q.replace(NEW,OLD)
def normalized(n):
    return '\n'.join(r.strip() for r in n.splitlines() if r.strip() and not r.startswith(('*','Vlocalmesh ')))
def verify(s):
    original=(PREVIEW/(OLD+'_export.cir')).read_text('utf8')
    q=base_net(s)
    assert normalized(original)==normalized(q),'C2 netlist changed outside the revised switch and capacitor'
    assert s.count('Vlocalmesh isolated_grid 0')==1
    return q
def generate():
    placed();full()
    s=nat.export(NEW);verify(s)
    print('Only MStop and XBucket changed.',flush=True)
    for k in ['IcWait2','IcMaster2','IcBoot2']:nat.render(k,'.sch')
    if '--run' in sys.argv:qsim.execute_gui(NEW)
if __name__=='__main__':generate()

