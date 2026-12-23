<Qucs Schematic 26.2.0>
<Properties>
  <View=0,0,1830,1090,0.525,0,0>
  <Grid=10,10,1>
  <DataSet=UvBrake.dat>
  <DataDisplay=UvBrake.dpl>
  <OpenDisplay=0>
  <Script=UvBrake.m>
  <RunScript=0>
  <showFrame=0>
  <FrameText0=RoF>
  <FrameText1=MZM>
  <FrameText2=TSMC 180 nm>
  <FrameText3=Thermal>
</Properties>
<Symbol>
  <.ID -90 116 X>
  <Rectangle -100 -110 200 220 #ae4916 3 1 #ffffff 1 0>
  <Text -87 -103 12 #ae4916 0 "UvBrake">
  <.PortSym -130 -60 1 0>
  <Line -130 -60 30 0 #ae4916 2 1>
  <Text -91 -72 10 #15354c 0 "vd">
  <.PortSym -130 -20 2 0>
  <Line -130 -20 30 0 #ae4916 2 1>
  <Text -91 -32 10 #15354c 0 "valid">
  <.PortSym -130 20 3 0>
  <Line -130 20 30 0 #ae4916 2 1>
  <Text -91 8 10 #15354c 0 "ctrl">
  <.PortSym -130 60 4 0>
  <Line -130 60 30 0 #ae4916 2 1>
  <Text -91 48 10 #15354c 0 "capx">
  <.PortSym 130 0 5 180>
  <Line 130 0 -30 0 #ae4916 2 1>
  <Text 40 -12 10 #15354c 0 "brake">
</Symbol>
<Components>
  <Lib Rtop 1 266 307 26 -27 0 3 "C:/Users/__WINUSER__/Desktop/Projects/MZM_ABC_RevE_Claude/workspace/user_lib/TSMC18" 0 "Rpoly" 0 "2400u" 0 "2.5u" 0>
  <Lib Rlow 1 266 461 26 -27 0 3 "C:/Users/__WINUSER__/Desktop/Projects/MZM_ABC_RevE_Claude/workspace/user_lib/TSMC18" 0 "Rpoly" 0 "2400u" 0 "2.5u" 0>
  <Lib MAllow 1 266 691 60 -23 0 0 "C:/Users/__WINUSER__/Desktop/Projects/MZM_ABC_RevE_Claude/workspace/user_lib/TSMC18" 0 "NMOS33" 0 "6u" 0 "0.6u" 0>
  <GND * 1 266 769 0 0 0 0>
  <Lib MGate 1 837 541 60 -23 0 0 "C:/Users/__WINUSER__/Desktop/Projects/MZM_ABC_RevE_Claude/workspace/user_lib/TSMC18" 0 "NMOS33" 0 "2u" 0 "2u" 0>
  <GND * 1 837 619 0 0 0 0>
  <Lib MCap 1 1104 541 60 -23 0 0 "C:/Users/__WINUSER__/Desktop/Projects/MZM_ABC_RevE_Claude/workspace/user_lib/TSMC18" 0 "NMOS33" 0 "6u" 0 "1.2u" 0>
  <GND * 1 1104 619 0 0 0 0>
  <Port P1 1 84 1013 -58 -14 0 0 "1" 1 "analog" 0 "v" 0 "" 0>
  <Port P2 1 432 1013 -58 -14 0 0 "2" 1 "analog" 0 "v" 0 "" 0>
  <Port P3 1 780 1013 -58 -14 0 0 "3" 1 "analog" 0 "v" 0 "" 0>
  <Port P4 1 1128 1013 -58 -14 0 0 "4" 1 "analog" 0 "v" 0 "" 0>
  <Port P5 1 1476 1013 -58 -14 0 0 "5" 1 "analog" 0 "v" 0 "" 0>
