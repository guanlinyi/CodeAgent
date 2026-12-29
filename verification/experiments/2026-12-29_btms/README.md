# 电池热管理 ECU 的虚拟验证

主归属为[虚拟验证](../../)，代码理解复用本实验的编译数据库、发布固件和任务执行记录。目标是核对同一个版本在主机、虚拟 STM32 和虚拟整车上的行为，验证测试能否识别时序错误。

[固定源码](https://github.com/TheModelStudent/btms-ecu/tree/03f9ee0b2529bc52127cd2da3f67958051c48c5b) · [本地实测摘要](output/local-evidence.json) · [独立分支 CI](https://github.com/guanlinyi/CodeAgent/actions/runs/52478306414)

## 整体验收

CodeAgent 独立分支的 [GitHub Actions 日志](https://github.com/guanlinyi/CodeAgent/actions/runs/52478306414/job/162346348737)显示，从检出、下载依赖到验收和上传报告共用时 27 分 22 秒。运行提交 fa567bb，Ubuntu 24.04，原生 Linux vcan0。查看[从日志提取的统计和八个场景记录](output/ci.json)。下面四组在同一次运行完成，合计 563 项，零失败，零运行时跳过。主机另有两个预先禁用的展示用例。

| 验收组 | 通过 | 验证对象 |
|---|---:|---|
| 主机 | 470/470 | 控制算法、状态机、诊断和存储等 |
| Renode | 38/38 | 执行面向 STM32H743 的 ARM 固件 |
| 虚拟整车测试 | 47/47 | 虚拟 CAN、传感器节点、控制器与诊断交互，耗时 692.81 秒 |
| 全长场景 | 8/8 | 运行中的热模型与多节点系统，耗时 696.29 秒 |

虚拟整车组日志出现 8 deselected 是预期的分组行为，随后单独执行的八个场景逐一显示 PASSED。分别为 S01 行驶控温、S02 传感器故障、S03 通信中断、S04 过温保护与恢复、S05 行驶中升级限制、S06 异常镜像回退、S07 断电存储和 S08 总线负载。test_update_ok 与 test_update_and_back 中出现传输块未应答后重发的警告，重传成功。单次通过不足以判定通信稳定性。

上述统计仅代表固定工程。该次 CI 没有人工中途操作，前期由 Codex 选定工程、配置工具和验收规则，用户授权在独立分支运行。以下任务跟踪和反例在本地另外完成，不重复计入 563 项。

## 本地验证

Linux 本地内核缺少 AF_CAN，容器也无法提供。使用 Arm GCC 14.2.1 和 Renode 1.17.0，构建 release、next 和 hang 三种镜像，以及传感器节点、CANForge 和 AVRCore。上游自带开发密钥只供模拟测试。

| 检查 | 结果 | 证据范围 |
|---|---|---|
| CTest | 470/470 | 上游注册 472 项，另有两个默认禁用的打印用例 PrintDrive 和 PrintColdStart，未计为通过 |
| Renode | 38/38 | 九套 Robot 测试，包括启动、看门狗、升级回退、CAN、ADC、PWM 和故障存储 |
| FreeRTOS 应用任务 | 发布 ELF 中可定位的 9/9 进入过 | 启动后 0.5 秒的虚拟 CPU 函数入口记录 |
| 反向验证 | 通过 → 失败 → 通过 | 缺失电芯数据时进入 SAFE 的时间，单位毫秒，依次为 3102.27、3602.26、3102.27 |

[隔离实验](code/negative.py)单独编译 mode.c，将 INIT 超时从 3000 改为 3500 毫秒，重新链接临时 ELF。原始 ELF、上游工作树及验收脚本保持不变。三个运行都使用同一条 [Robot 断言](https://github.com/TheModelStudent/btms-ecu/blob/03f9ee0b2529bc52127cd2da3f67958051c48c5b/tests/renode/control.robot)，允许窗口为 2990 至 3110 毫秒。时序错误被该断言捕获。最后一次重新加载了原始 ELF。这是刻意设计的单个反例，不能推算未知缺陷检出率或自动修复率。

## 代码架构与运行证据

下面按源码目录和职责整理，实线为源码依赖。该项目没有 AUTOSAR 配置。

~~~mermaid
flowchart TD
  A["app<br/>任务、模式切换、温度控制"]
  B["services<br/>信号、诊断、故障和存储"]
  F["third_party / FreeRTOS<br/>任务、通知和队列"]
  D["drivers<br/>ADC、PWM、FDCAN、Flash"]
  H["board<br/>启动、时钟与复位"]
  L["bootloader<br/>校验、选槽与回退"]
  A --> F
  A --> B
  A --> D
  A --> H
  L --> B
  L --> D
  L --> H
~~~

工具选择 app_a 与其 FreeRTOS 编译单元，避免混入另一个槽和故障固件。40 个单元经 Clang 分析无错误诊断，语法扫描另有 7 处解析错误。2315 个语法调用点中 666 个达到 L4（28.8%）。用 ELF 直接跳转和调试行号复核，按调用方、目标和源文件行去重，得到 255 项匹配。其余调用可能涉及内联、宏或间接分派，未独立标注全量真值，不能据此计算准确率。工具给出的 MCAL、ECUAL 等为启发式分类，不代表厂商分层。

~~~mermaid
flowchart LR
  V[VCU 指令] --> CAN[虚拟 CAN]
  C[电芯节点] --> CAN
  CAN --> RX[can_rx_task]
  P[热模型] -->|电芯温度| C
  P -->|冷却液电压| S[sensor_task]
  RX --> I[共享信号快照]
  S --> I
  I --> T[control_task]
  T --> X[control_step]
  X --> M[mode_step]
  X --> H[thermal_compute]
  T -->|水泵与风扇| D[PWM 寄存器]
  T --> O[状态信号]
  O --> TX[can_tx_task]
  TX -->|0x300| CAN
  CAN -->|上报占空比| P
  style S fill:#c9f1df
  style RX fill:#c9f1df
  style T fill:#c9f1df
  style X fill:#c9f1df
  style TX fill:#c9f1df
~~~

绿色表示在独立启动观测中命中过的函数入口。连线由代码和仿真接口整理，未逐条记录运行时调用栈。输入来自[任务代码](https://github.com/TheModelStudent/btms-ecu/blob/03f9ee0b2529bc52127cd2da3f67958051c48c5b/app/tasks.c)和[控制计算](https://github.com/TheModelStudent/btms-ecu/blob/03f9ee0b2529bc52127cd2da3f67958051c48c5b/app/control.c)。观测期内 sensors_task_step 进入 49 次，control_step 进入 4 次。该窗口不能用于证明硬实时性。

原始静态调度分析未识别本项目的 FreeRTOS 调度。接入已有注册解析器后发现 10 个可解析的任务注册候选。selftest_task 只在条件编译的自测模式下存在，发布 ELF 中没有它。其余 9 个均观测到运行。内核另有两个经 pxIdleTaskFunction 间接注册的候选尚未解析，未计入 9 个应用任务。

## 复核步骤

先按[环境说明](../../)构建。在根目录激活 CodeAgent 的 Python 环境，装好 requirements.txt，确保交叉工具链、Renode 和 renode-test 可执行。每次使用新的输出目录和任务名。

~~~bash
E=verification/experiments/2026-12-29_btms
S=$PWD/verification/runs/btms/input/btms
O=$PWD/verification/runs/btms/output
D=understanding/runs/btms_slot_a/output_json
python "$E/code/scope.py" "$S" "$O/app.json"
python -m codeagent analyze "$S" --db "$O/app.json" --elf "$S/build/fw-release/app_a.elf" -o btms_slot_a
python -m codeagent trace "$S" "$D" "$S/build/fw-release/app_a.elf" "$S/sim/renode/btms_ci.resc" "$O/check"
python "$E/code/negative.py" "$S" "$O/negative"
mkdir "$O/recheck"
(cd "$O/recheck" && renode-test -f 'Goes To Safe Mode After Three Seconds Without Cell Data' "$S/tests/renode/control.robot")
PYTHONPATH=. python "$E/code/evidence.py" "$D" "$O"
~~~

环境差异会影响时延及固件哈希。脚本仅针对固定上游布局。验证过程中修正了编译参数中 -iquote 和 ARM 浮点选项的丢失，以及 Renode 钩子没有输出记录的问题。最终通过独立文件收集函数命中，空记录不得算通过。
