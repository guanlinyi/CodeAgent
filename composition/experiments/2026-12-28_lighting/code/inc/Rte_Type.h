#pragma once
#include "rtwtypes.h"
#include <stdbool.h>
typedef bool boolean;
typedef uint16_t uint16;
typedef uint8 ComplexTurnLightPositionType,ComplexTurnLightONOFFType;
typedef struct {uint8 TurnLightPosition,TurnLightOnOff,TurnLightDutyCycle,TurnLightCycle,TurnLightTimes,TurnLightNumber,TurnLightPriority;} TurnLightService;
enum {LEFT=1,RIGHT=2,ALL=3,FRONT_LEFT=4,FRONT_RIGHT=7,REAR_LEFT=6,REAR_RIGHT=9,OFF=1,ON=2};
extern uint8 cmd[4],rte[8],in[4];
void TurnLightService_TurnLightControl_Operation(const TurnLightService*);
