"""Emit twelve isolated C++ switch branches. Each branch is one driving trace."""
from collections import deque

count = 0
def trace(body):
    global count
    count += 1
    print(f"case {count}: {{\n{body}\n break;\n}}")

s = []
for ch,lo,hi in [(0,500,3500),(1,800,3200)]:
    for x in (lo-201,lo-200,lo-1,lo,lo+1,hi-1,hi,hi+1,hi+200,hi+201):
        ok = lo-200 <= x <= hi+200
        y = min(hi,max(lo,x)) if ok else lo
        s.append(f'{{int v={x}; check(T::CheckAndLimitRange(&v,{ch}),{int(ok)}); check(v,{y});}}')
trace('\n'.join(s))

s = []
for p in (0,1,25,50,73,99,100):
    for ch,x in enumerate((500+30*p,3200-24*p)):
        s.append(f'check(T::NormalizeThrottle({x},{ch}),{p});')
trace('\n'.join(s)+"""
check(T::NormalizeThrottle(500,-1),0);
check(T::NormalizeThrottle(500,2),0);
T::potmax[1]=3200;
check(T::NormalizeThrottle(3000,1),0);""")

trace("""
pedal(0,1800,3500,0,false,0);
pedal(0,1800,3500,0,true,0);
pedal(1,299,3500,0,true,0);
pedal(1,300,3500,0,true,0);
pedal(1,301,3500,0,true,-0.03);
pedal(1,-800,3500,0,true,-15);
pedal(1,1299,500,0,true,-29.97);
pedal(1,1300,3500,0,true,-30);
pedal(1,1700,500,0,true,-30);""")

trace("""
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
pedal(1,1500,3500,0,false,90);""")

trace("""
pedal(-1,-1800,3200,1,false,0);
pedal(-1,-1800,1880,1,false,15);
pedal(-1,-1800,800,1,false,30);
SetInt(Param::revRegen,1);
pedal(-1,-1800,3200,1,false,-20);
pedal(-1,-800,3200,1,false,-10);
pedal(-1,-1800,1880,1,false,5);
pedal(-1,-1800,800,1,false,30);
SetInt(Param::revRegen,0);
pedal(-1,-1800,3200,1,false,0);""")

# A one-percent pulse is visible through the public interface at low speed.
window = deque([0]*50,maxlen=50)
s = ['T::throtdead=0; T::throtmax=100;']
for p in [1,0,1]+[0]*50+[1]*50+[0]*51:
    window.append(p)
    s.append(f'pedal(1,0,{500+30*p},0,false,{sum(window)/50});')
trace('\n'.join(s))

s = ['T::throttleRamp=17; T::regenRamp=6;']
for request,expected in [(100,17),(100,34),(100,51),(100,68),(100,85),(100,90),
                         (100,90),(22,22),(-80,-6),(-80,-12),(-80,-18),
                         (-80,-24),(-80,-30),(-80,-35),(-80,-35),(-27,-29),
                         (-27,-27),(0,-21),(20,-4),(10,10),(0,0)]:
    s.append(f'check(T::RampThrottle({request}),{expected});')
trace('\n'.join(s))

s = ['SetInt(Param::TorqDerate,3);']
flags = 3
for temp,limit in [(84,100),(85,100),(85.25,50),(86.75,50),(87,0),(95,0),(84,100)]:
    for t in (90,-90,50,-50,25,-25,0):
        s.append(f'{{float v={t}; check(T::TemperatureDerate({temp},85,v),{int(limit<100)}); check(v,{max(-limit,min(limit,t))});}}')
    if limit == 50: flags |= 16
    s.append(f"reasons({flags});")
trace('\n'.join(s))

trace("""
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
voltage(-30,410,-30,3);""")

trace("""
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
current(-30,100,-30,12);""")

trace("""
T::speedLimit=1000;
speedCap(90,9600,90);
speedCap(90,3800,50);
speedCap(90,3936,1);
speedCap(90,1012,0);
speedCap(90,1045,0);
speedCap(90,2600,0);
speedCap(-30,1100,-30);
speedCap(90,0,0);
speedCap(90,0,8);""")

trace("""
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
check(T::CalcCruiseSpeed(380),40);""")
assert count == 12
