<Qucs Schematic 26.2.0>
<Properties>
  <View=0,0,1160,802,0.68,0,0>
  <Grid=10,10,1>
  <DataSet=BtInv20.dat>
  <DataDisplay=BtInv20.dpl>
  <OpenDisplay=0>
  <Script=BtInv20.m>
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
  <Text -87 -63 12 #00776d 0 "BtInv20">
  <.PortSym -130 -20 1 0>
  <Line -130 -20 30 0 #00776d 2 1>
  <Text -91 -32 10 #15354c 0 "vp">
  <.PortSym -130 20 2 0>
  <Line -130 20 30 0 #00776d 2 1>
  <Text -91 8 10 #15354c 0 "a">
  <.PortSym 130 0 3 180>
  <Line 130 0 -30 0 #00776d 2 1>
  <Text 80 -12 10 #15354c 0 "y">
</Symbol>
<Components>
  <Port P1 1 88 747 -59 -14 0 0 "1" 1 "analog" 0 "v" 0 "" 0>
  <Port P2 1 298 747 -59 -14 0 0 "2" 1 "analog" 0 "v" 0 "" 0>
  <Port P3 1 508 747 -59 -14 0 0 "3" 1 "analog" 0 "v" 0 "" 0>
  <Lib Mgp 1 290 280 65 -22 1 0 "C:/Users/__WINUSER__/Desktop/Projects/MZM_ABC_RevE_Claude/workspace/user_lib/TSMC18" 0 "PMOS18" 0 "40u" 0 "0.36u" 0>
  <Lib Mgn 1 290 470 65 -22 0 0 "C:/Users/__WINUSER__/Desktop/Projects/MZM_ABC_RevE_Claude/workspace/user_lib/TSMC18" 0 "NMOS18" 0 "20u" 0 "0.36u" 0>
  <GND * 1 290 538 0 0 0 0>
</Components>
<Wires>
  <88 747 178 747 "vp" 96 718 45 "">
  <298 747 388 747 "a" 306 718 45 "">
  <508 747 598 747 "y" 516 718 45 "">
  <180 280 260 280 "a" 184 251 40 "">
  <310 280 328 280 "" 0 0 0 "">
  <328 232 328 280 "" 0 0 0 "">
  <290 232 328 232 "" 0 0 0 "">
  <290 232 290 250 "" 0 0 0 "">
  <215 232 290 232 "vp" 219 203 37 "">
  <180 470 260 470 "a" 184 441 40 "">
  <310 470 328 470 "" 0 0 0 "">
  <328 470 328 518 "" 0 0 0 "">
  <290 518 328 518 "" 0 0 0 "">
  <290 500 290 518 "" 0 0 0 "">
  <290 518 290 538 "" 0 0 0 "">
  <290 310 290 375 "" 0 0 0 "">
  <290 375 290 440 "" 0 0 0 "">
  <290 375 420 375 "y" 298 346 65 "">
</Wires>
<Diagrams>
</Diagrams>
<Paintings>
  <Text 24 9 20 #15354c 0 "MZM    /    反相缓冲     ·     BtInv20">
  <Text 848 17 13 #00776d 0 "TSMC18    /    1.8 V">
  <Line 20 55 1120 0 #b2c8d3 2 1>
  <Text 25 74 13 #275790 0 "时钟与总线末级，尺寸为 W / L，单位 µm。未包括焊盘、ESD 及键合线。">
  <Line 20 650 1120 0 #b2c8d3 2 1>
  <Text 22 660 12 #275790 0 "端口    /    标号与上层符号一致，vp 为数字电源，衬底接相应电源轨">
  <Rectangle 22 130 528 490 #b2c8d3 2 1 #ffffff 1 0>
  <Text 41 140 15 #00776d 0 "反相器">
  <Text 355 284 10 #00776d 0 "40 / 0.36">
  <Text 355 474 10 #275790 0 "20 / 0.36">
  <Rectangle 570 130 560 490 #b2c8d3 2 1 #ffffff 1 0>
  <Text 589 140 15 #275790 0 "端口和驱动级">
  <Text 604 220 14 #275790 0 "a     /    数字输入">
  <Text 604 290 14 #275790 0 "y     /    反相输出">
  <Text 604 360 14 #275790 0 "vp   /    1.8 V 逻辑电源">
  <Text 604 430 14 #00776d 0 "PMOS    40 / 0.36 µm">
  <Text 604 500 14 #00776d 0 "NMOS    20 / 0.36 µm">
</Paintings>
