# 静态架构与调度候选

分析 282 个编译单元，8505 个语法调用点。含错误诊断的单元有 277 个。

## 分层与跨层调用次数（L3 以上）

~~~mermaid
flowchart TD
L3["服务 · 76"]
L2["平台 · 33"]
L4["未知 · 34"]
L0["MCAL · 137"]
L5["测试 · 1"]
L1["RTE · 1"]
L0 -->|25| L4
L4 -->|59| L0
L2 -->|30| L4
L3 -->|9| L0
L3 -->|3| L4
L1 -->|33| L3
L1 -->|4| L4
L1 -->|1| L0
L4 -->|12| L2
L5 -->|2| L4
L5 -->|2| L0
L0 -->|1| L5
L0 -->|1| L2
L2 -->|15| L3
~~~

## 调度与调用拓扑（前 120 条，按名称聚合）

~~~mermaid
flowchart LR
N0["Rte_Al_TE2_Core0_10ms_Task_0_10ms"] -->|2 ms| N1["Rte_Ev_Cyclic2_Core0_10ms_Task_0_10ms"]
N1["Rte_Ev_Cyclic2_Core0_10ms_Task_0_10ms"] -->|core 0| N2["Core0_10ms_Task"]
N3["Rte_Al_TE2_Core1_10ms_Task_0_10ms"] -->|10 ms| N4["Rte_Ev_Cyclic2_Core1_10ms_Task_0_10ms"]
N4["Rte_Ev_Cyclic2_Core1_10ms_Task_0_10ms"] -->|core 1| N5["Core1_10ms_Task"]
N6["Rte_Al_TE2_Core2_10ms_Task_0_10ms"] -->|10 ms| N7["Rte_Ev_Cyclic2_Core2_10ms_Task_0_10ms"]
N7["Rte_Ev_Cyclic2_Core2_10ms_Task_0_10ms"] -->|core 2| N8["Core2_10ms_Task"]
N9["Rte_Al_TE2_Core3_10ms_Task_0_10ms"] -->|10 ms| N10["Rte_Ev_Cyclic2_Core3_10ms_Task_0_10ms"]
N10["Rte_Ev_Cyclic2_Core3_10ms_Task_0_10ms"] -->|core 3| N11["Core3_10ms_Task"]
N12["ActivateTask"] -->|L3| N13["Os_Hal_Trap"]
N12["ActivateTask"] -->|L3| N14["Os_TrapCallActivateTask"]
N12["ActivateTask"] -->|L3| N15["Os_TrapIsTrapForWriteAccessRequired"]
N16["AllowAccess"] -->|L3| N13["Os_Hal_Trap"]
N16["AllowAccess"] -->|L3| N17["Os_TrapCallAllowAccess"]
N16["AllowAccess"] -->|L3| N15["Os_TrapIsTrapForWriteAccessRequired"]
N18["BEGIN_DATA_SECTION"] -->|L2| N19["IfxCpu_Irq_getTos"]
N20["CallTrustedFunction"] -->|L3| N13["Os_Hal_Trap"]
N20["CallTrustedFunction"] -->|L3| N21["Os_TrapCallCallTrustedFunction"]
N20["CallTrustedFunction"] -->|L3| N15["Os_TrapIsTrapForWriteAccessRequired"]
N22["CancelAlarm"] -->|L3| N13["Os_Hal_Trap"]
N22["CancelAlarm"] -->|L3| N23["Os_TrapCallCancelAlarm"]
N22["CancelAlarm"] -->|L3| N15["Os_TrapIsTrapForWriteAccessRequired"]
N24["ChainTask"] -->|L3| N13["Os_Hal_Trap"]
N24["ChainTask"] -->|L3| N25["Os_TrapCallChainTask"]
N24["ChainTask"] -->|L3| N15["Os_TrapIsTrapForWriteAccessRequired"]
N26["CheckISRMemoryAccess"] -->|L3| N13["Os_Hal_Trap"]
N26["CheckISRMemoryAccess"] -->|L3| N27["Os_TrapCallCheckISRMemoryAccess"]
N26["CheckISRMemoryAccess"] -->|L3| N28["Os_TrapIsTrapForReadAccessRequired"]
N29["CheckObjectAccess"] -->|L3| N13["Os_Hal_Trap"]
N29["CheckObjectAccess"] -->|L3| N30["Os_TrapCallCheckObjectAccess"]
N29["CheckObjectAccess"] -->|L3| N15["Os_TrapIsTrapForWriteAccessRequired"]
N31["CheckObjectOwnership"] -->|L3| N13["Os_Hal_Trap"]
N31["CheckObjectOwnership"] -->|L3| N32["Os_TrapCallCheckObjectOwnership"]
N31["CheckObjectOwnership"] -->|L3| N15["Os_TrapIsTrapForWriteAccessRequired"]
N33["CheckTaskMemoryAccess"] -->|L3| N13["Os_Hal_Trap"]
N33["CheckTaskMemoryAccess"] -->|L3| N34["Os_TrapCallCheckTaskMemoryAccess"]
N33["CheckTaskMemoryAccess"] -->|L3| N28["Os_TrapIsTrapForReadAccessRequired"]
N35["ClearEvent"] -->|L3| N13["Os_Hal_Trap"]
N35["ClearEvent"] -->|L3| N36["Os_TrapCallClearEvent"]
N35["ClearEvent"] -->|L3| N15["Os_TrapIsTrapForWriteAccessRequired"]
N37["ControlIdle"] -->|L3| N13["Os_Hal_Trap"]
N37["ControlIdle"] -->|L3| N38["Os_TrapCallControlIdle"]
N37["ControlIdle"] -->|L3| N15["Os_TrapIsTrapForWriteAccessRequired"]
N39["CurrentControl_step"] -->|L4| N40["GetSection"]
N39["CurrentControl_step"] -->|L4| N41["look1_is16lftf_bingc"]
N39["CurrentControl_step"] -->|L4| N41["look1_is16lftf_bingc"]
N39["CurrentControl_step"] -->|L4| N42["look1_iu16lftf_bingc"]
N39["CurrentControl_step"] -->|L4| N42["look1_iu16lftf_bingc"]
N39["CurrentControl_step"] -->|L4| N42["look1_iu16lftf_bingc"]
N39["CurrentControl_step"] -->|L4| N42["look1_iu16lftf_bingc"]
N43["DisableAllInterrupts"] -->|L3| N13["Os_Hal_Trap"]
N43["DisableAllInterrupts"] -->|L3| N44["Os_TrapCallDisableAllInterrupts"]
N43["DisableAllInterrupts"] -->|L3| N15["Os_TrapIsTrapForWriteAccessRequired"]
N45["EnableAllInterrupts"] -->|L3| N13["Os_Hal_Trap"]
N45["EnableAllInterrupts"] -->|L3| N46["Os_TrapCallEnableAllInterrupts"]
N45["EnableAllInterrupts"] -->|L3| N15["Os_TrapIsTrapForWriteAccessRequired"]
N47["GetActiveApplicationMode"] -->|L3| N13["Os_Hal_Trap"]
N47["GetActiveApplicationMode"] -->|L3| N48["Os_TrapCallGetActiveApplicationMode"]
N47["GetActiveApplicationMode"] -->|L3| N28["Os_TrapIsTrapForReadAccessRequired"]
N49["GetAlarm"] -->|L3| N13["Os_Hal_Trap"]
N49["GetAlarm"] -->|L3| N50["Os_TrapCallGetAlarm"]
N49["GetAlarm"] -->|L3| N15["Os_TrapIsTrapForWriteAccessRequired"]
N51["GetAlarmBase"] -->|L3| N13["Os_Hal_Trap"]
N51["GetAlarmBase"] -->|L3| N52["Os_TrapCallGetAlarmBase"]
N51["GetAlarmBase"] -->|L3| N28["Os_TrapIsTrapForReadAccessRequired"]
N53["GetApplicationID"] -->|L3| N13["Os_Hal_Trap"]
N53["GetApplicationID"] -->|L3| N54["Os_TrapCallGetApplicationID"]
N53["GetApplicationID"] -->|L3| N28["Os_TrapIsTrapForReadAccessRequired"]
N55["GetApplicationState"] -->|L3| N13["Os_Hal_Trap"]
N55["GetApplicationState"] -->|L3| N56["Os_TrapCallGetApplicationState"]
N55["GetApplicationState"] -->|L3| N15["Os_TrapIsTrapForWriteAccessRequired"]
N57["GetCoreID"] -->|L3| N13["Os_Hal_Trap"]
N57["GetCoreID"] -->|L3| N58["Os_TrapCallGetCoreID"]
N57["GetCoreID"] -->|L3| N28["Os_TrapIsTrapForReadAccessRequired"]
N59["GetCounterValue"] -->|L3| N13["Os_Hal_Trap"]
N59["GetCounterValue"] -->|L3| N60["Os_TrapCallGetCounterValue"]
N59["GetCounterValue"] -->|L3| N15["Os_TrapIsTrapForWriteAccessRequired"]
N61["GetCurrentApplicationID"] -->|L3| N13["Os_Hal_Trap"]
N61["GetCurrentApplicationID"] -->|L3| N62["Os_TrapCallGetCurrentApplicationID"]
N61["GetCurrentApplicationID"] -->|L3| N28["Os_TrapIsTrapForReadAccessRequired"]
N63["GetElapsedValue"] -->|L3| N13["Os_Hal_Trap"]
N63["GetElapsedValue"] -->|L3| N64["Os_TrapCallGetElapsedValue"]
N63["GetElapsedValue"] -->|L3| N15["Os_TrapIsTrapForWriteAccessRequired"]
N65["GetEvent"] -->|L3| N13["Os_Hal_Trap"]
N65["GetEvent"] -->|L3| N66["Os_TrapCallGetEvent"]
N65["GetEvent"] -->|L3| N15["Os_TrapIsTrapForWriteAccessRequired"]
N67["GetISRID"] -->|L3| N13["Os_Hal_Trap"]
N67["GetISRID"] -->|L3| N68["Os_TrapCallGetISRID"]
N67["GetISRID"] -->|L3| N28["Os_TrapIsTrapForReadAccessRequired"]
N69["GetNumberOfActivatedCores"] -->|L3| N13["Os_Hal_Trap"]
N69["GetNumberOfActivatedCores"] -->|L3| N70["Os_TrapCallGetNumberOfActivatedCores"]
N69["GetNumberOfActivatedCores"] -->|L3| N28["Os_TrapIsTrapForReadAccessRequired"]
N71["GetResource"] -->|L3| N13["Os_Hal_Trap"]
N71["GetResource"] -->|L3| N72["Os_TrapCallGetResource"]
N71["GetResource"] -->|L3| N15["Os_TrapIsTrapForWriteAccessRequired"]
N73["GetScheduleTableStatus"] -->|L3| N13["Os_Hal_Trap"]
N73["GetScheduleTableStatus"] -->|L3| N74["Os_TrapCallGetScheduleTableStatus"]
N73["GetScheduleTableStatus"] -->|L3| N15["Os_TrapIsTrapForWriteAccessRequired"]
N75["GetSpinlock"] -->|L3| N76["Os_Api_GetSpinlock"]
N77["GetTaskID"] -->|L3| N13["Os_Hal_Trap"]
N77["GetTaskID"] -->|L3| N78["Os_TrapCallGetTaskID"]
N77["GetTaskID"] -->|L3| N28["Os_TrapIsTrapForReadAccessRequired"]
N79["GetTaskState"] -->|L3| N13["Os_Hal_Trap"]
N79["GetTaskState"] -->|L3| N80["Os_TrapCallGetTaskState"]
N79["GetTaskState"] -->|L3| N15["Os_TrapIsTrapForWriteAccessRequired"]
N81["IFX_UNUSED_PARAMETER"] -->|L3| N82["IfxGtm_Tom_Ch_setCompareShadow"]
N81["IFX_UNUSED_PARAMETER"] -->|L3| N82["IfxGtm_Tom_Ch_setCompareShadow"]
N83["IfxAsclin_Asc_blockingRead"] -->|L3| N84["IfxAsclin_Asc_read"]
N85["IfxAsclin_Asc_blockingWrite"] -->|L3| N86["IfxAsclin_Asc_write"]
N87["IfxAsclin_Asc_canReadCount"] -->|L3| N88["Ifx_Fifo_canReadCount"]
N89["IfxAsclin_Asc_canWriteCount"] -->|L3| N90["Ifx_Fifo_canWriteCount"]
N91["IfxAsclin_Asc_clearRx"] -->|L3| N92["Ifx_Fifo_clear"]
N93["IfxAsclin_Asc_clearTx"] -->|L3| N92["Ifx_Fifo_clear"]
N94["IfxAsclin_Asc_disableModule"] -->|L3| N95["IfxScuWdt_clearCpuEndinit"]
N94["IfxAsclin_Asc_disableModule"] -->|L3| N96["IfxScuWdt_getCpuWatchdogPassword"]
N94["IfxAsclin_Asc_disableModule"] -->|L3| N97["IfxScuWdt_setCpuEndinit"]
N98["IfxAsclin_Asc_initModule"] -->|L3| N99["IfxAsclin_enableModule"]
N98["IfxAsclin_Asc_initModule"] -->|L3| N100["IfxAsclin_getSrcPointerEr"]
N98["IfxAsclin_Asc_initModule"] -->|L3| N101["IfxAsclin_getSrcPointerRx"]
N98["IfxAsclin_Asc_initModule"] -->|L3| N102["IfxAsclin_getSrcPointerTx"]
N98["IfxAsclin_Asc_initModule"] -->|L3| N103["IfxAsclin_setBitTiming"]
~~~

静态关系不证明运行发生。同名节点及精确文件行号请核对 sites.json、clang.json 和 relations.json。
