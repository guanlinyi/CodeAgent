# 14/24 能力验收记录

在 validation/cross-ecu 的 7ff2857 上，四项能力已有可对新输入调用的命令。正式实现不读取实验路径。支持范围见[验证入口](../../README.md)和[知识入口](../../../evolution/README.md)。所有命令只适用于可信代码和隔离环境，测试工程、C++ 初始化片段及 Renode 脚本均会执行。

| 维度 | 已完成 | 剩余 | 本阶段证据及缺口 |
|---|---:|---:|---|
| 自主调度 | 1/3 · 33.3% | 66.7% | 仍需外部选择任务与重试策略 |
| 代码理解 | 3/3 · 100% | 0% | 新增 ARM 直接调用动态核验。范围限支持的固件和调用类型 |
| 代码审核 | 2/3 · 66.7% | 33.3% | 注入与修复仍需外部参与 |
| 组件复用与开发 | 1/3 · 33.3% | 66.7% | 组件编排与跨工程补丁尚未通用 |
| 测试与验证 | 2/3 · 66.7% | 33.3% | 新增主机执行与约束生成。自动台架执行尚缺 |
| 知识管理 | 3/5 · 60% | 40% | 新增跨工程读写和追溯。组件库及完整业务、硬件知识库尚缺 |
| 自我进化 | 2/4 · 50% | 50% | 新规则提取、适配和发布需要外部判断 |
| **总计** | **14/24 · 58.3%** | **41.7%** | 上阶段 10/24，新增 4 项，精确增量 16.67 个百分点 |

## 验收结果

1. **host** 自行识别同名 CMake 主机预设和 Makefile 测试目标，在临时副本重建。BTMS 首次因未装 pytest 出现 [469 通过、1 跳过](output_json/skipped.json)，命令拒绝放行。外部 Codex 补齐依赖后 [470/470](output_json/btms.json)，事先声明的两个禁用展示项单列。[原始 JUnit](output/host.xml) 可复核。另一种构建系统的 [VCU 9/9](output_json/vcu.json) 有[逐项输出](output/vcu.log)。
2. **topology** 对新构建的 Cortex-M7 app_a.elf 从符号和 Thumb BL 指令枚举直接调用点，进入被调函数时用 LR 对应指令的下一地址核验。0.5 秒内 [14 条边有动态证据](output_json/topology.json)，包括传感器 49 次、控制计算 4 次、PWM 8 次。[事件流](output/links.txt)记录入口与 LR。加入 control_task→log_printf 后[验收失败](output_json/negative.json)，两者均有入口记录但没有该调用。独立 [Cortex-M4 小固件](output_json/fixture.json)确认两条边各两次，未把静态候选 reset→fallback 计入。Renode 有外设未建模和中断优先级警告。未验证全部调度时序、虚拟整车、模拟电路或实体台架。
3. **knowledge** 从两个工程导入三条[来源明确的经验](input/lessons.json)。重复写入返回相同 ID，按 ID 导出证据与原文件逐字节一致。按标签跨工程检索并排除同工程记录。历史依据为先前冻结表及矩阵。原本地 4a26ad3 仍不可用。
4. **cases** 外部 Codex 提供[传感器约束](input/btms.json)、[温度降额约束](input/vcu.json)，包括函数名、标定、预期分段、工程依赖、必要参数桩。CodeAgent 用 libclang 解析头文件、绑定参数、生成指针和引用适配代码、检索策略、生成测试并逐例独立执行。正式代码不含这两个项目的函数名。使用第三个临时接口的[自动化测试](../../tests/test_capabilities.py)还验证了新输入和重载拒绝。

| 目标 | 无经验原版 | 有经验原版 | 无经验变体检出 | 有经验变体检出 |
|---|---:|---:|---:|---:|
| BTMS 冷却液 ADC | 4/4 | 8/8 | 0/1 | 1/1，654 计数 |
| VCU 温度降额 | 4/4 | 35/35 | 0/1 | 1/1，81 度、4 个已有标志组合 |

[逐项结果](output_json/matrix.json)两次生成逐字节一致。对每个模式，原版与变体生成的驱动也逐字节相同。变体是已知回归和人为构造的边界反例，用于核验机制。场景数不同，不能据此估算 AI 的净增益。上一轮[独立 AI 盲测](../2026-12-30_transfer/)单独计分。本轮未重新开展盲测。

## 从仓库根目录复跑

使用 Linux、GNU Make、GCC/G++、CMake、Ninja、Python 3.12、仓库 requirements.txt、pytest 和 cryptography。ARM 部分另需 PATH 中的 arm-none-eabi-gcc（本次 xPack 14.2.1）和 Renode 1.17.0，HOME 可写。首次拉取项目、GoogleTest 和仿真依赖需要网络。选择全新运行目录。

```bash
set -eu
E=verification/experiments/2026-12-30_capabilities
T=verification/experiments/2026-12-30_transfer
R="$PWD/verification/runs/qualification"
mkdir -p "$R/input" "$R/output"
B="$R/input/btms"
V="$PWD/$T/input/ecu"
O="$R/output"
bash "$T/code/setup.sh"
git clone https://github.com/TheModelStudent/btms-ecu.git "$B"
git -C "$B" checkout --detach 03f9ee0b2529bc52127cd2da3f67958051c48c5b
git -C "$B" submodule update --init --depth=1 --jobs=3 third_party external/canforge
python -m codeagent host "$B" "$O/btms" --expected 470 --disabled ClosedLoop.PrintDrive --disabled ClosedLoop.PrintColdStart
python -m codeagent host "$V" "$O/vcu" --expected 9
python "$E/code/replay.py" "$B" "$V" > "$O/matrix.json"
cmp "$E/output_json/matrix.json" "$O/matrix.json"
(cd "$B" && cmake --preset fw-release -DPython3_EXECUTABLE="$(which python)" && cmake --build --preset fw-release -j3)
python -m codeagent topology "$B/build/fw-release/app_a.elf" "$B/sim/renode/btms_ci.resc" "$O/trace" sensor_task:sensors_task_step control_task:control_step control_task:pwm_set_permille
bash "$E/code/fixture.sh" "$O/arm"
python -m pytest -q $(git ls-files '*test_*.py')
```

追加 control_task:log_printf 并换新输出目录复现反例。检查 missing 仅含该边，避免将启动失败当作反例。固件构建标识、XML 时间和路径可能变化。[仓库回归结果](output/tests.log)包含现有测试及新增九项。

另从 7ff2857 的 git archive 干净导出目录复核。仓库测试再次通过，VCU 主机摘要、VCU 生成的适配器源码和 BTMS 动态拓扑 JSON 分别与原工作目录逐字节一致。