</Components>
<Wires>
  <266 212 266 277 "vd" 275 206 32 "">
  <266 337 266 431 "split" 288 366 43 "">
  <266 491 266 555 "" 0 0 0 "">
  <266 555 431 555 "brake" 274 526 82 "">
  <146 691 236 691 "valid" 150 662 45 "">
  <286 691 308 691 "" 0 0 0 "">
  <308 691 308 746 "" 0 0 0 "">
  <266 746 308 746 "" 0 0 0 "">
  <266 721 266 746 "" 0 0 0 "">
  <266 746 266 769 "" 0 0 0 "">
  <266 555 266 661 "" 0 0 0 "">
  <717 541 807 541 "brake" 721 512 45 "">
  <857 541 879 541 "" 0 0 0 "">
  <879 541 879 596 "" 0 0 0 "">
  <837 596 879 596 "" 0 0 0 "">
  <837 571 837 596 "" 0 0 0 "">
  <837 596 837 619 "" 0 0 0 "">
  <837 333 837 511 "ctrl" 846 327 89 "">
  <984 541 1074 541 "brake" 988 512 45 "">
  <1124 541 1146 541 "" 0 0 0 "">
  <1146 541 1146 596 "" 0 0 0 "">
  <1104 596 1146 596 "" 0 0 0 "">
  <1104 571 1104 596 "" 0 0 0 "">
  <1104 596 1104 619 "" 0 0 0 "">
  <1104 333 1104 511 "capx" 1113 327 89 "">
  <84 1013 174 1013 "vd" 92 984 45 "">
  <432 1013 522 1013 "valid" 440 984 45 "">
  <780 1013 870 1013 "ctrl" 788 984 45 "">
  <1128 1013 1218 1013 "capx" 1136 984 45 "">
  <1476 1013 1566 1013 "brake" 1484 984 45 "">
</Wires>
<Diagrams>
</Diagrams>
<Paintings>
  <Text 24 9 20 #15354c 0 "04    加热支路独立关断">
  <Text 1518 17 13 #00776d 0 "TSMC18    /    3.3 V">
  <Line 20 55 1790 0 #b2c8d3 2 1>
  <Text 25 74 13 #275790 0 "vd 接加热电源。valid 失效后，两个高阻电阻把 brake 拉高，分别对控制栅和积分电容放电。">
  <Rectangle 24 128 632 743 #b2c8d3 2 1 #ffffff 1 0>
  <Text 43 138 15 #ae4916 0 "A    3.3 V 域上拉与许可输入">
  <Text 292 311 10 #275790 0 "2400 / 2.5">
  <Text 292 465 10 #275790 0 "2400 / 2.5">
  <Text 326 696 10 #275790 0 "6 / 0.6">
  <Rectangle 676 128 565 743 #b2c8d3 2 1 #ffffff 1 0>
  <Text 695 138 15 #00776d 0 "B    双节点钳位">
  <Text 897 546 10 #275790 0 "2 / 2">
  <Text 1164 546 10 #275790 0 "6 / 1.2">
  <Text 708 724 12 #15354c 0 "ctrl 驱动功率管。capx 接 1 nF 积分电容。">
  <Text 708 784 12 #00776d 0 "原有 safe 放电支路仍保留。">
  <Rectangle 1262 128 546 743 #b2c8d3 2 1 #ffffff 1 0>
  <Text 1281 138 15 #275790 0 "C    供电状态">
  <Text 1294 222 15 #00776d 0 "valid 高">
  <Text 1294 294 12 #15354c 0 "MAllow 导通，拉低 brake。">
  <Text 1294 366 12 #15354c 0 "反馈环决定实际加热功率。">
  <Text 1294 438 15 #ae4916 0 "valid 低或核心断电">
  <Text 1294 510 12 #15354c 0 "只要加热电源仍在，brake 就能拉高。">
  <Text 1294 582 12 #15354c 0 "MGate 与 MCap 分别钳位两处。">
  <Text 1294 654 15 #275790 0 "加热电源断开">
  <Text 1294 726 12 #15354c 0 "此支路失去供电，核心侧 safe 接管。">
  <Line 20 918 1790 0 #b2c8d3 2 1>
  <Text 23 929 12 #275790 0 "端口    /    vd 接 3.3 V。三只 NMOS 均为 3.3 V 器件。valid 只接 MAllow 的栅极。尺寸单位 µm。">
</Paintings>
