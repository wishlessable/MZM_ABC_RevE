<Qucs Schematic 26.2.0>
<Properties>
  <View=0,0,2350,1272,0.481,0,0>
  <Grid=10,10,1>
  <DataSet=BtOsc.dat>
  <DataDisplay=BtOsc.dpl>
  <OpenDisplay=0>
  <Script=BtOsc.m>
  <RunScript=0>
  <showFrame=0>
  <FrameText0=RoF>
  <FrameText1=MZM>
  <FrameText2=TSMC 180 nm>
  <FrameText3=Thermal>
</Properties>
<Symbol>
  <.ID -90 76 X>
  <Rectangle -100 -70 200 140 #00776d 3 1 #ffffff 1 0>
  <Text -87 -63 12 #00776d 0 "BtOsc">
  <.PortSym -130 -20 1 0>
  <Line -130 -20 30 0 #00776d 2 1>
  <Text -91 -32 10 #15354c 0 "vp">
  <.PortSym -130 20 2 0>
  <Line -130 20 30 0 #00776d 2 1>
  <Text -91 8 10 #15354c 0 "run">
  <.PortSym 130 -20 3 180>
  <Line 130 -20 -30 0 #00776d 2 1>
  <Text 60 -32 10 #15354c 0 "clk">
  <.PortSym 130 20 4 180>
  <Line 130 20 -30 0 #00776d 2 1>
  <Text 70 8 10 #15354c 0 "rc">
</Symbol>
<Components>
  <Port P1 1 88 1217 -59 -14 0 0 "1" 1 "analog" 0 "v" 0 "" 0>
  <Port P2 1 298 1217 -59 -14 0 0 "2" 1 "analog" 0 "v" 0 "" 0>
  <Port P3 1 508 1217 -59 -14 0 0 "3" 1 "analog" 0 "v" 0 "" 0>
  <Port P4 1 718 1217 -59 -14 0 0 "4" 1 "analog" 0 "v" 0 "" 0>
  <Sub Xa 1 284 352 -90 74 0 0 "BtInv.sch" 0>
  <Sub Xb 1 1000 332 -90 74 0 0 "BtInv.sch" 0>
  <Sub Xc 1 1716 332 -90 94 0 0 "BtNd2.sch" 0>
  <Lib R0 1 568 352 -20 -49 0 0 "C:/Users/__WINUSER__/Desktop/Projects/MZM_ABC_RevE_Claude/workspace/user_lib/TSMC18" 0 "Rpoly" 0 "1050u" 0 "2.5u" 0>
  <Lib C0 1 749 471 -20 -49 0 0 "C:/Users/__WINUSER__/Desktop/Projects/MZM_ABC_RevE_Claude/workspace/user_lib/TSMC18" 0 "Cmim" 0 "20u" 0 "20u" 0>
  <GND * 1 833 471 0 0 0 0>
  <Lib R1 1 1284 332 -20 -49 0 0 "C:/Users/__WINUSER__/Desktop/Projects/MZM_ABC_RevE_Claude/workspace/user_lib/TSMC18" 0 "Rpoly" 0 "1050u" 0 "2.5u" 0>
  <Lib C1 1 1465 451 -20 -49 0 0 "C:/Users/__WINUSER__/Desktop/Projects/MZM_ABC_RevE_Claude/workspace/user_lib/TSMC18" 0 "Cmim" 0 "20u" 0 "20u" 0>
  <GND * 1 1549 451 0 0 0 0>
  <Lib R2 1 2000 332 -20 -49 0 0 "C:/Users/__WINUSER__/Desktop/Projects/MZM_ABC_RevE_Claude/workspace/user_lib/TSMC18" 0 "Rpoly" 0 "1050u" 0 "2.5u" 0>
  <Lib C2 1 2181 451 -20 -49 0 0 "C:/Users/__WINUSER__/Desktop/Projects/MZM_ABC_RevE_Claude/workspace/user_lib/TSMC18" 0 "Cmim" 0 "20u" 0 "20u" 0>
  <GND * 1 2265 451 0 0 0 0>
  <Sub Xclk 1 334 852 -90 94 0 0 "BtNd2.sch" 0>
  <Sub Xbf 1 869 832 -90 74 0 0 "BtInv4.sch" 0>
