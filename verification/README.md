# 虚拟验证

目标是让 CodeAgent 对新编译的固件给出可核对的运行证据，明确哪些任务执行过、哪些场景通过、哪些仍缺条件。验收报告需覆盖配置指定的全部测试，缺报、重复、跳过和失败都须拦截。目录按角色分为通用报告与任务跟踪工具、BTMS 环境和[实验记录](experiments/2026-12-29_btms/)。

[BTMS 盲修与测试迁移](experiments/2026-12-29_blind/)记录独立出题、修复前后对照、单缺陷检出和新变体验收，含完整复现入口。

[STM32 VCU 跨工程预实验](experiments/2026-12-30_transfer/)比较上游主机套件、无历史独立 AI 与附带 BTMS 缺陷表的 AI，分别检出 1、10、12 个变体，共 12 个。

## 运行固定案例

使用一次性的 Ubuntu 24.04 x86-64 虚拟机，参考[流水线](../.github/workflows/btms.yml)安装依赖并创建独占的 vcan0。需要允许加载 vcan 的内核，Docker 单独添加 NET_ADMIN 无法补齐宿主内核缺少的 CAN 协议。仅在隔离环境里运行受信任的工程和 Renode 脚本，不连接真实 CAN。首次执行从 CodeAgent 根目录运行以下命令。

~~~bash
bash verification/btms/run.sh
~~~

