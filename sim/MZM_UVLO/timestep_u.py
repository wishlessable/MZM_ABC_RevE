"""Non-loading refinement and readout for both releases in the 518 us interruption test.
The rail stimuli, PGD qualification, all IC transistors, SPI clock and measurement loads are unchanged.
"""
def marker(dt=.2):
    times=[]
    for begin,end in [(480,510),(1210,1270)]:
        count=round((end-begin)/dt)
        assert abs(count*dt-end+begin)<1e-10
        times.extend(begin+i*dt for i in range(count+1))
    marks=' '.join(f'{x:.5f}u {1-i%2}'for i,x in enumerate(times))
    return 'Vtimegrid isolated_grid 0 PWL(0 0 '+marks+')'
def refine(s,dt=.2,observe=True):
    if dt:
        token='chgtol=2e-14" 0 "" 0 "" 0>'
        assert s.count(token)==1
        s=s.replace(token,'chgtol=2e-14" 0 "'+marker(dt=dt)+'" 0 "" 0>')
    if observe:
        nodes=' '.join('v(xboot.xmaster.'+q+')' for q in ['clk','q0','q1','q2','q3','q4','q5'])
        for pre in ('save ','write custom#run#.plot '):
            assert s.count(pre+'v(vdd) ')==1
            s=s.replace(pre+'v(vdd) ',pre+'v(vdd) '+nodes+' ')
    return s

