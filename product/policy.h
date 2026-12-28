#pragma once
#include "rtwtypes.h"
int policy_init(void);
uint8 policy_step(uint8 events, uint8 switch_input, uint8 hazard_input,
                  const uint8 commands[4], const uint8 legacy[8], uint8 applied[8]);
