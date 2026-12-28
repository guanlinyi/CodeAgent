#include <stdio.h>
#include "Rte_Type.h"
#include "policy.h"
uint8 cmd[4],rte[8],in[4],dio[17];
void TurnLight_Init(void),TurnLightArb_Init(void),TurnLightAct_Init(void);
void TurnLight_Runnable_10ms(void),TurnLightArb_Runnable_10ms(void),TurnLightAct_Runnable_10ms(void);
extern uint8 extra;
void prepare_extension(void);
int main(void){
 prepare_extension();
 TurnLight_Init();TurnLightArb_Init();TurnLightAct_Init();
 if(!policy_init()) return 3;
 while(fread(in,1,4,stdin)==4 && fread(&extra,1,1,stdin)==1){
  TurnLight_Runnable_10ms();TurnLightArb_Runnable_10ms();TurnLightAct_Runnable_10ms();
  uint8 applied[8];
  uint8 owner=policy_step(in[3],in[0],in[1],cmd,rte,applied);
  uint8 pins[]={dio[0],dio[1],dio[15],dio[16]};
  fwrite(cmd,1,4,stdout);fwrite(applied,1,8,stdout);fwrite(pins,1,4,stdout);
#ifndef LEGACY_FORMAT
  fwrite(&owner,1,1,stdout);
#endif
 }
 return 0;
}
