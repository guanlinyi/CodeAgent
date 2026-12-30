case 1: {
{ int raw=299; EXPECT(T::CheckAndLimitRange(&raw,0),0); EXPECT(raw,500); }
{ int raw=300; EXPECT(T::CheckAndLimitRange(&raw,0),1); EXPECT(raw,500); }
{ int raw=3700; EXPECT(T::CheckAndLimitRange(&raw,0),1); EXPECT(raw,3500); }
{ int raw=3701; EXPECT(T::CheckAndLimitRange(&raw,0),0); EXPECT(raw,500); }
EXPECT(T::NormalizeThrottle(500,0),0);
EXPECT(T::NormalizeThrottle(1250,0),25);
EXPECT(T::NormalizeThrottle(2000,0),50);
EXPECT(T::NormalizeThrottle(2750,0),75);
EXPECT(T::NormalizeThrottle(3500,0),100);
{ int raw=999; EXPECT(T::CheckAndLimitRange(&raw,1),0); EXPECT(raw,1200); }
{ int raw=1000; EXPECT(T::CheckAndLimitRange(&raw,1),1); EXPECT(raw,1200); }
{ int raw=3400; EXPECT(T::CheckAndLimitRange(&raw,1),1); EXPECT(raw,3200); }
{ int raw=3401; EXPECT(T::CheckAndLimitRange(&raw,1),0); EXPECT(raw,1200); }
EXPECT(T::NormalizeThrottle(3200,1),0);
EXPECT(T::NormalizeThrottle(2700,1),25);
EXPECT(T::NormalizeThrottle(2200,1),50);
EXPECT(T::NormalizeThrottle(1700,1),75);
EXPECT(T::NormalizeThrottle(1200,1),100);
T::potmax[1]=T::potmin[1];
EXPECT(T::NormalizeThrottle(2200,1),0);
EXPECT(T::NormalizeThrottle(2200,-1),0);
EXPECT(T::NormalizeThrottle(2200,2),0);
break; }
case 2: {
EXPECT(pedal(1,2000,3500),80);
EXPECT(pedal(0,2000,3500),0);
EXPECT(pedal(0,-2000,500,true),0);
break; }
case 3: {
EXPECT(pedal(1,0,770),0);
EXPECT(pedal(1,0,800),0);
EXPECT(pedal(1,0,2150),40);
EXPECT(pedal(1,0,3500),80);
for(int i=0;i<50;++i) pedal(1,0,2100,false,1);
for(int i=0;i<50;++i) EXPECT(pedal(1,0,2100,false,1),40);
break; }
case 4: {
EXPECT(pedal(-1,-1500,3500),30);
EXPECT(pedal(-1,-1500,2150),15);
EXPECT(pedal(-1,-1500,500),0);
Param::SetInt(Param::revRegen,1);
EXPECT(pedal(-1,-1500,500),-20);
EXPECT(pedal(-1,-700,500),-10);
break; }
case 5: {
EXPECT(pedal(1,0,3500,1),0);
EXPECT(pedal(1,99,3500,1),0);
EXPECT(pedal(1,199,3500,1),0);
EXPECT(pedal(1,200,3500,1),0);
EXPECT(pedal(1,450,3500,1),-7.5);
EXPECT(pedal(1,700,3500,1),-15.0);
EXPECT(pedal(1,950,3500,1),-22.5);
EXPECT(pedal(1,1200,3500,1),-30);
EXPECT(pedal(1,2400,3500,1),-30);
EXPECT(pedal(1,-700,3500,1),-15.0);
EXPECT(pedal(1,-1200,3500,1),-30);
break; }
case 6: {
EXPECT(pedal(1,0,500,0),0);
EXPECT(pedal(1,99,500,0),0);
EXPECT(pedal(1,199,500,0),0);
EXPECT(pedal(1,200,500,0),0);
EXPECT(pedal(1,450,500,0),-5.0);
EXPECT(pedal(1,700,500,0),-10.0);
EXPECT(pedal(1,950,500,0),-15.0);
EXPECT(pedal(1,1200,500,0),-20);
EXPECT(pedal(1,2400,500,0),-20);
EXPECT(pedal(1,-700,500,0),-10.0);
EXPECT(pedal(1,-1200,500,0),-20);
break; }
case 7: {
T::regenmax=0;
EXPECT(pedal(1,1500,500),0);
EXPECT(pedal(1,700,500),0);
EXPECT(pedal(1,1500,2150),40);
EXPECT(pedal(1,1500,3500,true),-30);
EXPECT(pedal(1,700,500,true),-15);
break; }
case 8: {
T::regenBrake=0;
EXPECT(pedal(1,1500,500),-20);
EXPECT(pedal(1,700,500),-10);
EXPECT(pedal(1,1500,3500,true),0);
EXPECT(pedal(1,700,500,true),0);
EXPECT(pedal(1,1500,3500),80);
break; }
case 9: {
EXPECT(T::RampThrottle(100),10);
EXPECT(T::RampThrottle(100),20);
EXPECT(T::RampThrottle(100),30);
EXPECT(T::RampThrottle(100),40);
EXPECT(T::RampThrottle(100),50);
EXPECT(T::RampThrottle(100),60);
EXPECT(T::RampThrottle(100),70);
EXPECT(T::RampThrottle(100),80);
EXPECT(T::RampThrottle(100),80);
EXPECT(T::RampThrottle(7),7);
EXPECT(T::RampThrottle(-90),-4);
EXPECT(T::RampThrottle(-90),-8);
EXPECT(T::RampThrottle(-90),-12);
EXPECT(T::RampThrottle(-90),-16);
EXPECT(T::RampThrottle(-90),-20);
EXPECT(T::RampThrottle(-90),-24);
EXPECT(T::RampThrottle(-90),-28);
EXPECT(T::RampThrottle(-90),-32);
EXPECT(T::RampThrottle(-90),-35);
EXPECT(T::RampThrottle(-90),-35);
EXPECT(T::RampThrottle(0),-31);
EXPECT(T::RampThrottle(0),-27);
break; }
case 10: {
Param::SetInt(Param::udcmin,300); Param::SetInt(Param::udclim,400);
float q=80; T::UdcLimitCommand(q,310); EXPECT(q,35); EXPECT(Param::GetInt(Param::TorqDerate),1);
q=80; T::UdcLimitCommand(q,299); EXPECT(q,0);
q=-30; T::UdcLimitCommand(q,396); EXPECT(q,-14); EXPECT(Param::GetInt(Param::TorqDerate),3);
q=-30; T::UdcLimitCommand(q,401); EXPECT(q,0);
Param::SetInt(Param::udcmin,0);
q=80; T::UdcLimitCommand(q,0); EXPECT(q,80);
break; }
case 11: {
Param::SetInt(Param::idcmax,100); Param::SetInt(Param::idcmin,-80);
float q=80; T::IdcLimitCommand(q,120); EXPECT(q,80);
for(int i=0;i<160;++i){ q=80; T::IdcLimitCommand(q,120); }
EXPECT(q,0); EXPECT(Param::GetInt(Param::TorqDerate),8);
q=-30; T::IdcLimitCommand(q,120); EXPECT(q,0); EXPECT(Param::GetInt(Param::TorqDerate),12);
Param::SetInt(Param::idcmax,0);
q=80; T::IdcLimitCommand(q,120); EXPECT(q,80);
break; }
case 12: {
float q=80;
for(int i=0;i<200;++i){ q=80; T::SpeedLimitCommand(q,6300); }
EXPECT(q,0);
q=-30; T::SpeedLimitCommand(q,6300); EXPECT(q,-30);
q=80; EXPECT(T::TemperatureDerate(85,85,q),false); EXPECT(q,80);
EXPECT(T::TemperatureDerate(86,85,q),true); EXPECT(q,50);
EXPECT(Param::GetInt(Param::TorqDerate),16);
q=-30; EXPECT(T::TemperatureDerate(86,85,q),true); EXPECT(q,-30);
EXPECT(T::TemperatureDerate(87,85,q),true); EXPECT(q,0);
q=80; EXPECT(T::TemperatureDerate(87,85,q),true); EXPECT(q,0);
break; }
