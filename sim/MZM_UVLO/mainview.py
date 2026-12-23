"""Selected C2 system under the same stimuli as A and B. Electrical comparison to the low-VH C2 test."""
from quietview import *
MAIN='BiasIC_Main'
def grid_main():
    return [(480,516,.1),(159999.8,160016,.006),(160013,160015.7,.003),
            (162007,162018,.05),(162385,162453,.1),
            (320012,320023,.005),(320016.5,320020.5,.001),
            (322006,322020,.02),(322010,322014.5,.003),(322011.4,322013.5,.0004),(322390,322458,.1)]
def create():
    s=(D/'diagnostics'/'BiasIC_Trip'/'BiasIC_Trip.sch').read_text('utf8')
    s=rename(s).replace('BiasIC_Trip',MAIN).replace('UvGuard','UvGuardC')
    s=s.replace('双路欠压与恢复','方案 C2 双路欠压与恢复').replace('13–19    片上电源管理','13–19    方案 C2 片上电源管理')
    s=s.replace('IcWait2 使用片上 MIM 计时，随后发出 go。','IcWait2 的 MStop 已缩窄，foot 增加 MIM。')
    s=inline(s,MAIN,grid_main())
    save(MAIN+'.sch',s)
    d=(SNAP/'BiasIC_Margin.dpl').read_text('utf8').replace('BiasIC_Margin',MAIN).replace('方案 B ','方案 C2 ')
    save(MAIN+'.dpl',d)
def check_main(s):
    src=(PREVIEW/(NEW+'_export.cir')).read_text('utf8')
    base=(PREVIEW/'BiasIC_Trip_export.cir').read_text('utf8')
    def shape(a):
        return '\n'.join(r for r in normalized(a).splitlines() if not r.startswith(('VDD ','VHH ','tran ')))
    assert shape(s)==shape(src),'C2 system changed outside the power stimuli'
    for k in ('VDD ','VHH ','tran '):
        assert [r for r in base.splitlines()if r.startswith(k)]==[r for r in s.splitlines()if r.startswith(k)]
    assert s.count('Vlocalmesh isolated_grid 0')==1
    return base_net(s)
if __name__=='__main__':
    create();s=nat.export(MAIN);check_main(s)
    print('Same C2 design, identical rail stimuli and duration as A.',flush=True)
    if '--run'in sys.argv:qsim.execute_gui(MAIN)

