# 可检索组件说明书
时间单位为毫秒。波形组件可用模式由探针测出，起亮等待不含首次复位。

## step_0　从周期命令生成单路闪烁波形

接口 Instance* + uint8 → 0/1，周期 10 ms。各实例状态独立。清零后先输入 0 初始化。切换模式前先复位。

来源 TurnLightAct.c:[89, 269]。核验依据为602300 帧逻辑差分。

- 每拍毫秒 `period:10` 
- 提取自 `origin:TurnLightAct.c:[89, 269]` 
- 独占实例 `state:step_0` 
- 原输入 `input:Rte_Read_TurnLamp_FL_Out_u8_Signal` 
- 可输出半周期毫秒 `half:400` mode=1 warm=41
- 可输出半周期毫秒 `half:200` mode=3 warm=21

## emit_0　把逻辑灯态写到低有效引脚

接口 uint8 → PTD0，周期 10 ms。仅接受 0/1。只允许最终仲裁器写入。

来源 TurnLight_FunctionCallSubsystem。核验依据为引脚路径与主机回归。

- 每拍毫秒 `period:10` 
- 提取自 `origin:TurnLight_FunctionCallSubsystem` 
- 写入 `PTD0` 

## step_1　从周期命令生成单路闪烁波形

接口 Instance* + uint8 → 0/1，周期 10 ms。各实例状态独立。清零后先输入 0 初始化。切换模式前先复位。

来源 TurnLightAct.c:[463, 602]。核验依据为602300 帧逻辑差分。

- 每拍毫秒 `period:10` 
- 提取自 `origin:TurnLightAct.c:[463, 602]` 
- 独占实例 `state:step_1` 
- 原输入 `input:Rte_Read_TurnLapm_FR_Out_u8_Signal` 
- 可输出半周期毫秒 `half:400` mode=1 warm=41
- 可输出半周期毫秒 `half:200` mode=3 warm=21

## emit_1　把逻辑灯态写到低有效引脚

接口 uint8 → PTD1，周期 10 ms。仅接受 0/1。只允许最终仲裁器写入。

来源 TurnLigh_FunctionCallSubsystem1。核验依据为引脚路径与主机回归。

- 每拍毫秒 `period:10` 
- 提取自 `origin:TurnLigh_FunctionCallSubsystem1` 
- 写入 `PTD1` 

## step_2　从周期命令生成单路闪烁波形

接口 Instance* + uint8 → 0/1，周期 10 ms。各实例状态独立。清零后先输入 0 初始化。切换模式前先复位。

来源 TurnLightAct.c:[276, 456]。核验依据为602300 帧逻辑差分。

- 每拍毫秒 `period:10` 
- 提取自 `origin:TurnLightAct.c:[276, 456]` 
- 独占实例 `state:step_2` 
- 原输入 `input:Rte_Read_TurnLamp_RL_Out_u8_Signal` 
- 可输出半周期毫秒 `half:400` mode=1 warm=41
- 可输出半周期毫秒 `half:200` mode=3 warm=21

## emit_2　把逻辑灯态写到低有效引脚

接口 uint8 → PTD15，周期 10 ms。仅接受 0/1。只允许最终仲裁器写入。

来源 TurnLigh_FunctionCallSubsystem2。核验依据为引脚路径与主机回归。

- 每拍毫秒 `period:10` 
- 提取自 `origin:TurnLigh_FunctionCallSubsystem2` 
- 写入 `PTD15` 

## step_3　从周期命令生成单路闪烁波形

接口 Instance* + uint8 → 0/1，周期 10 ms。各实例状态独立。清零后先输入 0 初始化。切换模式前先复位。

来源 TurnLightAct.c:[609, 748]。核验依据为602300 帧逻辑差分。

- 每拍毫秒 `period:10` 
- 提取自 `origin:TurnLightAct.c:[609, 748]` 
- 独占实例 `state:step_3` 
- 原输入 `input:Rte_Read_TurnLapme_RR_Out_u8_Signal` 
- 可输出半周期毫秒 `half:400` mode=1 warm=41
- 可输出半周期毫秒 `half:200` mode=3 warm=21

## emit_3　把逻辑灯态写到低有效引脚

接口 uint8 → PTD16，周期 10 ms。仅接受 0/1。只允许最终仲裁器写入。

来源 TurnLigh_FunctionCallSubsystem3。核验依据为引脚路径与主机回归。

- 每拍毫秒 `period:10` 
- 提取自 `origin:TurnLigh_FunctionCallSubsystem3` 
- 写入 `PTD16` 

## background　原转向、手动双闪、锁车、解锁与制动仲裁

接口 拨杆、点火、事件位 → 灯态与控制来源，周期 10 ms。持续运行，复用时禁止二次写引脚。

来源 product/policy.c。核验依据为旧版回归包。

- 处理事件 `event:lock` mask=1 pulses=2
- 处理事件 `event:unlock` mask=2 pulses=1
- 处理事件 `event:emergency` mask=4 pulses=0
- 驱动 `emit_0` 
- 驱动 `emit_1` 
- 驱动 `emit_2` 
- 驱动 `emit_3` 
