case 1: {
{int v=299; check(T::CheckAndLimitRange(&v,0),0); check(v,500);}
{int v=300; check(T::CheckAndLimitRange(&v,0),1); check(v,500);}
{int v=499; check(T::CheckAndLimitRange(&v,0),1); check(v,500);}
{int v=500; check(T::CheckAndLimitRange(&v,0),1); check(v,500);}
{int v=501; check(T::CheckAndLimitRange(&v,0),1); check(v,501);}
{int v=3499; check(T::CheckAndLimitRange(&v,0),1); check(v,3499);}
{int v=3500; check(T::CheckAndLimitRange(&v,0),1); check(v,3500);}
{int v=3501; check(T::CheckAndLimitRange(&v,0),1); check(v,3500);}
{int v=3700; check(T::CheckAndLimitRange(&v,0),1); check(v,3500);}
{int v=3701; check(T::CheckAndLimitRange(&v,0),0); check(v,500);}
{int v=599; check(T::CheckAndLimitRange(&v,1),0); check(v,800);}
{int v=600; check(T::CheckAndLimitRange(&v,1),1); check(v,800);}
{int v=799; check(T::CheckAndLimitRange(&v,1),1); check(v,800);}
{int v=800; check(T::CheckAndLimitRange(&v,1),1); check(v,800);}
{int v=801; check(T::CheckAndLimitRange(&v,1),1); check(v,801);}
{int v=3199; check(T::CheckAndLimitRange(&v,1),1); check(v,3199);}
{int v=3200; check(T::CheckAndLimitRange(&v,1),1); check(v,3200);}
{int v=3201; check(T::CheckAndLimitRange(&v,1),1); check(v,3200);}
{int v=3400; check(T::CheckAndLimitRange(&v,1),1); check(v,3200);}
{int v=3401; check(T::CheckAndLimitRange(&v,1),0); check(v,800);}
 break;
}
case 2: {
check(T::NormalizeThrottle(500,0),0);
check(T::NormalizeThrottle(3200,1),0);
check(T::NormalizeThrottle(530,0),1);
check(T::NormalizeThrottle(3176,1),1);
check(T::NormalizeThrottle(1250,0),25);
check(T::NormalizeThrottle(2600,1),25);
check(T::NormalizeThrottle(2000,0),50);
check(T::NormalizeThrottle(2000,1),50);
check(T::NormalizeThrottle(2690,0),73);
check(T::NormalizeThrottle(1448,1),73);
check(T::NormalizeThrottle(3470,0),99);
check(T::NormalizeThrottle(824,1),99);
check(T::NormalizeThrottle(3500,0),100);
check(T::NormalizeThrottle(800,1),100);
check(T::NormalizeThrottle(500,-1),0);
check(T::NormalizeThrottle(500,2),0);
T::potmax[1]=3200;
check(T::NormalizeThrottle(3000,1),0);
 break;
}
case 3: {

pedal(0,1800,3500,0,false,0);
pedal(0,1800,3500,0,true,0);
pedal(1,299,3500,0,true,0);
pedal(1,300,3500,0,true,0);
pedal(1,301,3500,0,true,-0.03);
pedal(1,-800,3500,0,true,-15);
pedal(1,1299,500,0,true,-29.97);
pedal(1,1300,3500,0,true,-30);
pedal(1,1700,500,0,true,-30);
 break;
}
case 4: {

pedal(1,0,799,0,false,0);
pedal(1,0,800,0,false,0);
pedal(1,0,2150,0,false,45);
pedal(1,0,3500,0,false,90);
pedal(1,299,500,0,false,0);
pedal(1,300,500,0,false,0);
pedal(1,301,500,0,false,-0.02);
pedal(1,800,500,0,false,-10);
pedal(1,1299,500,0,false,-19.98);
pedal(1,1300,500,0,false,-20);
pedal(1,1500,2150,0,false,35);
pedal(1,1500,3500,0,false,90);
 break;
}
case 5: {

pedal(-1,-1800,3200,1,false,0);
pedal(-1,-1800,1880,1,false,15);
pedal(-1,-1800,800,1,false,30);
SetInt(Param::revRegen,1);
pedal(-1,-1800,3200,1,false,-20);
pedal(-1,-800,3200,1,false,-10);
pedal(-1,-1800,1880,1,false,5);
pedal(-1,-1800,800,1,false,30);
SetInt(Param::revRegen,0);
pedal(-1,-1800,3200,1,false,0);
 break;
}
case 6: {
T::throtdead=0; T::throtmax=100;
pedal(1,0,530,0,false,0.02);
pedal(1,0,500,0,false,0.02);
pedal(1,0,530,0,false,0.04);
pedal(1,0,500,0,false,0.04);
pedal(1,0,500,0,false,0.04);
pedal(1,0,500,0,false,0.04);
pedal(1,0,500,0,false,0.04);
pedal(1,0,500,0,false,0.04);
pedal(1,0,500,0,false,0.04);
pedal(1,0,500,0,false,0.04);
pedal(1,0,500,0,false,0.04);
pedal(1,0,500,0,false,0.04);
pedal(1,0,500,0,false,0.04);
pedal(1,0,500,0,false,0.04);
pedal(1,0,500,0,false,0.04);
pedal(1,0,500,0,false,0.04);
pedal(1,0,500,0,false,0.04);
pedal(1,0,500,0,false,0.04);
pedal(1,0,500,0,false,0.04);
pedal(1,0,500,0,false,0.04);
pedal(1,0,500,0,false,0.04);
pedal(1,0,500,0,false,0.04);
pedal(1,0,500,0,false,0.04);
pedal(1,0,500,0,false,0.04);
pedal(1,0,500,0,false,0.04);
pedal(1,0,500,0,false,0.04);
pedal(1,0,500,0,false,0.04);
pedal(1,0,500,0,false,0.04);
pedal(1,0,500,0,false,0.04);
pedal(1,0,500,0,false,0.04);
pedal(1,0,500,0,false,0.04);
pedal(1,0,500,0,false,0.04);
pedal(1,0,500,0,false,0.04);
pedal(1,0,500,0,false,0.04);
pedal(1,0,500,0,false,0.04);
pedal(1,0,500,0,false,0.04);
pedal(1,0,500,0,false,0.04);
pedal(1,0,500,0,false,0.04);
pedal(1,0,500,0,false,0.04);
pedal(1,0,500,0,false,0.04);
pedal(1,0,500,0,false,0.04);
pedal(1,0,500,0,false,0.04);
pedal(1,0,500,0,false,0.04);
pedal(1,0,500,0,false,0.04);
pedal(1,0,500,0,false,0.04);
pedal(1,0,500,0,false,0.04);
pedal(1,0,500,0,false,0.04);
pedal(1,0,500,0,false,0.04);
pedal(1,0,500,0,false,0.04);
pedal(1,0,500,0,false,0.04);
pedal(1,0,500,0,false,0.02);
pedal(1,0,500,0,false,0.02);
pedal(1,0,500,0,false,0.0);
pedal(1,0,530,0,false,0.02);
pedal(1,0,530,0,false,0.04);
pedal(1,0,530,0,false,0.06);
pedal(1,0,530,0,false,0.08);
pedal(1,0,530,0,false,0.1);
pedal(1,0,530,0,false,0.12);
pedal(1,0,530,0,false,0.14);
pedal(1,0,530,0,false,0.16);
pedal(1,0,530,0,false,0.18);
pedal(1,0,530,0,false,0.2);
pedal(1,0,530,0,false,0.22);
pedal(1,0,530,0,false,0.24);
pedal(1,0,530,0,false,0.26);
pedal(1,0,530,0,false,0.28);
pedal(1,0,530,0,false,0.3);
pedal(1,0,530,0,false,0.32);
pedal(1,0,530,0,false,0.34);
pedal(1,0,530,0,false,0.36);
pedal(1,0,530,0,false,0.38);
pedal(1,0,530,0,false,0.4);
pedal(1,0,530,0,false,0.42);
pedal(1,0,530,0,false,0.44);
pedal(1,0,530,0,false,0.46);
pedal(1,0,530,0,false,0.48);
pedal(1,0,530,0,false,0.5);
pedal(1,0,530,0,false,0.52);
pedal(1,0,530,0,false,0.54);
pedal(1,0,530,0,false,0.56);
pedal(1,0,530,0,false,0.58);
pedal(1,0,530,0,false,0.6);
pedal(1,0,530,0,false,0.62);
pedal(1,0,530,0,false,0.64);
pedal(1,0,530,0,false,0.66);
pedal(1,0,530,0,false,0.68);
pedal(1,0,530,0,false,0.7);
pedal(1,0,530,0,false,0.72);
pedal(1,0,530,0,false,0.74);
pedal(1,0,530,0,false,0.76);
pedal(1,0,530,0,false,0.78);
pedal(1,0,530,0,false,0.8);
pedal(1,0,530,0,false,0.82);
pedal(1,0,530,0,false,0.84);
pedal(1,0,530,0,false,0.86);
pedal(1,0,530,0,false,0.88);
pedal(1,0,530,0,false,0.9);
pedal(1,0,530,0,false,0.92);
pedal(1,0,530,0,false,0.94);
pedal(1,0,530,0,false,0.96);
pedal(1,0,530,0,false,0.98);
pedal(1,0,530,0,false,1.0);
pedal(1,0,500,0,false,0.98);
pedal(1,0,500,0,false,0.96);
pedal(1,0,500,0,false,0.94);
pedal(1,0,500,0,false,0.92);
pedal(1,0,500,0,false,0.9);
pedal(1,0,500,0,false,0.88);
pedal(1,0,500,0,false,0.86);
pedal(1,0,500,0,false,0.84);
pedal(1,0,500,0,false,0.82);
pedal(1,0,500,0,false,0.8);
pedal(1,0,500,0,false,0.78);
pedal(1,0,500,0,false,0.76);
pedal(1,0,500,0,false,0.74);
pedal(1,0,500,0,false,0.72);
pedal(1,0,500,0,false,0.7);
pedal(1,0,500,0,false,0.68);
pedal(1,0,500,0,false,0.66);
pedal(1,0,500,0,false,0.64);
pedal(1,0,500,0,false,0.62);
pedal(1,0,500,0,false,0.6);
pedal(1,0,500,0,false,0.58);
pedal(1,0,500,0,false,0.56);
pedal(1,0,500,0,false,0.54);
pedal(1,0,500,0,false,0.52);
pedal(1,0,500,0,false,0.5);
pedal(1,0,500,0,false,0.48);
pedal(1,0,500,0,false,0.46);
pedal(1,0,500,0,false,0.44);
pedal(1,0,500,0,false,0.42);
pedal(1,0,500,0,false,0.4);
pedal(1,0,500,0,false,0.38);
pedal(1,0,500,0,false,0.36);
pedal(1,0,500,0,false,0.34);
pedal(1,0,500,0,false,0.32);
pedal(1,0,500,0,false,0.3);
pedal(1,0,500,0,false,0.28);
pedal(1,0,500,0,false,0.26);
pedal(1,0,500,0,false,0.24);
pedal(1,0,500,0,false,0.22);
pedal(1,0,500,0,false,0.2);
pedal(1,0,500,0,false,0.18);
pedal(1,0,500,0,false,0.16);
pedal(1,0,500,0,false,0.14);
pedal(1,0,500,0,false,0.12);
pedal(1,0,500,0,false,0.1);
pedal(1,0,500,0,false,0.08);
pedal(1,0,500,0,false,0.06);
pedal(1,0,500,0,false,0.04);
pedal(1,0,500,0,false,0.02);
pedal(1,0,500,0,false,0.0);
pedal(1,0,500,0,false,0.0);
 break;
}
case 7: {
T::throttleRamp=17; T::regenRamp=6;
check(T::RampThrottle(100),17);
check(T::RampThrottle(100),34);
check(T::RampThrottle(100),51);
check(T::RampThrottle(100),68);
check(T::RampThrottle(100),85);
check(T::RampThrottle(100),90);
check(T::RampThrottle(100),90);
check(T::RampThrottle(22),22);
check(T::RampThrottle(-80),-6);
check(T::RampThrottle(-80),-12);
check(T::RampThrottle(-80),-18);
check(T::RampThrottle(-80),-24);
check(T::RampThrottle(-80),-30);
check(T::RampThrottle(-80),-35);
check(T::RampThrottle(-80),-35);
check(T::RampThrottle(-27),-29);
check(T::RampThrottle(-27),-27);
check(T::RampThrottle(0),-21);
check(T::RampThrottle(20),-4);
check(T::RampThrottle(10),10);
check(T::RampThrottle(0),0);
 break;
}
case 8: {
SetInt(Param::TorqDerate,3);
{float v=90; check(T::TemperatureDerate(84,85,v),0); check(v,90);}
{float v=-90; check(T::TemperatureDerate(84,85,v),0); check(v,-90);}
{float v=50; check(T::TemperatureDerate(84,85,v),0); check(v,50);}
{float v=-50; check(T::TemperatureDerate(84,85,v),0); check(v,-50);}
{float v=25; check(T::TemperatureDerate(84,85,v),0); check(v,25);}
{float v=-25; check(T::TemperatureDerate(84,85,v),0); check(v,-25);}
{float v=0; check(T::TemperatureDerate(84,85,v),0); check(v,0);}
reasons(3);
{float v=90; check(T::TemperatureDerate(85,85,v),0); check(v,90);}
{float v=-90; check(T::TemperatureDerate(85,85,v),0); check(v,-90);}
{float v=50; check(T::TemperatureDerate(85,85,v),0); check(v,50);}
{float v=-50; check(T::TemperatureDerate(85,85,v),0); check(v,-50);}
{float v=25; check(T::TemperatureDerate(85,85,v),0); check(v,25);}
{float v=-25; check(T::TemperatureDerate(85,85,v),0); check(v,-25);}
{float v=0; check(T::TemperatureDerate(85,85,v),0); check(v,0);}
reasons(3);
{float v=90; check(T::TemperatureDerate(85.25,85,v),1); check(v,50);}
{float v=-90; check(T::TemperatureDerate(85.25,85,v),1); check(v,-50);}
{float v=50; check(T::TemperatureDerate(85.25,85,v),1); check(v,50);}
{float v=-50; check(T::TemperatureDerate(85.25,85,v),1); check(v,-50);}
{float v=25; check(T::TemperatureDerate(85.25,85,v),1); check(v,25);}
{float v=-25; check(T::TemperatureDerate(85.25,85,v),1); check(v,-25);}
{float v=0; check(T::TemperatureDerate(85.25,85,v),1); check(v,0);}
reasons(19);
{float v=90; check(T::TemperatureDerate(86.75,85,v),1); check(v,50);}
{float v=-90; check(T::TemperatureDerate(86.75,85,v),1); check(v,-50);}
{float v=50; check(T::TemperatureDerate(86.75,85,v),1); check(v,50);}
{float v=-50; check(T::TemperatureDerate(86.75,85,v),1); check(v,-50);}
{float v=25; check(T::TemperatureDerate(86.75,85,v),1); check(v,25);}
{float v=-25; check(T::TemperatureDerate(86.75,85,v),1); check(v,-25);}
{float v=0; check(T::TemperatureDerate(86.75,85,v),1); check(v,0);}
reasons(19);
{float v=90; check(T::TemperatureDerate(87,85,v),1); check(v,0);}
{float v=-90; check(T::TemperatureDerate(87,85,v),1); check(v,0);}
{float v=50; check(T::TemperatureDerate(87,85,v),1); check(v,0);}
{float v=-50; check(T::TemperatureDerate(87,85,v),1); check(v,0);}
{float v=25; check(T::TemperatureDerate(87,85,v),1); check(v,0);}
{float v=-25; check(T::TemperatureDerate(87,85,v),1); check(v,0);}
{float v=0; check(T::TemperatureDerate(87,85,v),1); check(v,0);}
reasons(19);
{float v=90; check(T::TemperatureDerate(95,85,v),1); check(v,0);}
{float v=-90; check(T::TemperatureDerate(95,85,v),1); check(v,0);}
{float v=50; check(T::TemperatureDerate(95,85,v),1); check(v,0);}
{float v=-50; check(T::TemperatureDerate(95,85,v),1); check(v,0);}
{float v=25; check(T::TemperatureDerate(95,85,v),1); check(v,0);}
{float v=-25; check(T::TemperatureDerate(95,85,v),1); check(v,0);}
{float v=0; check(T::TemperatureDerate(95,85,v),1); check(v,0);}
reasons(19);
{float v=90; check(T::TemperatureDerate(84,85,v),0); check(v,90);}
{float v=-90; check(T::TemperatureDerate(84,85,v),0); check(v,-90);}
{float v=50; check(T::TemperatureDerate(84,85,v),0); check(v,50);}
{float v=-50; check(T::TemperatureDerate(84,85,v),0); check(v,-50);}
{float v=25; check(T::TemperatureDerate(84,85,v),0); check(v,25);}
{float v=-25; check(T::TemperatureDerate(84,85,v),0); check(v,-25);}
{float v=0; check(T::TemperatureDerate(84,85,v),0); check(v,0);}
reasons(19);
 break;
}
case 9: {

SetInt(Param::udcmin,300); SetInt(Param::udclim,400);
voltage(35,310,35,0);
voltage(-35,390,-35,0);
voltage(90,310,35,1);
voltage(90,300,0,1);
voltage(90,290,0,1);
voltage(-30,395,-17.5,3);
voltage(-30,400,0,3);
voltage(-30,410,0,3);
voltage(90,410,90,3);
voltage(-30,290,-30,3);
SetInt(Param::udcmin,0);
voltage(90,0,90,3);
voltage(-30,410,-30,3);
 break;
}
case 10: {

SetInt(Param::idcmax,100); SetInt(Param::idcmin,-90);
current(50,800,50,0);
current(-40,50,-40,0);
current(80,50,50,8);
current(-60,50,-40,12);
current(-60,850,0,12);
current(80,100,0,12);
SetInt(Param::idcmax,120); SetInt(Param::idcmin,-110);
current(80,100,20,12);
current(-30,100,-10,12);
SetInt(Param::idcmax,0);
current(80,100,80,12);
current(-30,100,-30,12);
 break;
}
case 11: {

T::speedLimit=1000;
speedCap(90,9600,90);
speedCap(90,3800,50);
speedCap(90,3936,1);
speedCap(90,1012,0);
speedCap(90,1045,0);
speedCap(90,2600,0);
speedCap(-30,1100,-30);
speedCap(90,0,0);
speedCap(90,0,8);
 break;
}
case 12: {

T::speedkp=0.5f; T::idleSpeed=800; T::idleThrotLim=20;
check(T::CalcIdleSpeed(700),20);
check(T::CalcIdleSpeed(760),20);
check(T::CalcIdleSpeed(781),9.5);
check(T::CalcIdleSpeed(800),0);
check(T::CalcIdleSpeed(820),-10);
T::speedflt=2; T::cruiseSpeed=1000; T::brkcruise=-15;
check(T::CalcCruiseSpeed(3000),100);
check(T::CalcCruiseSpeed(1750),0);
check(T::CalcCruiseSpeed(1240),-15);
check(T::CalcCruiseSpeed(1220),-15);
check(T::CalcCruiseSpeed(380),40);
 break;
}