</Components>
<Wires>
  <88 1217 178 1217 "vp" 96 1188 45 "">
  <298 1217 388 1217 "run" 306 1188 45 "">
  <508 1217 598 1217 "clk" 516 1188 45 "">
  <718 1217 808 1217 "rc" 726 1188 45 "">
  <48 332 154 332 "vp" 52 303 53 "">
  <48 372 154 372 "rc" 52 343 53 "">
  <764 312 870 312 "vp" 768 283 53 "">
  <1480 292 1586 292 "vp" 1484 263 53 "">
  <1480 372 1586 372 "run" 1484 343 53 "">
  <414 352 538 352 "x1" 452 322 62 "">
  <598 352 676 352 "" 0 0 0 "">
  <676 352 870 352 "c1" 714 322 97 "">
  <676 352 676 471 "" 0 0 0 "">
  <676 471 719 471 "" 0 0 0 "">
  <779 471 833 471 "" 0 0 0 "">
  <1130 332 1254 332 "x2" 1168 302 62 "">
  <1314 332 1392 332 "" 0 0 0 "">
  <1392 332 1586 332 "c2" 1430 302 97 "">
  <1392 332 1392 451 "" 0 0 0 "">
  <1392 451 1435 451 "" 0 0 0 "">
  <1495 451 1549 451 "" 0 0 0 "">
  <1846 332 1970 332 "x3" 1884 302 62 "">
  <2030 332 2108 332 "" 0 0 0 "">
  <2108 332 2230 332 "rc" 2146 302 61 "">
  <2108 332 2108 451 "" 0 0 0 "">
  <2108 451 2151 451 "" 0 0 0 "">
  <2211 451 2265 451 "" 0 0 0 "">
  <98 812 204 812 "vp" 102 783 53 "">
  <98 852 204 852 "x1" 102 823 53 "">
  <98 892 204 892 "run" 102 863 53 "">
  <633 812 739 812 "vp" 637 783 53 "">
  <999 832 1105 832 "clk" 1007 803 53 "">
  <464 852 739 852 "genb" 502 822 137 "">
</Wires>
<Diagrams>
</Diagrams>
<Paintings>
  <Text 24 9 20 #15354c 0 "MZM    /    三级 RC 时钟与自停     ·     BtOsc">
  <Text 2038 17 13 #00776d 0 "TSMC18    /    1.8 V">
  <Line 20 55 2310 0 #b2c8d3 2 1>
  <Text 25 74 13 #275790 0 "三级 RC 形成振荡。run 低时停钟并把 rc 充到电源电压。元件尺寸单位为 µm。">
  <Line 20 1120 2310 0 #b2c8d3 2 1>
  <Text 22 1130 12 #275790 0 "端口    /    标号与上层符号一致，vp 为数字电源，衬底接相应电源轨">
  <Rectangle 20 130 2307 471 #b2c8d3 2 1 #ffffff 1 0>
  <Text 39 140 15 #00776d 0 "01    三级 RC 环路    /    run 为高时振荡">
  <Rectangle 20 625 1162 466 #b2c8d3 2 1 #ffffff 1 0>
  <Text 39 635 15 #00776d 0 "02    时钟门控与缓冲">
  <Rectangle 1203 625 1124 466 #b2c8d3 2 1 #ffffff 1 0>
  <Text 1222 635 15 #00776d 0 "03    内部节点">
  <Text 504 386 11 #00695e 0 "1050 / 2.5">
  <Text 685 505 11 #00695e 0 "20 / 20">
  <Text 1220 366 11 #00695e 0 "1050 / 2.5">
  <Text 1401 485 11 #00695e 0 "20 / 20">
  <Text 1936 366 11 #00695e 0 "1050 / 2.5">
  <Text 2117 485 11 #00695e 0 "20 / 20">
  <Text 1249 729 15 #15354c 0 "run 为低时，第三级输出 x3 被拉高，rc 随后充电。">
  <Text 1249 814 15 #15354c 0 "run 为高时，x1 的翻转经门控产生内部时钟 clk。">
  <Text 1249 899 15 #15354c 0 "移位与片外 SCK 在第 40 拍截止，内部再多计一拍。">
  <Text 1249 984 15 #245f95 0 "电阻标注 L / W，MIM 电容标注边长，尺寸单位 µm。">
</Paintings>
