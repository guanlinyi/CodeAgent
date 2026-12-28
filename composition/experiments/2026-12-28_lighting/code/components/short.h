#ifndef SHORT_POLICY_H
#define SHORT_POLICY_H
#include "rtwtypes.h"
#ifndef FLASH_LIMIT
#define FLASH_LIMIT 5U
#endif
#if FLASH_LIMIT < 1 || FLASH_LIMIT > 254
#error Invalid short flash limit
#endif
static inline uint8 short_limit(void) { return (uint8)FLASH_LIMIT; }
static inline uint8 short_done(uint8 completed) { return completed == short_limit(); }
#endif
