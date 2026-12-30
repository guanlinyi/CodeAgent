#include <cmath>
#include <cstdio>
#include <cstdlib>
#include "throttle.h"

void Param::Change(Param::PARAM_NUM) {}
const char *errorListString = "";
using T = Throttle;
static bool ok = true;

static void check(int line, const char *expr, float actual, float expected) {
  if (!std::isfinite(actual) || std::fabs(actual-expected)>0.001f) {
    std::fprintf(stderr,"line %d %s expected %g observed %g\n",line,expr,expected,actual);
    ok = false;
  }
}
#define EXPECT(expr, value) check(__LINE__, #expr, (expr), (value))
static float pedal(int dir,int rpm,int adc,bool brake=false,int channel=0) {
  Param::SetInt(Param::speed,rpm);
  Param::SetInt(Param::dir,dir);
  return T::CalcThrottle(adc,channel,brake);
}
int main(int argc,char **argv) {
  if(argc!=2) return 2;
  char *end;
  long id=std::strtol(argv[1],&end,10);
  if(*end || id<1 || id>12) return 2;
  T::potmin[0]=500; T::potmax[0]=3500;
  T::potmin[1]=3200; T::potmax[1]=1200;
  T::throtdead=10; T::throtmax=80; T::throtmaxRev=30; T::throtmin=-35;
  T::regenendRpm=200; T::regenRpm=1200; T::regenmax=-20; T::regenBrake=-30;
  T::throttleRamp=10; T::regenRamp=4; T::speedLimit=6000;
  Param::SetInt(Param::TorqDerate,0);
  Param::SetInt(Param::revRegen,0);
  switch(id) {
#include "cases.inc"
    default: return 2;
  }
  return ok?0:1;
}