入口锁定了 [BTMS-ECU](https://github.com/TheModelStudent/btms-ecu/tree/03f9ee0b2529bc52127cd2da3f67958051c48c5b) 的主提交和五个子模块，校验 Renode 1.17.0 的 SHA-256。系统软件包、Python 传递依赖尚未完全锁定。编译使用上游测试密钥，只适用于模拟环境。采用全长场景，S01 包括 160 秒稳定阶段和 300 秒行驶。各阶段都设置了测试时限。

脚本使用 verification/runs/btms/input 存放隔离工作副本及工具，output 存放导出的报告和摘要。上游 CMake 与测试在副本内生成中间文件。已有运行目录时入口拒绝复用，请在新工作区运行。没有 vcan0 时仍可执行主机及 Renode 测试，整体验收返回非零。流水线只上传报告和版本信息。

## 两个 CodeAgent 接口

| 接口 | 输入 | 输出与判定 |
|---|---|---|
| `python -m codeagent verify 报告目录` | host、renode、vehicle、scenarios 四份 XML，可用 `--profile 路径` 指定其他[验收清单](btms/suites.json) | JSON 记录报告摘要、通过数、禁用项和失败项。退出 0 仅表示这批报告满足清单。流水线另行检查构建、运行和退出状态 |
| `python -m codeagent trace 源码目录 分析目录 ELF 平台脚本 新输出目录` | analyze --elf 生成的 output_json、同一 ARM ELF、受信任的 Renode 脚本 | 生成 rtos.mmd、trace.json、hits.txt 及执行日志。核对 ELF 摘要后观测 0.5 秒虚拟时间，有唯一符号的候选任务必须全部命中。无符号和动态入口另列 |

trace 需要安装根目录 Python 依赖并将 Renode 加入 PATH。脚本须读取 $elf、提供 cpu 且在加载后停机，路径只支持字母、数字、下划线及常见的点、斜杠、加减号。进入一次任务函数不能证明周期抖动、最坏执行时间或所有分支覆盖。脚本与镜像的正确匹配仍需复核。验证命令为 `python -m unittest discover -s verification/tests`。

## 适用范围

BTMS 是独立汽车电池热管理 ECU。Renode 执行 ARM 固件，AVRCore 执行传感器节点，CANForge 提供车辆控制器和诊断工具，Python 计算电池与冷却液温度。物理模型消费 CAN 上报的占空比，不能代替功率驱动、执行器故障反馈、硬件时序和实车验证。新增平台需另行准备芯片外设模型、总线、输入激励及独立验收条件。

## 主机、业务约束与动态调用

[跨工程验收和复跑步骤](experiments/2026-12-30_capabilities/)列出输入、验收数字和失败样本。正式命令不依赖这些实验数据。使用可信的源码、配置和平台脚本，在隔离的 Linux 环境运行。输出目录必须是新路径。

- `python -m codeagent host REPO OUT --expected N` 在 REPO 以外的 OUT 建立临时副本，自动识别唯一可用目标。支持 configure/build/test 同名且名称含 host 和 test 的 CMake 预设，或 test、tests 下声明 BINARY 的 Makefile。前者验证 JUnit，允许多次传入 --disabled 指定已知禁用项。后者要求每条 Test NAME passed. 和末尾 All tests passed，重复名称或数量不符失败。副本不含 .git、build、*.o、*.a、.venv，项目须能在该条件下重建。命令写出日志及 summary.json，构建或进程异常直接失败。
- `python -m codeagent cases REPO CONTRACT OUT [--database DB]` 运行单变量数值分段约束。参见 [C 指针](experiments/2026-12-30_capabilities/input/btms.json) 和 [C++ 静态方法](experiments/2026-12-30_capabilities/input/vcu.json)。提供 project、tags、源文件、头文件和函数名，arguments 以形参名映射数字或唯一的 $x，observe 选 $return 或输出形参。头文件须可由 libclang 按 C++17 解析。C 入口需声明 C 链接。重载或形参不匹配会中止。range 指输入上下限，cuts 升序，inclusive 为真表示等号归入更高一段，levels 依次声明每段期望值。tolerance 默认为零。preamble、setup、flags.read 都是会编译执行的可信 C++。每个场景在新进程执行。数据库模式自动排除同项目记录，无适用知识即停止。输出 cases.cpp 和含来源摘要、知识 ID、逐项判定的 summary.json。
- `python -m codeagent topology ELF PLATFORM OUT caller:callee ...` 根据指定调用方自动枚举唯一可定位的 Thumb BL 直接调用，在被调函数入口记录 LR，匹配返回地址与目标。提供含符号的 ARM 可执行文件和如 trace 所述载入 $elf 的 Renode 脚本。输出 topology.json、links.txt 和监视器脚本与日志。任一要求的边未观察到即失败。观察窗 0.5 秒，不推断间接调用、内联、尾调用、时限或未触发分支。原 trace 保留注册任务入口核对。

## 虚拟 CAN 台架

运行 `python -m codeagent bench REPO OUT` 检查唯一 DBC。多份时用 --dbc 指定工程相对路径，或用[中文任务](../integration/code/develop.md#验证-can-报文)批量验收。只对可信源码执行，OUT 为工程外新目录，使用无空格的简单路径。需要项目 Python 依赖、GCC、arm-none-eabi-gcc 及 newlib、Renode。首次加载 STM32F4 平台可能下载 SVD。

- [解析和期望值计算](code/dbc.py)支持 1 至 8 字节经典 CAN、标准与扩展 ID、Intel 与 Motorola 整数信号及单层复用。检查原始位布局，未验证缩放、物理范围、CRC 算法或报文周期。拒绝浮点、嵌套复用和重叠字段。
- [接口发现](code/codecs.py)寻找 cantools 风格的 FRAME_ID、LENGTH、IS_EXTENDED 与结构声明，优先报文集合大小相同的候选。用 libclang 检查每个字段和本地 C 实现中成对的函数类型。要求同一翻译单元中有完整实现，直接包含头文件。名称或签名有歧义时停止。
- [适配器与执行器](code/bench.py)生成 adapter.c 与 plan.json，先跑主机，再用 [STM32F4 驱动](code/bus.c)执行 CAN1 发、CAN2 收。检查短缓冲区返回值、载荷、标识符、长度和解码字段。summary.json 记录输入摘要、用例数和首个失败场景，trace.resc 和 trace.log 保留台架配置与执行证据。两个目标都必须返回完整用例数，仿真窗口为 0.5 秒。

[多工程验收、断线反例和未支持样本](experiments/2026-12-30_auto_bench/)。

bench 与 develop 自动读取[本地 CAN 测试策略](../evolution/#can-测试自主学习)。批量任务启动时固定策略版本。未启用学习版本时沿用原始边界测试。发布后 summary.json 的 policy 字段标明启用的版本，plan.json 可查具体增量。
