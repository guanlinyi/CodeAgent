#include "rtwtypes.h"
extern uint8 dio[17];
#define Dio_ReadChannel(i) dio[i]
#define Dio_WriteChannel(i,v) (dio[i]=(v))
#define DioConf_DioChannel_DioChannel_PTD0 0
#define DioConf_DioChannel_DioChannel_PTD1 1
#define DioConf_DioChannel_DioChannel_PTD15 15
#define DioConf_DioChannel_DioChannel_PTD16 16
