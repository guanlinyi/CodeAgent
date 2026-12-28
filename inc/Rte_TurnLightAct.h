#pragma once
#include "Rte_Cdd_IoHwAb.h"
extern uint8 cmd[4],rte[8];
#define Rte_Read_TurnLamp_FL_Out_u8_Signal(p) (*(p)=cmd[0])
#define Rte_Read_TurnLapm_FR_Out_u8_Signal(p) (*(p)=cmd[1])
#define Rte_Read_TurnLamp_RL_Out_u8_Signal(p) (*(p)=cmd[2])
#define Rte_Read_TurnLapme_RR_Out_u8_Signal(p) (*(p)=cmd[3])
#define Rte_Write_TurnLampCtrlCmd_FL_u8_signal(x) (rte[0]=(x))
#define Rte_Write_TurnLampCtrlCmd_FR_u8_signa(x) (rte[1]=(x))
#define Rte_Write_TurnLampCtrlCmd_RL_u8_signal(x) (rte[2]=(x))
#define Rte_Write_TurnLampCtrlCmd_RR_u8_signal(x) (rte[3]=(x))
#define Rte_Write_Com_CAN_LA_St_DirectionLampL_u8_signal(x) (rte[4]=(x))
#define Rte_Write_Com_CAN_LA_St_DirectionLampR_u8_signal(x) (rte[5]=(x))
#define Rte_Write_CountSignal_Left_u8_Signal(x) (rte[6]=(x))
#define Rte_Write_CountSignal_Right_u8_Signal(x) (rte[7]=(x))
#define Rte_Call_IoHwAb_TurnLightCtrlCmd_FL_Operation IoHwAb_TurnLightCtrlCmd_FL_Operation
#define Rte_Call_IoHwAb_TurnLightCtrlCmd_FR_Operation IoHwAb_TurnLightCtrlCmd_FR_Operation
#define Rte_Call_IoHwAb_TurnLightCtrlCmd_RL_Operation IoHwAb_TurnLightCtrlCmd_RL_Operation
#define Rte_Call_IoHwAb_TurnLightCtrlCmd_RR_Operation IoHwAb_TurnLightCtrlCmd_RR_Operation
