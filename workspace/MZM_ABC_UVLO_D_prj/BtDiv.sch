<Qucs Schematic 26.2.0>
<Properties>
  <View=0,0,1120,699,0.68,0,0>
  <Grid=10,10,1>
  <DataSet=BtDiv.dat>
  <DataDisplay=BtDiv.dpl>
  <OpenDisplay=0>
  <Script=BtDiv.m>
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
  <Text -87 -83 12 #00776d 0 "BtDiv">
  <.PortSym -130 -40 1 0>
  <Line -130 -40 30 0 #00776d 2 1>
  <Text -91 -52 10 #15354c 0 "vp">
  <.PortSym -130 0 2 0>
  <Line -130 0 30 0 #00776d 2 1>
  <Text -91 -12 10 #15354c 0 "ck">
  <.PortSym -130 40 3 0>
  <Line -130 40 30 0 #00776d 2 1>
  <Text -91 28 10 #15354c 0 "rn">
  <.PortSym 130 -20 4 180>
  <Line 130 -20 -30 0 #00776d 2 1>
  <Text 80 -32 10 #15354c 0 "q">
  <.PortSym 130 20 5 180>
  <Line 130 20 -30 0 #00776d 2 1>
  <Text 70 8 10 #15354c 0 "qb">
</Symbol>
<Components>
  <Port P1 1 88 644 -59 -14 0 0 "1" 1 "analog" 0 "v" 0 "" 0>
  <Port P2 1 298 644 -59 -14 0 0 "2" 1 "analog" 0 "v" 0 "" 0>
  <Port P3 1 508 644 -59 -14 0 0 "3" 1 "analog" 0 "v" 0 "" 0>
  <Port P4 1 718 644 -59 -14 0 0 "4" 1 "analog" 0 "v" 0 "" 0>
  <Port P5 1 928 644 -59 -14 0 0 "5" 1 "analog" 0 "v" 0 "" 0>
  <Sub Xic 1 272 336 -90 74 0 0 "BtInv.sch" 0>
  <Sub Xd 1 792 336 -90 134 0 0 "BtFlip.sch" 0>
</Components>
<Wires>
  <88 644 178 644 "vp" 96 615 45 "">
  <298 644 388 644 "ck" 306 615 45 "">
  <508 644 598 644 "rn" 516 615 45 "">
  <718 644 808 644 "q" 726 615 45 "">
  <928 644 1018 644 "qb" 936 615 45 "">
  <42 316 142 316 "vp" 46 287 50 "">
  <42 356 142 356 "ck" 46 327 50 "">
  <402 336 502 336 "cb" 410 307 50 "">
  <562 256 662 256 "vp" 566 227 50 "">
  <562 296 662 296 "qb" 566 267 50 "">
  <562 336 662 336 "cb" 566 307 50 "">
  <562 376 662 376 "ck" 566 347 50 "">
  <562 416 662 416 "rn" 566 387 50 "">
  <922 316 1022 316 "q" 930 287 50 "">
  <922 356 1022 356 "qb" 930 327 50 "">
</Wires>
<Diagrams>
</Diagrams>
<Paintings>
  <Text 24 9 20 #15354c 0 "MZM    /    下降沿二分频     ·     BtDiv">
  <Text 808 17 13 #00776d 0 "TSMC18    /    1.8 V">
  <Line 20 55 1080 0 #b2c8d3 2 1>
  <Text 25 74 13 #275790 0 "交换主从触发器时钟，将反相输出送回输入。进位从 q 的下降沿触发。">
  <Line 20 547 1080 0 #b2c8d3 2 1>
  <Text 22 557 12 #275790 0 "端口    /    标号与上层符号一致，vp 为数字电源，衬底接相应电源轨">
  <Rectangle 20 129 504 385 #b2c8d3 2 1 #ffffff 1 0>
  <Text 39 139 15 #00776d 0 "01    反相缓冲">
  <Rectangle 540 129 504 385 #b2c8d3 2 1 #ffffff 1 0>
  <Text 559 139 15 #00776d 0 "02    主从触发器">
</Paintings>
