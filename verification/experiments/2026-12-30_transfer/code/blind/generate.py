"""Emit independent C++ scenario bodies in stable 1-based order."""
from textwrap import dedent

cases = []
ranges = []
for ch, low, high in [(0,500,3500),(1,1200,3200)]:
    for raw, expected, valid in [(low-201,low,0),(low-200,low,1),
                                  (high+200,high,1),(high+201,low,0)]:
        ranges.append(f'{{ int raw={raw}; EXPECT(T::CheckAndLimitRange(&raw,{ch}),{valid}); EXPECT(raw,{expected}); }}')
    for pct in [0,25,50,75,100]:
        raw = (high if ch else low) + (-1 if ch else 1)*(high-low)*pct//100
        ranges.append(f'EXPECT(T::NormalizeThrottle({raw},{ch}),{pct});')
cases.append('\n'.join(ranges)+"""
T::potmax[1]=T::potmin[1];
EXPECT(T::NormalizeThrottle(2200,1),0);
EXPECT(T::NormalizeThrottle(2200,-1),0);
EXPECT(T::NormalizeThrottle(2200,2),0);
""")
cases.append("""
EXPECT(pedal(1,2000,3500),80);
EXPECT(pedal(0,2000,3500),0);
EXPECT(pedal(0,-2000,500,true),0);
""")
cases.append("""
EXPECT(pedal(1,0,770),0);
EXPECT(pedal(1,0,800),0);
EXPECT(pedal(1,0,2150),40);
EXPECT(pedal(1,0,3500),80);
for(int i=0;i<50;++i) pedal(1,0,2100,false,1);
for(int i=0;i<50;++i) EXPECT(pedal(1,0,2100,false,1),40);
""")
cases.append("""
EXPECT(pedal(-1,-1500,3500),30);
EXPECT(pedal(-1,-1500,2150),15);
EXPECT(pedal(-1,-1500,500),0);
Param::SetInt(Param::revRegen,1);
EXPECT(pedal(-1,-1500,500),-20);
EXPECT(pedal(-1,-700,500),-10);
""")
for brake, peak, adc in [(True,-30,3500),(False,-20,500)]:
    rows=[]
    for rpm, scale in [(0,0),(99,0),(199,0),(200,0),(450,.25),(700,.5),
                       (950,.75),(1200,1),(2400,1),(-700,.5),(-1200,1)]:
        rows.append(f'EXPECT(pedal(1,{rpm},{adc},{int(brake)}),{peak*scale});')
    cases.append('\n'.join(rows))
cases.append("""
T::regenmax=0;
EXPECT(pedal(1,1500,500),0);
EXPECT(pedal(1,700,500),0);
EXPECT(pedal(1,1500,2150),40);
EXPECT(pedal(1,1500,3500,true),-30);
EXPECT(pedal(1,700,500,true),-15);
""")
cases.append("""
T::regenBrake=0;
EXPECT(pedal(1,1500,500),-20);
EXPECT(pedal(1,700,500),-10);
EXPECT(pedal(1,1500,3500,true),0);
EXPECT(pedal(1,700,500,true),0);
EXPECT(pedal(1,1500,3500),80);
""")
cases.append('\n'.join(f'EXPECT(T::RampThrottle({req}),{want});'
                       for req,want in [(100,i) for i in [10,20,30,40,50,60,70,80,80]]
                       + [(7,7)]+[(-90,i) for i in [-4,-8,-12,-16,-20,-24,-28,-32,-35,-35]]
                       + [(0,-31),(0,-27)]))
cases.append("""
Param::SetInt(Param::udcmin,300); Param::SetInt(Param::udclim,400);
float q=80; T::UdcLimitCommand(q,310); EXPECT(q,35); EXPECT(Param::GetInt(Param::TorqDerate),1);
q=80; T::UdcLimitCommand(q,299); EXPECT(q,0);
q=-30; T::UdcLimitCommand(q,396); EXPECT(q,-14); EXPECT(Param::GetInt(Param::TorqDerate),3);
q=-30; T::UdcLimitCommand(q,401); EXPECT(q,0);
Param::SetInt(Param::udcmin,0);
q=80; T::UdcLimitCommand(q,0); EXPECT(q,80);
""")
cases.append("""
Param::SetInt(Param::idcmax,100); Param::SetInt(Param::idcmin,-80);
float q=80; T::IdcLimitCommand(q,120); EXPECT(q,80);
for(int i=0;i<160;++i){ q=80; T::IdcLimitCommand(q,120); }
EXPECT(q,0); EXPECT(Param::GetInt(Param::TorqDerate),8);
q=-30; T::IdcLimitCommand(q,120); EXPECT(q,0); EXPECT(Param::GetInt(Param::TorqDerate),12);
Param::SetInt(Param::idcmax,0);
q=80; T::IdcLimitCommand(q,120); EXPECT(q,80);
""")
cases.append("""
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
""")
assert len(cases)==12
for i,case in enumerate(cases,1):
    print(f'case {i}: {{')
    print(dedent(case).strip())
    print('break; }')
