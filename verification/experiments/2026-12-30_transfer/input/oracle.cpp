#include <cstdlib>
#include "throttle.h"

void Param::Change(Param::PARAM_NUM) {}
const char *errorListString = "";

static int check(float actual, float expected) {
  return (actual >= expected - 0.001f && actual <= expected + 0.001f) ? 0 : 1;
}

int main(int argc, char **argv) {
  if (argc != 2) return 2;
  using T = Throttle;
  T::potmin[0] = 500;
  T::potmax[0] = 2500;
  T::potmin[1] = 1000;
  T::potmax[1] = 3000;
  T::throtdead = 0;
  T::throtmax = 100;
  T::throtmaxRev = 30;
  T::throtmin = -100;
  T::regenendRpm = 200;
  T::regenRpm = 1000;
  T::regenmax = -20;
  T::regenBrake = -60;
  Param::SetInt(Param::dir, 1);
  Param::SetInt(Param::speed, 600);
  float command = 80;
  int raw = 2550;
  switch (std::atoi(argv[1])) {
    case 1:
      return T::CheckAndLimitRange(&raw, 0) && raw == 2500 ? 0 : 1;
    case 2:
      return check(T::NormalizeThrottle(2000, 1), 50);
    case 3:
      return check(T::CalcThrottle(500, 0, true), -30);
    case 4:
      T::throtdead = 10;
      return check(T::CalcThrottle(2500, 0, false), 100);
    case 5:
      Param::SetInt(Param::dir, -1);
      return check(T::CalcThrottle(2500, 0, false), 30);
    case 6:
      return check(T::CalcThrottle(500, 0, false), -10);
    case 7:
      T::throttleRamp = 2;
      T::regenRamp = 5;
      return check(T::RampThrottle(-30), -5);
    case 8:
      Param::SetInt(Param::TorqDerate, 8);
      T::TemperatureDerate(81, 80, command);
      return Param::GetInt(Param::TorqDerate) == 24 ? 0 : 1;
    case 9:
      Param::SetInt(Param::udcmin, 300);
      Param::SetInt(Param::udclim, 420);
      command = -60;
      T::UdcLimitCommand(command, 410);
      return check(command, -35);
    case 10:
      Param::SetInt(Param::idcmax, 100);
      T::IdcLimitCommand(command, 160);
      return check(command, 80);
    case 11:
      T::speedLimit = 500;
      T::SpeedLimitCommand(command, 6400);
      return check(command, 25);
    case 12:
      Param::SetInt(Param::speed, 0);
      for (int i = 0; i < 50; ++i) T::CalcThrottle(1300, 0, false);
      return check(T::CalcThrottle(1300, 0, false), 40);
    default:
      return 2;
  }
}
