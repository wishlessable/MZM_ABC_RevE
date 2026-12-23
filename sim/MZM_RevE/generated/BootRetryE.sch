<Qucs Schematic 26.2.0>
<Properties>
  <View=0,0,2600,1900,0.4,0,0>
  <Grid=10,10,1>
  <DataSet=BootRetryE.dat>
  <DataDisplay=BootRetryE.dpl>
  <OpenDisplay=1>
  <Script=BootRetryE.m>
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
  <S4Q_V VDD 1 160 400 19 -15 0 1 "PWL(0u 0 100u 1.8)" 0 "" 0 "" 0 "" 0 "" 0>
  <GND * 1 160 450 0 0 0 0>
  <S4Q_V VHH 1 360 400 19 -15 0 1 "PWL(0u 0 100u 3.3)" 0 "" 0 "" 0 "" 0 "" 0>
  <GND * 1 360 450 0 0 0 0>
  <Sub XGuard 1 850 400 -110 94 0 0 "UvGuardD.sch" 0>
  <Sub Xboot 1 1600 620 -110 334 0 0 "IcBootE.sch" 0>
  <C Ccs 1 200 1250 18 -20 0 1 "15 pF" 1 "" 0 "neutral" 0>
  <GND * 1 200 1300 0 0 0 0>
  <C Csi 1 370 1250 18 -20 0 1 "15 pF" 1 "" 0 "neutral" 0>
  <GND * 1 370 1300 0 0 0 0>
  <C Csk 1 540 1250 18 -20 0 1 "15 pF" 1 "" 0 "neutral" 0>
  <GND * 1 540 1300 0 0 0 0>
  <C Cso 1 710 1250 18 -20 0 1 "15 pF" 1 "" 0 "neutral" 0>
  <GND * 1 710 1300 0 0 0 0>
  <R Rup 1 900 1250 18 -19 0 1 "10 kOhm" 1 "26.85" 0 "0.0" 0 "0.0" 0 "26.85" 0 "european" 0>
  <R Rdn 1 1070 1250 18 -19 0 1 "47 kOhm" 1 "26.85" 0 "0.0" 0 "0.0" 0 "26.85" 0 "european" 0>
  <GND * 1 1070 1300 0 0 0 0>
  <SPICEINIT INIT 1 100 1600 -30 23 0 0 "set ngbehavior=hs\nset num_threads=1\nset sourcepath = ( . ../../../../QucsWorkspace/models/TSMC18 ../../../../../QucsWorkspace/models/TSMC18 ../../../../../../QucsWorkspace/models/TSMC18 ../../../../../../../QucsWorkspace/models/TSMC18 ../models/TSMC18 )" 0>
  <SpiceModel MODEL 1 560 1600 -36 23 0 0 ".lib 'cmn018_assp_v1d3_usage.l' tt_lib" 0 ".temp 70" 0 ".options method=gear maxord=2 reltol=1.5e-4 abstol=1e-10 vntol=1e-6 trtol=1 itl4=100 chgtol=2e-14" 0 "" 0 "" 0>
  <SpiceModel EEPROM 1 1100 1600 -34 21 0 0 ".include 'BtExtEE.inc'" 0 "Xext vdd csb sck si so ack BtExtEE bc={ec} bm={em} bh={eh} late=24n" 0 "" 0 "" 0 "" 0>
  <SpiceModel IMAGE 1 1100 1720 -34 21 0 0 ".param ec=3 em=99 eh=36" 0 "" 0 "" 0 "" 0 "" 0>
  <SpiceModel INJECT 1 1700 1600 -34 21 0 0 "Vkill kill 0 PWL(0 1 560u 1 560.01u 0 1400u 0 1400.01u 1 2400u 1 2400.01u 0)" 0 "Bkill so 0 I=v(kill)*v(so)/20" 0 "Vflip flip 0 PWL(0 0 1400u 0 1400.002u 1 1400.010u 1 1400.012u 0)" 0 "Bflip xboot.xstore.xm2.d3 0 I=v(flip)*(v(xboot.xstore.xm2.d3)-v(vdd))/200" 0 "" 0>
  <.CUSTOMSIM RUN 1 2200 1560 0 46 0 0 "save v(vdd) v(vh) v(pgd) v(waitn) v(go) v(csb) v(sck) v(si) v(so) v(word) v(done) v(load) v(valid) v(safe) v(fault) v(goodc) v(goodm) v(goodh) v(cold0) v(cold1) v(cold2) v(cold3) v(norm0) v(norm1) v(norm2) v(norm3) v(high0) v(high1) v(high2) v(high3) v(xboot.pgde) v(xboot.rtry) v(xboot.xretry.disc) v(kill) v(flip) v(xboot.xstore.xm2.d3)\ntran 10n 3.2m 0 50n uic\nwrite custom#run#.plot v(vdd) v(vh) v(pgd) v(waitn) v(go) v(csb) v(sck) v(si) v(so) v(word) v(done) v(load) v(valid) v(safe) v(fault) v(goodc) v(goodm) v(goodh) v(cold0) v(cold1) v(cold2) v(cold3) v(norm0) v(norm1) v(norm2) v(norm3) v(high0) v(high1) v(high2) v(high3) v(xboot.pgde) v(xboot.rtry) v(xboot.xretry.disc) v(kill) v(flip) v(xboot.xstore.xm2.d3)\ndestroy all" 0 "" 0 "custom#run#.plot" 0>
