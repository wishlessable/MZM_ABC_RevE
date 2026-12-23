<Qucs Schematic 26.2.0>
<Properties>
  <View=0,0,2180,1140,0.44,0,0>
  <Grid=10,10,1>
  <DataSet=UvSenseC.dat>
  <DataDisplay=UvSenseC.dpl>
  <OpenDisplay=0>
  <Script=UvSenseC.m>
  <RunScript=0>
  <showFrame=0>
  <FrameText0=RoF>
  <FrameText1=MZM>
  <FrameText2=TSMC 180 nm>
  <FrameText3=Thermal>
</Properties>
<Symbol>
  <.ID -110 116 X>
  <Rectangle -120 -110 240 220 #00776d 3 1 #ffffff 1 0>
  <Text -107 -103 12 #00776d 0 "UvSenseC">
  <.PortSym -150 -60 1 0>
  <Line -150 -60 30 0 #00776d 2 1>
  <Text -111 -72 10 #15354c 0 "vd">
  <.PortSym -150 -20 2 0>
  <Line -150 -20 30 0 #00776d 2 1>
  <Text -111 -32 10 #15354c 0 "vh">
  <.PortSym -150 20 3 0>
  <Line -150 20 30 0 #00776d 2 1>
  <Text -111 8 10 #15354c 0 "bc">
  <.PortSym -150 60 4 0>
  <Line -150 60 30 0 #00776d 2 1>
  <Text -111 48 10 #15354c 0 "bh">
  <.PortSym 150 -60 5 180>
  <Line 150 -60 -30 0 #00776d 2 1>
  <Text 90 -72 10 #15354c 0 "ea">
  <.PortSym 150 -20 6 180>
  <Line 150 -20 -30 0 #00776d 2 1>
  <Text 90 -32 10 #15354c 0 "tc">
  <.PortSym 150 20 7 180>
  <Line 150 20 -30 0 #00776d 2 1>
  <Text 90 8 10 #15354c 0 "th">
  <.PortSym 150 60 8 180>
  <Line 150 60 -30 0 #00776d 2 1>
  <Text 70 48 10 #15354c 0 "bias">
