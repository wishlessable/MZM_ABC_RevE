<Qucs Schematic 26.2.0>
<Properties>
  <View=0,0,2460,1530,0.39,0,0>
  <Grid=10,10,1>
  <DataSet=IcPinD.dat>
  <DataDisplay=IcPinD.dpl>
  <OpenDisplay=1>
  <Script=IcPinD.m>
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
  <S4Q_V VDD 1 157 335 19 -15 0 1 "1.89" 0 "" 0 "" 0 "" 0 "" 0>
  <GND * 1 157 425 0 0 0 0>
  <S4Q_V Vcmd 1 157 672 19 -15 0 1 "PWL(0 1.89 50n 1.89 60n 0)" 0 "" 0 "" 0 "" 0 "" 0>
  <GND * 1 157 762 0 0 0 0>
  <R Rdrv 1 728 344 -34 24 0 0 "1 kOhm" 1 "26.85" 0 "0.0" 0 "0.0" 0 "26.85" 0 "european" 0>
  <C Cpin1 1 984 344 18 -20 0 1 "2 pF" 1 "" 0 "neutral" 0>
  <GND * 1 984 434 0 0 0 0>
  <Sub XPermit1 1 1378 344 -90 94 0 0 "UvPermitD.sch" 0>
  <Sub XWait1 1 1900 344 -90 94 0 0 "IcWaitD.sch" 0>
  <C Cgo1 1 2267 344 18 -20 0 1 "180 fF" 1 "" 0 "neutral" 0>
  <GND * 1 2267 434 0 0 0 0>
  <Relais Sopen 1 728 825 56 -12 0 0 "0.945 V" 0 "0 V" 0 "1" 0 "1e12" 0 "26.85" 0>
  <GND * 1 698 915 0 0 0 0>
  <C Cpin2 1 984 825 18 -20 0 1 "2 pF" 1 "" 0 "neutral" 0>
  <GND * 1 984 915 0 0 0 0>
  <Sub XPermit2 1 1378 825 -90 94 0 0 "UvPermitD.sch" 0>
  <Sub XWait2 1 1900 825 -90 94 0 0 "IcWaitD.sch" 0>
  <C Cgo2 1 2267 825 18 -20 0 1 "180 fF" 1 "" 0 "neutral" 0>
  <GND * 1 2267 915 0 0 0 0>
  <SPICEINIT INIT 1 115 1406 -30 23 0 0 "set ngbehavior=hs\nset num_threads=1\nset sourcepath = ( . ../../../../QucsWorkspace/models/TSMC18 ../../../../../QucsWorkspace/models/TSMC18 ../../../../../../QucsWorkspace/models/TSMC18 ../../../../../../../QucsWorkspace/models/TSMC18 ../models/TSMC18 )" 0>
  <SpiceModel MODEL 1 738 1406 -34 21 0 0 ".lib 'cmn018_assp_v1d3_usage.l' tt_lib" 0 ".temp 70" 0 ".options method=gear maxord=2 reltol=1e-4 vntol=1e-6 abstol=1e-11 itl4=150 trtol=1 chgtol=2e-15" 0 "" 0 "" 0>
  <.CUSTOMSIM RUN 1 1472 1376 0 46 0 0 "save v(vdd) v(cmd) v(rdy1) v(rdy2) v(arm1) v(arm2) v(ct1) v(ct2) v(go1) v(go2)\ntran 1n 3u 0 1n\nwrite custom#run#.plot v(vdd) v(cmd) v(rdy1) v(rdy2) v(arm1) v(arm2) v(ct1) v(ct2) v(go1) v(go2)\ndestroy all" 0 "" 0 "custom#run#.plot" 0>
