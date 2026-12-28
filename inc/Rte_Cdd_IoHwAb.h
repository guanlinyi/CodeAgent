#pragma once
#include "rtwtypes.h"
#define FUNC(t,s) t
#define FN(k) void IoHwAb_TurnLightCtrlCmd_##k##_Operation(uint8);
FN(FL) FN(FR) FN(RL) FN(RR)