</Symbol>
<Components>
  <Lib RA 1 144 315 26 -27 0 3 "C:/Users/__WINUSER__/Desktop/Projects/MZM_ABC_RevE_Claude/workspace/user_lib/TSMC18" 0 "Rpoly" 0 "800u" 0 "2.5u" 0>
  <Lib QA 1 144 707 39 -23 0 0 "C:/Users/__WINUSER__/Desktop/Projects/MZM_ABC_RevE_Claude/workspace/user_lib/MZMTemp" 0 "PNP5" 0 "1" 0>
  <GND * 1 144 780 0 0 0 0>
  <Lib MBias 1 392 315 60 -23 1 0 "C:/Users/__WINUSER__/Desktop/Projects/MZM_ABC_RevE_Claude/workspace/user_lib/TSMC18" 0 "PMOS18" 0 "12u" 0 "4u" 0>
  <Lib Rb 1 392 707 26 -27 0 3 "C:/Users/__WINUSER__/Desktop/Projects/MZM_ABC_RevE_Claude/workspace/user_lib/TSMC18" 0 "Rpoly" 0 "1920u" 0 "2.5u" 0>
  <GND * 1 392 781 0 0 0 0>
  <Lib Rtc 1 994 258 26 -27 0 3 "C:/Users/__WINUSER__/Desktop/Projects/MZM_ABC_RevE_Claude/workspace/user_lib/TSMC18" 0 "Rpoly" 0 "1658.5u" 0 "2.5u" 0>
  <Lib Rsc 1 721 495 26 -27 0 3 "C:/Users/__WINUSER__/Desktop/Projects/MZM_ABC_RevE_Claude/workspace/user_lib/TSMC18" 0 "Rpoly" 0 "200u" 0 "2.5u" 0>
  <Lib Qc 1 721 707 39 -23 0 0 "C:/Users/__WINUSER__/Desktop/Projects/MZM_ABC_RevE_Claude/workspace/user_lib/MZMTemp" 0 "PNP5" 0 "16" 0>
  <GND * 1 721 780 0 0 0 0>
  <Lib Rgc 1 994 495 26 -27 0 3 "C:/Users/__WINUSER__/Desktop/Projects/MZM_ABC_RevE_Claude/workspace/user_lib/TSMC18" 0 "Rpoly" 0 "5342.2u" 0 "2.5u" 0>
  <Lib Rfc 1 994 707 26 -27 0 3 "C:/Users/__WINUSER__/Desktop/Projects/MZM_ABC_RevE_Claude/workspace/user_lib/TSMC18" 0 "Rpoly" 0 "440.7u" 0 "2.5u" 0>
  <GND * 1 994 781 0 0 0 0>
  <Lib MSwc 1 1186 707 60 -23 0 0 "C:/Users/__WINUSER__/Desktop/Projects/MZM_ABC_RevE_Claude/workspace/user_lib/TSMC18" 0 "NMOS18" 0 "8u" 0 "0.36u" 0>
  <GND * 1 1186 785 0 0 0 0>
  <Lib Rth 1 1791 258 26 -27 0 3 "C:/Users/__WINUSER__/Desktop/Projects/MZM_ABC_RevE_Claude/workspace/user_lib/TSMC18" 0 "Rpoly" 0 "2800u" 0 "2.5u" 0>
  <Lib Rsh 1 1518 495 26 -27 0 3 "C:/Users/__WINUSER__/Desktop/Projects/MZM_ABC_RevE_Claude/workspace/user_lib/TSMC18" 0 "Rpoly" 0 "200u" 0 "2.5u" 0>
  <Lib Qh 1 1518 707 39 -23 0 0 "C:/Users/__WINUSER__/Desktop/Projects/MZM_ABC_RevE_Claude/workspace/user_lib/MZMTemp" 0 "PNP5" 0 "16" 0>
  <GND * 1 1518 780 0 0 0 0>
  <Lib Rgh 1 1791 495 26 -27 0 3 "C:/Users/__WINUSER__/Desktop/Projects/MZM_ABC_RevE_Claude/workspace/user_lib/TSMC18" 0 "Rpoly" 0 "2150u" 0 "2.5u" 0>
  <Lib Rfh 1 1791 707 26 -27 0 3 "C:/Users/__WINUSER__/Desktop/Projects/MZM_ABC_RevE_Claude/workspace/user_lib/TSMC18" 0 "Rpoly" 0 "310u" 0 "2.5u" 0>
  <GND * 1 1791 781 0 0 0 0>
  <Lib MSwh 1 1983 707 60 -23 0 0 "C:/Users/__WINUSER__/Desktop/Projects/MZM_ABC_RevE_Claude/workspace/user_lib/TSMC18" 0 "NMOS18" 0 "8u" 0 "0.36u" 0>
  <GND * 1 1983 785 0 0 0 0>
  <Port P1 1 84 1073 -58 -14 0 0 "1" 1 "analog" 0 "v" 0 "" 0>
  <Port P2 1 345 1073 -58 -14 0 0 "2" 1 "analog" 0 "v" 0 "" 0>
  <Port P3 1 606 1073 -58 -14 0 0 "3" 1 "analog" 0 "v" 0 "" 0>
  <Port P4 1 867 1073 -58 -14 0 0 "4" 1 "analog" 0 "v" 0 "" 0>
  <Port P5 1 1128 1073 -58 -14 0 0 "5" 1 "analog" 0 "v" 0 "" 0>
  <Port P6 1 1389 1073 -58 -14 0 0 "6" 1 "analog" 0 "v" 0 "" 0>
  <Port P7 1 1650 1073 -58 -14 0 0 "7" 1 "analog" 0 "v" 0 "" 0>
  <Port P8 1 1911 1073 -58 -14 0 0 "8" 1 "analog" 0 "v" 0 "" 0>
