<Qucs Schematic 26.2.0>
<Properties>
  <View=0,0,1860,903,0.5,0,0>
  <Grid=10,10,1>
  <DataSet=UvPermitD.dat>
  <DataDisplay=UvPermitD.dpl>
  <OpenDisplay=0>
  <Script=UvPermitD.m>
  <RunScript=0>
  <showFrame=0>
  <FrameText0=RoF>
  <FrameText1=MZM>
  <FrameText2=TSMC 180 nm>
  <FrameText3=Thermal>
</Properties>
<Symbol>
  <.ID -90 96 X>
  <Rectangle -100 -90 200 180 #674394 3 1 #ffffff 1 0>
  <Text -87 -83 12 #674394 0 "UvPermitD">
  <.PortSym -130 -40 1 0>
  <Line -130 -40 30 0 #674394 2 1>
  <Text -91 -52 10 #15354c 0 "vd">
  <.PortSym -130 0 2 0>
  <Line -130 0 30 0 #674394 2 1>
  <Text -91 -12 10 #15354c 0 "pgd">
  <.PortSym -130 40 3 0>
  <Line -130 40 30 0 #674394 2 1>
  <Text -91 28 10 #15354c 0 "ready">
  <.PortSym 130 0 4 180>
  <Line 130 0 -30 0 #674394 2 1>
  <Text 60 -12 10 #15354c 0 "arm">
</Symbol>
<Components>
  <Lib Rpd 1 226 354 26 -27 0 1 "C:/Users/__WINUSER__/Desktop/Projects/MZM_ABC_RevE_Claude/workspace/user_lib/TSMC18" 0 "Rpoly" 0 "2400u" 0 "2.5u" 0>
  <GND * 1 226 463 0 0 0 0>
  <Sub XPair 1 869 350 -90 94 0 0 "BtNd2.sch" 0>
  <Sub XArm 1 1522 350 -90 74 0 0 "BtInv4.sch" 0>
  <Port P1 1 100 833 -46 -14 0 0 "1" 1 "analog" 0 "v" 0 "" 0>
  <Port P2 1 560 833 -46 -14 0 0 "2" 1 "analog" 0 "v" 0 "" 0>
  <Port P3 1 1020 833 -46 -14 0 0 "3" 1 "analog" 0 "v" 0 "" 0>
  <Port P4 1 1480 833 -46 -14 0 0 "4" 1 "analog" 0 "v" 0 "" 0>
</Components>
<Wires>
  <226 242 226 324 "ready" 235 236 41 "">
  <226 384 226 463 "" 0 0 0 "">
  <639 310 739 310 "vd" 643 281 50 "">
  <639 350 739 350 "pgd" 643 321 50 "">
  <639 390 739 390 "ready" 643 361 50 "">
  <999 350 1099 350 "holdb" 1007 321 50 "">
  <1292 330 1392 330 "vd" 1296 301 50 "">
  <1292 370 1392 370 "holdb" 1296 341 50 "">
  <1652 350 1752 350 "arm" 1660 321 50 "">
  <100 833 190 833 "vd" 108 804 45 "">
  <560 833 650 833 "pgd" 568 804 45 "">
  <1020 833 1110 833 "ready" 1028 804 45 "">
  <1480 833 1570 833 "arm" 1488 804 45 "">
</Wires>
<Diagrams>
</Diagrams>
<Paintings>
  <Text 24 9 20 #15354c 0 "片上供电就绪门    /    UvPermitD">
  <Text 1548 17 13 #00776d 0 "可选    /    VDD 域">
  <Line 20 55 1820 0 #b2c8d3 2 1>
  <Text 25 74 13 #275790 0 "只有片上监测通过且上游给出 ready 时，才允许定时电容充电。任一输入撤销，计时器复位。">
  <Rectangle 22 138 510 510 #b2c8d3 2 1 #ffffff 1 0>
  <Text 41 148 15 #ae4916 0 "01    就绪输入下拉">
  <Text 252 358 10 #275790 0 "2400 / 2.5">
  <Text 45 520 12 #ae4916 0 "ready 为推挽信号，高电平与 VDD 同域。">
  <Text 45 574 12 #15354c 0 "下拉用于静态缺省。禁止直接接入 3.3 V。">
  <Rectangle 554 138 630 510 #b2c8d3 2 1 #ffffff 1 0>
  <Text 573 148 15 #275790 0 "02    双输入与非门">
  <Text 586 520 12 #275790 0 "pgd 来自 UvGuardD。ready 由上游电源时序电路产生。">
  <Text 586 574 12 #15354c 0 "双击 XPair 查看两只并联 PMOS 和两只串联 NMOS。">
  <Rectangle 1206 138 631 510 #b2c8d3 2 1 #ffffff 1 0>
  <Text 1225 148 15 #00776d 0 "03    恢复极性，驱动定时器">
  <Text 1233 520 12 #00776d 0 "arm 接 IcWaitD 的 pgd 输入。">
  <Text 1233 574 12 #15354c 0 "输入需主动拉低。高阻释放的时序受外部电容影响。">
  <Line 20 694 1820 0 #b2c8d3 2 1>
  <Text 32 714 12 #275790 0 "沿用 BtNd2、BtInv4。Rpd 为高阻多晶硅，标注 L / W，单位 µm。图中没有焊盘、ESD、跨电压域转换或外部就绪发生器。">
</Paintings>
