<Qucs Schematic 26.2.0>
<Properties>
  <View=0,0,2160,1370,0.45,0,0>
  <Grid=10,10,1>
  <DataSet=IcRampD.dat>
  <DataDisplay=IcRampD.dpl>
  <OpenDisplay=1>
  <Script=IcRampD.m>
  <RunScript=0>
  <showFrame=0>
  <FrameText0=RoF>
  <FrameText1=MZM>
  <FrameText2=TSMC 180 nm>
  <FrameText3=Thermal>
</Properties>
<Symbol>
</Symbol>
<Components>
  <S4Q_V VDD 1 192 355 19 -15 0 1 "PWL(0 0 5000u 1.89)" 0 "" 0 "" 0 "" 0 "" 0>
  <GND * 1 192 445 0 0 0 0>
  <S4Q_V VHH 1 526 355 19 -15 0 1 "PWL(0 0 5000u 3.3)" 0 "" 0 "" 0 "" 0 "" 0>
  <GND * 1 526 445 0 0 0 0>
  <Sub XGuard 1 408 688 -110 94 0 0 "UvGuardD.sch" 0>
  <Sub XSingle 1 1124 339 -90 94 0 0 "IcWaitD.sch" 0>
  <C Cl1 1 1586 343 18 -20 0 1 "180 fF" 1 "" 0 "neutral" 0>
  <GND * 1 1586 433 0 0 0 0>
  <Sub XDouble 1 1124 781 -90 94 0 0 "IcWaitD.sch" 0>
  <Lib Extra 1 1586 781 25 -25 0 3 "C:/Users/__WINUSER__/Desktop/Projects/MZM_ABC_RevE_Claude/workspace/user_lib/MZMUVLO" 0 "MimArray" 0 "27.87u" 0 "27.87u" 0 "9" 0>
  <GND * 1 1586 856 0 0 0 0>
  <C Cl2 1 1891 781 18 -20 0 1 "180 fF" 1 "" 0 "neutral" 0>
  <GND * 1 1891 871 0 0 0 0>
  <SPICEINIT INIT 1 97 1217 -30 23 0 0 "set ngbehavior=hs\nset num_threads=1\nset sourcepath = ( . ../../../../QucsWorkspace/models/TSMC18 ../../../../../QucsWorkspace/models/TSMC18 ../../../../../../QucsWorkspace/models/TSMC18 ../../../../../../../QucsWorkspace/models/TSMC18 ../models/TSMC18 )" 0>
  <SpiceModel MODEL 1 591 1217 -34 21 0 0 ".lib 'cmn018_assp_v1d3_usage.l' ff_lib" 0 ".temp 70" 0 ".options method=gear maxord=2 reltol=1e-4 abstol=1e-10 vntol=1e-6 trtol=1" 0 "" 0 "" 0>
  <.CUSTOMSIM RUN 1 1097 1187 0 46 0 0 "save v(vdd) v(vh) v(oc) v(oh) v(pgd) v(one) v(go1) v(pair) v(go2)\ntran 1u 6.2m 0 1u uic\nwrite custom#run#.plot v(vdd) v(vh) v(oc) v(oh) v(pgd) v(one) v(go1) v(pair) v(go2)\ndestroy all" 0 "" 0 "custom#run#.plot" 0>
</Components>
<Wires>
  <192 257 192 325 "vdd" 201 251 34 "">
  <192 385 192 445 "" 0 0 0 "">
  <526 257 526 325 "vh" 535 251 34 "">
  <526 385 526 445 "" 0 0 0 "">
  <162 668 258 668 "vdd" 166 639 48 "">
  <162 708 258 708 "vh" 166 679 48 "">
  <558 648 654 648 "oc" 566 619 48 "">
  <558 688 654 688 "oh" 566 659 48 "">
  <558 728 654 728 "pgd" 566 699 48 "">
  <894 299 994 299 "vdd" 898 270 50 "">
  <894 339 994 339 "pgd" 898 310 50 "">
  <894 379 994 379 "one" 898 350 50 "">
  <1254 339 1354 339 "go1" 1262 310 50 "">
  <1586 245 1586 313 "go1" 1595 239 34 "">
  <1586 373 1586 433 "" 0 0 0 "">
  <894 741 994 741 "vdd" 898 712 50 "">
  <894 781 994 781 "pgd" 898 752 50 "">
  <894 821 994 821 "pair" 898 792 50 "">
  <1254 781 1354 781 "go2" 1262 752 50 "">
  <1586 699 1586 751 "pair" 1595 693 26 "">
  <1586 811 1586 856 "" 0 0 0 "">
  <1891 683 1891 751 "go2" 1900 677 34 "">
  <1891 811 1891 871 "" 0 0 0 "">
</Wires>
<Diagrams>
</Diagrams>
<Paintings>
  <Text 24 9 20 #15354c 0 "D 版慢上电    /    单组与双组计时">
  <Text 1848 17 13 #00776d 0 "TSMC18    /    FF 70 ℃">
  <Line 20 55 2120 0 #b2c8d3 2 1>
  <Text 25 74 13 #275790 0 "两路电源用 5 ms 线性上升，两个 IcWaitD 共用 pgd。读码应在稳定至少 100 µs 后启动。">
  <Rectangle 21 133 774 876 #b2c8d3 2 1 #ffffff 1 0>
  <Text 40 143 15 #00776d 0 "01    双路供电与电源监测">
  <Text 59 894 13 #15354c 0 "核心电源终值 1.89 V，加热电源终值 3.30 V。">
  <Text 59 952 12 #00776d 0 "先看 pgd 时刻，再看两条 go 波形。">
  <Rectangle 817 133 1317 406 #b2c8d3 2 1 #ffffff 1 0>
  <Text 836 143 15 #674394 0 "02    常规计时    /    一组 MIM，9 个单元并联">
  <Text 1784 267 12 #674394 0 "one 为计时节点。">
  <Text 1784 348 12 #15354c 0 "go1 为读码许可。">
  <Text 1784 429 12 #15354c 0 "此路用作对照。">
  <Rectangle 817 560 1317 449 #b2c8d3 2 1 #ffffff 1 0>
  <Text 836 570 15 #00776d 0 "03    慢上电选项    /    并联第二组 MIM，共 18 个单元">
  <Text 1611 785 10 #00776d 0 "9 × 27.87²">
  <Text 875 940 12 #00776d 0 "Extra 接 pair。两路 go 各接 180 fF。闭环见 BiasIC_DRamp。">
  <Line 25 1049 2100 0 #b2c8d3 2 1>
  <Text 1374 1175 14 #00776d 0 "F2    /    双组电容延时对照">
  <Text 1374 1239 12 #15354c 0 "两个 IcWaitD 独立计时，本图不接 SPI 总线。">
</Paintings>
