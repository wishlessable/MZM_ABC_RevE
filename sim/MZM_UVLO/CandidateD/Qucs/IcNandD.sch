<Qucs Schematic 26.2.0>
<Properties>
  <View=0,0,1200,927,0.68,0,0>
  <Grid=10,10,1>
  <DataSet=IcNandD.dat>
  <DataDisplay=IcNandD.dpl>
  <OpenDisplay=0>
  <Script=IcNandD.m>
  <RunScript=0>
  <showFrame=0>
  <FrameText0=RoF>
  <FrameText1=MZM>
  <FrameText2=TSMC 180 nm>
  <FrameText3=Thermal>
</Properties>
<Symbol>
  <.ID -90 96 X>
  <Rectangle -100 -90 200 180 #00776d 3 1 #ffffff 1 0>
  <Text -87 -83 12 #00776d 0 "IcNandD">
  <.PortSym -130 -40 1 0>
  <Line -130 -40 30 0 #00776d 2 1>
  <Text -91 -52 10 #15354c 0 "vp">
  <.PortSym -130 0 2 0>
  <Line -130 0 30 0 #00776d 2 1>
  <Text -91 -12 10 #15354c 0 "a">
  <.PortSym -130 40 3 0>
  <Line -130 40 30 0 #00776d 2 1>
  <Text -91 28 10 #15354c 0 "b">
  <.PortSym 130 0 4 180>
  <Line 130 0 -30 0 #00776d 2 1>
  <Text 80 -12 10 #15354c 0 "y">
</Symbol>
<Components>
  <Port P1 1 88 872 -59 -14 0 0 "1" 1 "analog" 0 "v" 0 "" 0>
  <Port P2 1 298 872 -59 -14 0 0 "2" 1 "analog" 0 "v" 0 "" 0>
  <Port P3 1 508 872 -59 -14 0 0 "3" 1 "analog" 0 "v" 0 "" 0>
  <Port P4 1 718 872 -59 -14 0 0 "4" 1 "analog" 0 "v" 0 "" 0>
  <Lib Mgp0 1 435 320 65 -22 1 0 "C:/Users/__WINUSER__/Desktop/Projects/MZM_ABC_RevE_Claude/workspace/user_lib/TSMC18" 0 "PMOS18" 0 "0.6u" 0 "0.36u" 0>
  <Lib Mgp1 1 765 320 65 -22 1 0 "C:/Users/__WINUSER__/Desktop/Projects/MZM_ABC_RevE_Claude/workspace/user_lib/TSMC18" 0 "PMOS18" 0 "0.6u" 0 "0.36u" 0>
  <Lib Mgn0 1 435 530 65 -22 0 0 "C:/Users/__WINUSER__/Desktop/Projects/MZM_ABC_RevE_Claude/workspace/user_lib/TSMC18" 0 "NMOS18" 0 "0.6u" 0 "0.36u" 0>
  <GND * 1 477 573 0 0 0 0>
  <Lib Mgn1 1 435 685 65 -22 0 0 "C:/Users/__WINUSER__/Desktop/Projects/MZM_ABC_RevE_Claude/workspace/user_lib/TSMC18" 0 "NMOS18" 0 "0.6u" 0 "0.36u" 0>
  <GND * 1 435 753 0 0 0 0>
</Components>
<Wires>
  <88 872 178 872 "vp" 96 843 45 "">
  <298 872 388 872 "a" 306 843 45 "">
  <508 872 598 872 "b" 516 843 45 "">
  <718 872 808 872 "y" 726 843 45 "">
  <325 320 405 320 "a" 329 291 40 "">
  <455 320 473 320 "" 0 0 0 "">
  <473 272 473 320 "" 0 0 0 "">
  <435 272 473 272 "" 0 0 0 "">
  <435 272 435 290 "" 0 0 0 "">
  <360 272 435 272 "vp" 364 243 37 "">
  <435 350 435 400 "" 0 0 0 "">
  <655 320 735 320 "b" 659 291 40 "">
  <785 320 803 320 "" 0 0 0 "">
  <803 272 803 320 "" 0 0 0 "">
  <765 272 803 272 "" 0 0 0 "">
  <765 272 765 290 "" 0 0 0 "">
  <690 272 765 272 "vp" 694 243 37 "">
  <765 350 765 400 "" 0 0 0 "">
  <435 400 765 400 "" 0 0 0 "">
  <765 400 871 400 "y" 773 371 53 "">
  <325 530 405 530 "a" 329 501 40 "">
  <455 530 477 530 "" 0 0 0 "">
  <477 530 477 573 "" 0 0 0 "">
  <435 400 435 500 "" 0 0 0 "">
  <325 685 405 685 "b" 329 656 40 "">
  <455 685 473 685 "" 0 0 0 "">
  <473 685 473 733 "" 0 0 0 "">
  <435 733 473 733 "" 0 0 0 "">
  <435 715 435 733 "" 0 0 0 "">
  <435 733 435 753 "" 0 0 0 "">
  <435 560 435 655 "jg1" 449 593 45 "">
</Wires>
<Diagrams>
</Diagrams>
<Paintings>
  <Text 24 9 20 #15354c 0 "MZM    /    2 输入与非     ·     IcNandD">
  <Text 888 17 13 #00776d 0 "TSMC18    /    1.8 V">
  <Line 20 55 1160 0 #b2c8d3 2 1>
  <Text 25 74 13 #275790 0 "仅用于 IcWaitD 内的 Xrn。四只管的 W / L 为 0.6 / 0.36 µm。">
  <Line 20 775 1160 0 #b2c8d3 2 1>
  <Text 22 785 12 #275790 0 "端口    /    标号与上层符号一致，vp 为数字电源，衬底接相应电源轨">
  <Rectangle 20 126 1160 627 #b2c8d3 2 1 #ffffff 1 0>
  <Text 39 136 15 #00776d 0 "静态 CMOS    /    2 个并联上拉支路">
  <Text 500 324 10 #00776d 0 "0.6 / 0.36">
  <Text 830 324 10 #00776d 0 "0.6 / 0.36">
  <Text 500 534 10 #275790 0 "0.6 / 0.36">
  <Text 500 689 10 #275790 0 "0.6 / 0.36">
  <Text 756 504 14 #275790 0 "任一输入为低，输出为高。">
  <Text 756 564 14 #15354c 0 "所有输入为高，下拉支路导通。">
</Paintings>