</Components>
<Wires>
  <144 220 144 285 "vd" 153 214 32 "">
  <144 345 144 490 "" 0 0 0 "">
  <144 490 241 490 "ea" 152 461 48 "">
  <144 490 144 677 "" 0 0 0 "">
  <90 707 114 707 "" 0 0 0 "">
  <90 707 90 762 "" 0 0 0 "">
  <90 762 144 762 "" 0 0 0 "">
  <144 737 144 762 "" 0 0 0 "">
  <144 762 144 780 "" 0 0 0 "">
  <412 315 434 315 "" 0 0 0 "">
  <434 260 434 315 "" 0 0 0 "">
  <392 260 434 260 "" 0 0 0 "">
  <392 260 392 285 "" 0 0 0 "">
  <392 218 392 260 "vd" 401 212 21 "">
  <328 315 362 315 "" 0 0 0 "">
  <328 315 328 490 "" 0 0 0 "">
  <328 490 392 490 "" 0 0 0 "">
  <392 345 392 490 "" 0 0 0 "">
  <392 490 500 490 "bias" 400 461 54 "">
  <392 490 392 677 "" 0 0 0 "">
  <392 737 392 781 "" 0 0 0 "">
  <994 194 994 228 "vd" 1003 188 17 "">
  <994 288 994 369 "" 0 0 0 "">
  <721 369 994 369 "" 0 0 0 "">
  <994 369 1080 369 "tc" 1002 340 43 "">
  <721 369 721 465 "" 0 0 0 "">
  <721 525 721 677 "ec" 736 586 73 "">
  <667 707 691 707 "" 0 0 0 "">
  <667 707 667 762 "" 0 0 0 "">
  <667 762 721 762 "" 0 0 0 "">
  <721 737 721 762 "" 0 0 0 "">
  <721 762 721 780 "" 0 0 0 "">
  <994 369 994 465 "" 0 0 0 "">
  <994 525 994 605 "" 0 0 0 "">
  <994 605 994 677 "" 0 0 0 "">
  <994 737 994 781 "" 0 0 0 "">
  <994 605 1186 605 "xc" 1059 572 102 "">
  <1186 605 1186 677 "" 0 0 0 "">
  <1098 707 1156 707 "bc" 1102 678 29 "">
  <1206 707 1228 707 "" 0 0 0 "">
  <1228 707 1228 762 "" 0 0 0 "">
  <1186 762 1228 762 "" 0 0 0 "">
  <1186 737 1186 762 "" 0 0 0 "">
  <1186 762 1186 785 "" 0 0 0 "">
  <1791 194 1791 228 "vh" 1800 188 17 "">
  <1791 288 1791 369 "" 0 0 0 "">
  <1518 369 1791 369 "" 0 0 0 "">
  <1791 369 1877 369 "th" 1799 340 43 "">
  <1518 369 1518 465 "" 0 0 0 "">
  <1518 525 1518 677 "eh" 1533 586 73 "">
  <1464 707 1488 707 "" 0 0 0 "">
  <1464 707 1464 762 "" 0 0 0 "">
  <1464 762 1518 762 "" 0 0 0 "">
  <1518 737 1518 762 "" 0 0 0 "">
  <1518 762 1518 780 "" 0 0 0 "">
  <1791 369 1791 465 "" 0 0 0 "">
  <1791 525 1791 605 "" 0 0 0 "">
  <1791 605 1791 677 "" 0 0 0 "">
  <1791 737 1791 781 "" 0 0 0 "">
  <1791 605 1983 605 "xh" 1856 572 102 "">
  <1983 605 1983 677 "" 0 0 0 "">
  <1895 707 1953 707 "bh" 1899 678 29 "">
  <2003 707 2025 707 "" 0 0 0 "">
  <2025 707 2025 762 "" 0 0 0 "">
  <1983 762 2025 762 "" 0 0 0 "">
  <1983 737 1983 762 "" 0 0 0 "">
  <1983 762 1983 785 "" 0 0 0 "">
  <84 1073 174 1073 "vd" 92 1044 45 "">
  <345 1073 435 1073 "vh" 353 1044 45 "">
  <606 1073 696 1073 "bc" 614 1044 45 "">
  <867 1073 957 1073 "bh" 875 1044 45 "">
  <1128 1073 1218 1073 "ea" 1136 1044 45 "">
  <1389 1073 1479 1073 "tc" 1397 1044 45 "">
  <1650 1073 1740 1073 "th" 1658 1044 45 "">
  <1911 1073 2001 1073 "bias" 1919 1044 45 "">
