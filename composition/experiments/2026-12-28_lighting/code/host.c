#include <stdio.h>
#include "Rte_Type.h"
uint8 cmd[4],rte[8],in[4],dio[17];
void TurnLight_Init(void),TurnLightArb_Init(void),TurnLightAct_Init(void);
void TurnLight_Runnable_10ms(void),TurnLightArb_Runnable_10ms(void),TurnLightAct_Runnable_10ms(void);
int main(void){
 TurnLight_Init();TurnLightArb_Init();TurnLightAct_Init();
 while(fread(in,1,4,stdin)==4){
 TurnLight_Runnable_10ms();TurnLightArb_Runnable_10ms();TurnLightAct_Runnable_10ms();
 uint8 pins[]={dio[0],dio[1],dio[15],dio[16]};
 fwrite(cmd,1,4,stdout);fwrite(rte,1,8,stdout);fwrite(pins,1,4,stdout);
 }
}