</Components>
<Wires>
  <157 237 157 305 "vdd" 166 231 34 "">
  <157 365 157 425 "" 0 0 0 "">
  <157 574 157 642 "cmd" 166 568 34 "">
  <157 702 157 762 "" 0 0 0 "">
  <603 344 698 344 "cmd" 607 315 47 "">
  <758 344 853 344 "rdy1" 766 315 47 "">
  <984 246 984 314 "rdy1" 993 240 34 "">
  <984 374 984 434 "" 0 0 0 "">
  <1153 304 1248 304 "vdd" 1157 275 47 "">
  <1153 344 1248 344 "vdd" 1157 315 47 "">
  <1153 384 1248 384 "rdy1" 1157 355 47 "">
  <1508 344 1603 344 "arm1" 1516 315 47 "">
  <1675 304 1770 304 "vdd" 1679 275 47 "">
  <1675 344 1770 344 "arm1" 1679 315 47 "">
  <1675 384 1770 384 "ct1" 1679 355 47 "">
  <2030 344 2125 344 "go1" 2038 315 47 "">
  <2267 246 2267 314 "go1" 2276 240 34 "">
  <2267 374 2267 434 "" 0 0 0 "">
  <611 795 698 795 "cmd" 615 766 43 "">
  <698 855 698 915 "" 0 0 0 "">
  <758 729 758 795 "vdd" 767 723 33 "">
  <758 855 758 929 "rdy2" 767 913 37 "">
  <984 727 984 795 "rdy2" 993 721 34 "">
  <984 855 984 915 "" 0 0 0 "">
  <1153 785 1248 785 "vdd" 1157 756 47 "">
  <1153 825 1248 825 "vdd" 1157 796 47 "">
  <1153 865 1248 865 "rdy2" 1157 836 47 "">
  <1508 825 1603 825 "arm2" 1516 796 47 "">
  <1675 785 1770 785 "vdd" 1679 756 47 "">
  <1675 825 1770 825 "arm2" 1679 796 47 "">
  <1675 865 1770 865 "ct2" 1679 836 47 "">
  <2030 825 2125 825 "go2" 2038 796 47 "">
  <2267 727 2267 795 "go2" 2276 721 34 "">
  <2267 855 2267 915 "" 0 0 0 "">
</Wires>
<Diagrams>
</Diagrams>
<Paintings>
  <Text 24 9 20 #15354c 0 "就绪输入撤销    /    主动拉低与断开驱动">
  <Text 2148 17 13 #00776d 0 "TT    /    70 ℃">
  <Line 20 55 2420 0 #b2c8d3 2 1>
  <Text 25 74 13 #275790 0 "两路均从已放行的直流工作点开始。PGD 固定接 VDD，先单独核对输入驱动与片上计时器输出的关系。">
  <Rectangle 24 132 470 940 #b2c8d3 2 1 #ffffff 1 0>
  <Text 43 142 15 #674394 0 "01    共用电源与命令">
  <Text 227 297 15 #674394 0 "1.89 V">
  <Text 227 359 13 #15354c 0 "PGD 接 VDD">
  <Text 227 606 13 #674394 0 "50 ns 发出撤销命令">
  <Text 227 661 13 #15354c 0 "60 ns 降到 0 V">
  <Text 61 877 14 #674394 0 "两路 READY 均外接 2 pF。">
  <Text 61 940 13 #15354c 0 "GO 的负载均为 180 fF。">
  <Rectangle 514 132 1918 460 #b2c8d3 2 1 #ffffff 1 0>
  <Text 533 142 15 #00776d 0 "02    主动拉低    /    源阻抗 1 kΩ">
  <Text 566 502 14 #00776d 0 "命令电压经串联电阻直接驱动 rdy1。撤销时，外部驱动和内部下拉都参与放电。">
  <Rectangle 514 613 1918 460 #b2c8d3 2 1 #ffffff 1 0>
  <Text 533 623 15 #275790 0 "03    断开驱动    /    仅由片上 Rpd 放电">
  <Text 566 983 14 #275790 0 "命令降到 0.945 V 时，理想受控开关断开。rdy2 经 UvPermitD 内的高阻多晶硅电阻放电。">
  <Rectangle 24 1092 2408 205 #b2c8d3 2 1 #ffffff 1 0>
  <Text 43 1102 15 #ae4916 0 "04    判断条件">
  <Text 60 1175 14 #ae4916 0 "在 50 ns 后再过 500 ns 检查 GO 是否已降至 0.3 倍 VDD 以下。开关导通电阻 1 Ω，断开电阻 1 TΩ。">
  <Text 60 1234 13 #15354c 0 "本页固定电源，采用直流初态。2 pF 为外加假设，没有加入焊盘、封装或 ESD 模型。整机响应另见第 13 张图。">
  <Text 214 1386 14 #275790 0 "工艺模型搜索路径">
  <Text 837 1386 14 #275790 0 "工艺角与温度">
  <Text 1649 1386 14 #275790 0 "从直流工作点开始瞬态分析">
</Paintings>
