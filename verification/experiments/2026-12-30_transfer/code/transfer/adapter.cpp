#include <cstdio>
#include <cstdlib>
#include <cmath>
#include "throttle.h"

void Param::Change(Param::PARAM_NUM) {}
const char *errorListString = "";
using T = Throttle;
using Param::SetInt;

static bool good = true;
static int step = 0;
static void check(float actual, float expected) {
    ++step;
    if (!std::isfinite(actual) || std::fabs(actual-expected)>0.0005f) {
        std::fprintf(stderr,"check %d expected %.6f got %.6f\n",step,expected,actual);
        good = false;
    }
}
static void pedal(int dir,int speed,int adc,int channel,bool brake,float expected) {
    SetInt(Param::dir,dir);
    SetInt(Param::speed,speed);
    check(T::CalcThrottle(adc,channel,brake),expected);
}
static void reasons(int expected) {check(Param::GetInt(Param::TorqDerate),expected);}
static void voltage(float torque,float volts,float expected,int flags) {
    T::UdcLimitCommand(torque,volts);
    check(torque,expected);
    reasons(flags);
}
static void current(float torque,float amps,float expected,int flags) {
    T::IdcLimitCommand(torque,amps);
    check(torque,expected);
    reasons(flags);
}
static void speedCap(float torque,int rpm,float expected) {
    T::SpeedLimitCommand(torque,rpm);
    check(torque,expected);
}
int main(int argc,char **argv) {
    if (argc!=2) return 2;
    char *end;
    long id=std::strtol(argv[1],&end,10);
    if (*end || id<1 || id>12) return 2;
    T::potmin[0]=500; T::potmax[0]=3500;
    T::potmin[1]=3200; T::potmax[1]=800;
    T::throtdead=10; T::throtmin=-35; T::throtmax=90; T::throtmaxRev=30;
    T::regenendRpm=300; T::regenRpm=1300;
    T::regenBrake=-30; T::regenmax=-20;
    SetInt(Param::revRegen,0);
    SetInt(Param::TorqDerate,0);
    switch (id) {
#include "cases.inc"
    default: return 2;
    }
    return good && step ? 0 : 1;
}
