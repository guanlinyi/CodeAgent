#include "TurnLightAct.h"
#include <string.h>
#include <stdio.h>
uint8 dio[17],cmd[4],rte[8];
extern void TurnLightAct_Init(void);
extern void TurnLightAct_Runnable_10ms(void);
int main(void){
 while(fread(cmd,1,4,stdin)==4){
 if(cmd[0]==255){
 memset(&TurnLightAct_B,0,sizeof TurnLightAct_B);
 memset(&TurnLightAct_DW,0,sizeof TurnLightAct_DW);
 memset(dio,255,sizeof dio);memset(rte,255,sizeof rte);memset(cmd,0,4);
 TurnLightAct_Init();}
 TurnLightAct_Runnable_10ms();
 uint8 ports[]={dio[0],dio[1],dio[15],dio[16]};
 fwrite(ports,1,4,stdout);fwrite(rte,1,8,stdout);
 }return 0;
}
