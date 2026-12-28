#include "Rte_Type.h"
#include <stdio.h>
void TurnLightArb_Init(void),TurnLightArb_Runnable_10ms(void);
uint8 cmd[4],rte[8],in[4];
int main(void){
 if(fread(in,1,4,stdin)!=4)return 2;
 TurnLightArb_Init();TurnLightArb_Runnable_10ms();
 TurnLightService req={in[0],ON,0,in[2],0,in[1],3};
 TurnLightService_TurnLightControl_Operation(&req);
 TurnLightArb_Runnable_10ms();
 fwrite(cmd,1,4,stdout);
}
