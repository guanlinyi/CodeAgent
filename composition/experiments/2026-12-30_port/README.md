# 从 BTMS 移植温度采样组件到 VCU

主归属为组件复用，知识管理与验证共享本页证据。先冻结 18 项控制器并完成[独立出题测试](../../../integration/experiments/2026-12-30_blind75/examiner.md)。下面是后续开发验收，两个工程均有历史使用记录。没有测量历史知识相对无知识 AI 的净增益。

## 21/24 的三项新增依据

| 能力 | 正式入口与验收 | 仍需提供的条件 |
|---|---|---|
| 原子组件库 | catalog 提取函数、依赖和许可，源 C 与提取 C++ 的 65,536 条输出摘要相同。另有[不访问源工程的整数组件测试](../../tests/test_port.py) | 可信源码、入口、编译路径与许可 |
| 业务与硬件知识库 | catalog 保存并检索两个信号及一个组件。B 值从 3950 改至 3435 时拒绝选型，正常下限从 41 改至 42 时发现输入 41 状态不符，均无补丁 | 由 Codex 准备的信号清单、证据和电路假设 |
| 跨工程补丁 | port 选择组件、转换量程、写入临时副本、验证后输出补丁。目标 4,096 项通过，最大绝对温差 0.0122075 °C，限值 0.02 °C。原有油门回归 9/9 | 指明目标文件、API 和回归数量。本次仅新增接口 |

[报告](output/report.json)和[证据包](output/evidence.zip)含首次与干净目录复跑的补丁、报告、两次拒绝记录、目录查询、构建与测试日志。正式代码 127a976 从仓库根导出复跑，补丁与报告逐字节一致。CLI 调用期间没有使用外部模型。项目回归 96 项和 4 个子测试通过。

BTMS 的 PA3 采样值为 16 位。VCU 源码给出 PC2 通用输入和 ADC 通道，本次假定接入同型 3.3 V、10 kΩ 分压器与 B3950 热敏电阻。12 位计数按最近整数转换至 16 位，以双精度模型核对正常区间，故障区间检查状态和输出保持。未迁移滤波、连续十次故障确认或控制动作。未核实实物接线。

完整 VCU ARM 构建成功。目标文件有 SampleAuxTemperature，最终 ELF 因无调用方移除了它。另用 Renode 1.17.0 的 STM32F103 独立固件调用补丁函数，遍历 4,096 项并检查负数、超量程、空指针。仿真输入为数字计数，未运行整车闭环或实物台架。

## 复现

在仓库根使用项目 Python 环境、GCC/G++、libclang 和 Git。为每轮选择新的运行目录。主机验证只需要 libopeninv，完整构建还需要 libopencm3、Make 与 Arm GNU 工具链（实测 xPack 14.2.1）。

~~~sh
D=$PWD/composition/experiments/2026-12-30_port
P=$PWD/composition/runs/recheck
mkdir -p "$P/input" "$P/output"
B=$P/input/btms
V=$P/input/vcu
git clone https://github.com/TheModelStudent/btms-ecu.git "$B"
git -C "$B" checkout 03f9ee0b2529bc52127cd2da3f67958051c48c5b
git clone https://github.com/damienmaguire/Stm32-vcu.git "$V"
git -C "$V" checkout b061f840ea05aa3e6c761953e746dabed9d9a375
git -C "$V" submodule update --init libopeninv
python "$D/code/qualify.py" "$B" "$V" "$P/output/cases"
git -C "$V" submodule update --init libopencm3
git -C "$V" apply "$P/output/cases/vcu/delivery/change.patch"
make -C "$V" get-deps -j3
make -C "$V" directories
make -C "$V" images -j3
PYTHONPATH=. python "$D/code/bench.py" "$V" "$P/output/bench"
~~~

[复跑脚本](code/qualify.py)仅通过正式命令注册、查询、移植。每个反例使用独立数据库。ARM 验收由[专用脚本](code/bench.py)另行完成，未计为通用台架能力。