</Components>
<Wires>
  <160 310 160 370 "vdd" 164 281 30 "">
  <160 430 160 450 "" 0 0 0 "">
  <360 310 360 370 "vh" 364 281 30 "">
  <360 430 360 450 "" 0 0 0 "">
  <610 380 700 380 "vdd" 614 351 45 "">
  <610 420 700 420 "vh" 614 391 45 "">
  <1000 360 1090 360 "oc" 1004 331 45 "">
  <1000 400 1090 400 "oh" 1004 371 45 "">
  <1000 440 1090 440 "pgd" 1004 411 45 "">
  <1360 340 1450 340 "vdd" 1364 311 45 "">
  <1360 380 1450 380 "pgd" 1364 351 45 "">
  <1360 420 1450 420 "waitn" 1364 391 45 "">
  <1360 460 1450 460 "so" 1364 431 45 "">
  <1360 500 1450 500 "csb" 1364 471 45 "">
  <1360 540 1450 540 "sck" 1364 511 45 "">
  <1360 580 1450 580 "si" 1364 551 45 "">
  <1360 620 1450 620 "go" 1364 591 45 "">
  <1360 660 1450 660 "rc" 1364 631 45 "">
  <1360 700 1450 700 "word" 1364 671 45 "">
  <1360 740 1450 740 "done" 1364 711 45 "">
  <1360 780 1450 780 "load" 1364 751 45 "">
  <1360 820 1450 820 "valid" 1364 791 45 "">
  <1360 860 1450 860 "safe" 1364 831 45 "">
  <1360 900 1450 900 "fault" 1364 871 45 "">
  <1750 340 1840 340 "goodc" 1754 311 45 "">
  <1750 380 1840 380 "goodm" 1754 351 45 "">
  <1750 420 1840 420 "goodh" 1754 391 45 "">
  <1750 460 1840 460 "cold0" 1754 431 45 "">
  <1750 500 1840 500 "cold1" 1754 471 45 "">
  <1750 540 1840 540 "cold2" 1754 511 45 "">
  <1750 580 1840 580 "cold3" 1754 551 45 "">
  <1750 620 1840 620 "norm0" 1754 591 45 "">
  <1750 660 1840 660 "norm1" 1754 631 45 "">
  <1750 700 1840 700 "norm2" 1754 671 45 "">
  <1750 740 1840 740 "norm3" 1754 711 45 "">
  <1750 780 1840 780 "high0" 1754 751 45 "">
  <1750 820 1840 820 "high1" 1754 791 45 "">
  <1750 860 1840 860 "high2" 1754 831 45 "">
  <1750 900 1840 900 "high3" 1754 871 45 "">
  <200 1160 200 1220 "csb" 204 1131 30 "">
  <200 1280 200 1300 "" 0 0 0 "">
  <370 1160 370 1220 "si" 374 1131 30 "">
  <370 1280 370 1300 "" 0 0 0 "">
  <540 1160 540 1220 "sck" 544 1131 30 "">
  <540 1280 540 1300 "" 0 0 0 "">
  <710 1160 710 1220 "so" 714 1131 30 "">
  <710 1280 710 1300 "" 0 0 0 "">
  <900 1160 900 1220 "vdd" 904 1131 30 "">
  <900 1280 900 1340 "csb" 904 1251 30 "">
  <1070 1160 1070 1220 "so" 1074 1131 30 "">
  <1070 1280 1070 1300 "" 0 0 0 "">
</Wires>
<Diagrams>
</Diagrams>
<Paintings>
  <Text 24 9 20 #15354c 0 "E 版读码重读    /    总线瞬断、保持中翻位与连续失败">
  <Text 2180 17 13 #00776d 0 "TSMC18    /    TT    /    70 ℃">
  <Line 20 55 2560 0 #b2c8d3 2 1>
  <Text 25 74 13 #275790 0 "0 至 560 µs 把 so 拉到地，首帧读到 00 00 00。1.4 ms 翻转高温字节 d3，同时再拉低 so 到 2.4 ms，期间的重读全部失败。之后应自动读对并恢复 valid。">
  <Rectangle 20 131 1180 960 #b2c8d3 2 1 #ffffff 1 0>
  <Text 39 141 15 #00776d 0 "01    电源与片上监测">
  <Rectangle 1220 131 1360 960 #b2c8d3 2 1 #ffffff 1 0>
  <Text 1239 141 15 #275790 0 "02    E 版读码模块">
  <Rectangle 20 1110 1180 380 #b2c8d3 2 1 #ffffff 1 0>
  <Text 39 1120 15 #674394 0 "03    总线负载    /    与整机相同">
  <Rectangle 20 1510 2560 360 #b2c8d3 2 1 #ffffff 1 0>
  <Text 39 1520 15 #ae4916 0 "04    仿真设置、外部存储器模型与故障注入">
  <Text 1500 1770 12 #15354c 0 "INJECT    kill = 1 时 so 经 20 Ω 接地。flip 经 200 Ω 把 d3 拉向 vdd 约 10 ns。">
  <Text 1500 1810 12 #15354c 0 "两者都是确定性的测试激励，不代表辐射环境下的翻转概率。">
</Paintings>