</Wires>
<Diagrams>
</Diagrams>
<Paintings>
  <Text 24 9 20 #15354c 0 "01    两路取样补偿    /    方案 C">
  <Text 1868 17 13 #00776d 0 "TSMC18    /    双电源">
  <Line 20 55 2140 0 #b2c8d3 2 1>
  <Text 25 74 13 #275790 0 "两臂共用 ea。比较输入 tc、th 由高阻多晶硅与 PNP 产生。bc 或 bh 为高时，对应开关旁路底端电阻。">
  <Rectangle 22 133 542 808 #b2c8d3 2 1 #ffffff 1 0>
  <Text 41 143 15 #00776d 0 "A    参考支路与尾电流偏置">
  <Text 170 319 10 #275790 0 "800 / 2.5">
  <Text 184 712 11 #00776d 0 "× 1">
  <Text 452 320 10 #00776d 0 "12 / 4">
  <Text 418 711 10 #275790 0 "1920 / 2.5">
  <Text 49 844 12 #15354c 0 "QA 为单元管，比较支路并联 16 个单元。">
  <Text 49 890 12 #00776d 0 "PNP 的基极和集电极均接地。">
  <Rectangle 586 133 775 808 #b2c8d3 2 1 #ffffff 1 0>
  <Text 605 143 15 #275790 0 "B    核心取样   ·   沿用方案 B 的尺寸">
  <Text 1020 262 10 #275790 0 "1658.5 / 2.5">
  <Text 747 499 10 #275790 0 "200 / 2.5">
  <Text 761 712 11 #00776d 0 "× 16">
  <Text 1020 499 10 #275790 0 "5342.2 / 2.5">
  <Text 1020 711 10 #275790 0 "440.7 / 2.5">
  <Text 1246 712 10 #275790 0 "8 / 0.36">
  <Text 618 844 12 #15354c 0 "低电平时保留 Rfc，供电回落到较低门限才复位。">
  <Text 618 890 12 #275790 0 "bc 由核心比较器返回。">
  <Rectangle 1383 133 775 808 #b2c8d3 2 1 #ffffff 1 0>
  <Text 1402 143 15 #ae4916 0 "C    加热供电   ·   Rth、Rgh、Rfh 已调整">
  <Text 1817 262 10 #275790 0 "2800 / 2.5">
  <Text 1544 499 10 #275790 0 "200 / 2.5">
  <Text 1558 712 11 #00776d 0 "× 16">
  <Text 1817 499 10 #275790 0 "2150 / 2.5">
  <Text 1817 711 10 #275790 0 "310 / 2.5">
  <Text 2043 712 10 #275790 0 "8 / 0.36">
  <Text 1415 844 12 #15354c 0 "低电平时保留 Rfh，供电回落到较低门限才复位。">
  <Text 1415 890 12 #ae4916 0 "bh 由加热电源比较器返回。">
  <Line 20 978 2140 0 #b2c8d3 2 1>
  <Text 23 989 12 #275790 0 "端口    /    电阻标注 L / W，MOS 标注 W / L，单位 µm。vh 通过 Rth 取样，比较器工作在 1.8 V 电源域。">
</Paintings>
