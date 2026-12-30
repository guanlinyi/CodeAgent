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
