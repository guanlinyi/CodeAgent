# 从工程原始报文定义到虚拟 CAN 台架

主归属为测试与验证，集成和自我进化复用本页证据。目标是在不提供接口映射、调用模板、测试向量和仿真脚本的条件下，从已有 DBC 与 C 源码生成可执行测试。正式命令使用规则、libclang、编译器与 Renode，执行时不调用外部模型。

## 验收结果

在开发期间选取三个此前未分析的上游仓库，版本见[输入](input/projects.json)。它们共用相近的 C 编解码接口风格。此轮为工程验收，未独立盲测，也未测量历史知识对照增益。

| 输入 | 报文 | 信号 | 主机通过 | 虚拟 CAN 通过 |
|---|---:|---:|---:|---:|
| [Virginia Motorsports 仪表](https://github.com/virginiamotorsports/dashboard-2025/tree/a073e3883051cdd852ab8527771993f1df3928f2) | 5 | 15 | 33 | 33 |
| [Tecnun-eRacing](https://github.com/Tecnun-eRacing/TeR_DATABASES/tree/ca603467d142d5d447cb5b2cc0b2595eba766c7f) AMS | 9 | 163 | 388 | 388 |
| 同仓 INVERTER | 30 | 86 | 300 | 300 |
| 同仓 BOOTER | 3 | 10 | 21 | 21 |
| [cantools 上游 vehicle 测试集](https://github.com/cantools/cantools/tree/e3c66da1ab30e37c4ccde1b50b9d114173969e07/tests/files) | 217 | 462 | 1,500 | 1,500 |
| 合计 | 264 | 736 | 2,242 | 2,242 |

表中只统计能构建的 5 份。另有 4 份被拒绝。Tecnun 的 ALL 和 CHARGER 有浮点信号，HVBMS 有零字节占位报文，TER 的第 149 行出现不支持的 @5 字节序。中文控制器遍历全部 7 份后报告 blocked，保留已通过的 3 份。仪表工程仅有一份 DBC，中文任务返回 verified_no_change。cantools 仓库包含大量互斥示例，只指定 vehicle.dbc，不代表整个仓库。各工程按原样编译编解码源文件，未运行整车固件。

## 判定和反例

- 仪表工程的 include/ecu_dash2.h 与 src/ecu_dash.c 文件名不同。程序按结构字段、函数类型和定义位置识别，自动生成 5 对调用。单元测试还用与 pack 和 unpack 命名无关的函数验证类型绑定。
- DBC 独立给出原始位位置和有符号范围。每个信号单独取边界，再组合多个信号。测试还检查每个报文的编码和解码短缓冲区，未单独计入表中。ARM 上使用同一 STM32F4 虚拟 MCU 的两个 CAN 控制器，经 Renode CANHub 发收。运行时间窗内未观察到唯一且计数正确的结束标记时不能通过。
- 在仪表副本中同时交换电压、转速的编码和解码字节。正反例适配器相同，主机与 MCU 均在第 2 个向量报告 Motor_Status 载荷错误。初次注入使用文件范围替换，影响到另一帧。归档的复跑将替换限定在电机状态函数内，两次均在首个错误处停止。
- 保持正常仪表 ELF 不变，去掉 CAN2 的连接，首帧报告 CAN timeout。该实验只改变仿真拓扑，主机结果沿用正常运行。虚拟链路没有测量电气特性或真实总线时序。
- 执行器 9b619f9 从 Git 导出后在新目录重跑，5 组正例的适配器、用例计划、ELF 与结果逐字节相同。7b18da8 增加中文调度与大小写扩展名兼容。批量调度和直接入口的对应结果一致。

[结果汇总](output/summary.json)和[证据包](output/evidence.zip)包含生成代码、用例、接口绑定、结果、控制器记录、仿真日志和项目回归。原始工程由复跑脚本检出，未分发第三方固件。日志中的原运行目录仅供追溯。

## 复跑

要求见[正式入口](../../README.md#虚拟-can-台架)。本次用 xPack Arm GNU 14.2.1 和 Renode 1.17.0。请在仓库根、已安装项目依赖的隔离环境运行，使用新的运行目录。首次需要网络，之后可复用固定源码。

~~~sh
D=$PWD/verification/experiments/2026-12-30_auto_bench
W=$PWD/verification/runs/bench-repeat
mkdir -p "$W/input" "$W/output"
export PYTHONPATH=.
python "$D/code/qualify.py" "$W/input" "$W/output/final"
python "$D/code/qualify.py" "$W/input" "$W/output/replay" > "$W/output/replay.log"
python -m codeagent develop "$W/input/dashboard" "$W/output/goal" '请验证 CAN 报文。'
python -m codeagent develop "$W/input/ter" "$W/output/batch" '检查 CAN 报文' || test "$?" = 1
python -m pytest -q -rs $(git ls-files '*test_*.py') > "$W/output/regression.log"
python "$D/code/collect.py" "$W/output" "$W/output/evidence"
~~~

[实验脚本](code/qualify.py)负责获取输入、调用正式入口和设置反例。[核对脚本](code/collect.py)检查两轮一致性、反例和控制器状态后生成证据包。正式功能不引用实验目录。
