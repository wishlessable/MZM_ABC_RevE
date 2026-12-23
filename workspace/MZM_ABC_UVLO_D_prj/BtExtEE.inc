.subckt BtExtEE vcc csb sck si so ack params: bc=51 bm=51 bh=68 late=24n
* External EEPROM functional model only. Normalized thresholds and high-Z output.
Bss ns 0 V=v(csb)-0.5*v(vcc)+1u
Bcc nc 0 V=v(sck)-0.5*v(vcc)-1u
Bii ni 0 V=v(si)-0.5*v(vcc)-1u
Aadc [ns nc ni] [ss ck si0] adcE
.model adcE adc_bridge(in_low=0 in_high=0)
.model ffs d_dff(clk_delay=1n set_delay=1n reset_delay=1n rise_delay=1n fall_delay=1n ic=0)
.model ffq d_dff(clk_delay={late} set_delay=1n reset_delay=1n rise_delay=1n fall_delay=1n ic=0)
.model gateE d_and(rise_delay=1n fall_delay=1n)
.model orE d_or(rise_delay=1n fall_delay=1n)
.model dacE dac_bridge(out_low=0 out_high=1 out_undef=0 t_rise=4n t_fall=4n)
Asi0 si0 ck NULL ss si1 nsi1 ffs
Asi1 si1 ck NULL ss si2 nsi2 ffs
Asi2 si2 ck NULL ss si3 nsi3 ffs
Asi3 si3 ck NULL ss si4 nsi4 ffs
Asi4 si4 ck NULL ss si5 nsi5 ffs
Asi5 si5 ck NULL ss si6 nsi6 ffs
Asi6 si6 ck NULL ss si7 nsi7 ffs
Asi7 si7 ck NULL ss si8 nsi8 ffs
Asi8 si8 ck NULL ss si9 nsi9 ffs
Asi9 si9 ck NULL ss si10 nsi10 ffs
Asi10 si10 ck NULL ss si11 nsi11 ffs
Asi11 si11 ck NULL ss si12 nsi12 ffs
Asi12 si12 ck NULL ss si13 nsi13 ffs
Asi13 si13 ck NULL ss si14 nsi14 ffs
Asi14 si14 ck NULL ss si15 nsi15 ffs
Asi15 si15 ck NULL ss si16 nsi16 ffs
Ac1 ~ss ~ck NULL ss q1 nq1 ffq
Ac2 q1 ~ck NULL ss q2 nq2 ffq
Ac3 q2 ~ck NULL ss q3 nq3 ffq
Ac4 q3 ~ck NULL ss q4 nq4 ffq
Ac5 q4 ~ck NULL ss q5 nq5 ffq
Ac6 q5 ~ck NULL ss q6 nq6 ffq
Ac7 q6 ~ck NULL ss q7 nq7 ffq
Ac8 q7 ~ck NULL ss q8 nq8 ffq
Ac9 q8 ~ck NULL ss q9 nq9 ffq
Ac10 q9 ~ck NULL ss q10 nq10 ffq
Ac11 q10 ~ck NULL ss q11 nq11 ffq
Ac12 q11 ~ck NULL ss q12 nq12 ffq
Ac13 q12 ~ck NULL ss q13 nq13 ffq
Ac14 q13 ~ck NULL ss q14 nq14 ffq
Ac15 q14 ~ck NULL ss q15 nq15 ffq
Ac16 q15 ~ck NULL ss q16 nq16 ffq
Ac17 q16 ~ck NULL ss q17 nq17 ffq
Ac18 q17 ~ck NULL ss q18 nq18 ffq
Ac19 q18 ~ck NULL ss q19 nq19 ffq
Ac20 q19 ~ck NULL ss q20 nq20 ffq
Ac21 q20 ~ck NULL ss q21 nq21 ffq
Ac22 q21 ~ck NULL ss q22 nq22 ffq
Ac23 q22 ~ck NULL ss q23 nq23 ffq
Ac24 q23 ~ck NULL ss q24 nq24 ffq
Ac25 q24 ~ck NULL ss q25 nq25 ffq
Ac26 q25 ~ck NULL ss q26 nq26 ffq
Ac27 q26 ~ck NULL ss q27 nq27 ffq
Ac28 q27 ~ck NULL ss q28 nq28 ffq
Ac29 q28 ~ck NULL ss q29 nq29 ffq
Ac30 q29 ~ck NULL ss q30 nq30 ffq
Ac31 q30 ~ck NULL ss q31 nq31 ffq
Ac32 q31 ~ck NULL ss q32 nq32 ffq
Ac33 q32 ~ck NULL ss q33 nq33 ffq
Ac34 q33 ~ck NULL ss q34 nq34 ffq
Ac35 q34 ~ck NULL ss q35 nq35 ffq
Ac36 q35 ~ck NULL ss q36 nq36 ffq
Ac37 q36 ~ck NULL ss q37 nq37 ffq
Ac38 q37 ~ck NULL ss q38 nq38 ffq
Ac39 q38 ~ck NULL ss q39 nq39 ffq
Ac40 q39 ~ck NULL ss q40 nq40 ffq
Acmd [q15 nq16 nsi1 nsi2 nsi3 nsi4 nsi5 nsi6 nsi7 nsi8 si9 si10 nsi11 nsi12 nsi13 nsi14 nsi15 nsi16] first gateE
Aor [first match] keepp orE
Aflag keepp ~ck NULL ss match matchb ffq
Aoe [match q16 nq40] act gateE
Aou [act q16 q17 q18 q19 q20 q21 q22 q23 q24 q25 q26 q27 q28 q29 q30 q31 q32 q33 q34 q35 q36 q37 q38 q39 q40] [ack v16 v17 v18 v19 v20 v21 v22 v23 v24 v25 v26 v27 v28 v29 v30 v31 v32 v33 v34 v35 v36 v37 v38 v39 v40] dacE
Bdat0 data0 0 V=(floor(bc/128)-2*floor(bc/256))*(v(v16)-v(v17))+
+ (floor(bc/64)-2*floor(bc/128))*(v(v17)-v(v18))+
+ (floor(bc/32)-2*floor(bc/64))*(v(v18)-v(v19))+
+ (floor(bc/16)-2*floor(bc/32))*(v(v19)-v(v20))+
+ (floor(bc/8)-2*floor(bc/16))*(v(v20)-v(v21))+
+ (floor(bc/4)-2*floor(bc/8))*(v(v21)-v(v22))+
+ (floor(bc/2)-2*floor(bc/4))*(v(v22)-v(v23))+
+ (floor(bc/1)-2*floor(bc/2))*(v(v23)-v(v24))
Bdat1 data1 0 V=(floor(bm/128)-2*floor(bm/256))*(v(v24)-v(v25))+
+ (floor(bm/64)-2*floor(bm/128))*(v(v25)-v(v26))+
+ (floor(bm/32)-2*floor(bm/64))*(v(v26)-v(v27))+
+ (floor(bm/16)-2*floor(bm/32))*(v(v27)-v(v28))+
+ (floor(bm/8)-2*floor(bm/16))*(v(v28)-v(v29))+
+ (floor(bm/4)-2*floor(bm/8))*(v(v29)-v(v30))+
+ (floor(bm/2)-2*floor(bm/4))*(v(v30)-v(v31))+
+ (floor(bm/1)-2*floor(bm/2))*(v(v31)-v(v32))
Bdat2 data2 0 V=(floor(bh/128)-2*floor(bh/256))*(v(v32)-v(v33))+
+ (floor(bh/64)-2*floor(bh/128))*(v(v33)-v(v34))+
+ (floor(bh/32)-2*floor(bh/64))*(v(v34)-v(v35))+
+ (floor(bh/16)-2*floor(bh/32))*(v(v35)-v(v36))+
+ (floor(bh/8)-2*floor(bh/16))*(v(v36)-v(v37))+
+ (floor(bh/4)-2*floor(bh/8))*(v(v37)-v(v38))+
+ (floor(bh/2)-2*floor(bh/4))*(v(v38)-v(v39))+
+ (floor(bh/1)-2*floor(bh/2))*(v(v39)-v(v40))
Bdrive so 0 I=v(ack)*(v(so)-v(vcc)*(v(data0)+v(data1)+v(data2)))/400
.ends BtExtEE
