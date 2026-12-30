# 逆变器 CAN 接口独立盲测

**首轮检出 2/2，干净对照通过 1/1。** 两端判定一致。误报、漏报、拒绝、构建失败、超时均为 0。三次的适配器 SHA-256 相同。[执行日志](output/first.log)及[结果校验表](output/results.sha256)已保留。

| 工程 | 主机 | STM32F4 虚拟 CAN | 结论 |
|---|---|---|---|
| [A 原版](output/A.json) | 284/284 | 284/284 | 24 帧、108 信号全部覆盖 |
| [B 故障位错位](output/B.json) | 第 3 例 payload | 第 3 例 payload | 命中 RL_AMK_Actual_1 |
| [C 符号位丢失](output/C.json) | 第 233 例 field value | 第 233 例 field value | 命中 FR_AMK_Actual_2 |

每个故障样本在首个错误处停止。仅覆盖一个 cantools 风格工程的两处人工注入，无法外推自然缺陷检出率、实车可靠性或总体功能完成度。

## 选题与隔离

选择 [RIT Racing 方程式赛车 CAN 工程](https://github.com/RITRacingSoftware/Formula-Main-DBC/tree/aecc84a944984a1a110536ab7affc99651f08f60) 的 inverter_dbc.dbc。完整上游工程含两份 DBC，本轮只考逆变器。按 Git 全历史检索 RITRacingSoftware、Formula-Main-DBC、inverter_dbc 未见使用记录。无法排除模型曾接触公开资料。初筛检查了其他工程的静态文件，排除了 DBC 与编解码数量不一致、含多路复用等情况。未用控制器试跑候选项目。

独立命题者看过支持范围和报告格式，在同一工作区制作三份副本，按[预注册判分表](input/rubric.md)验收。[输入与脚本摘要](input/seal.sha256)于 UTC 03:02:07 固定，03:02:12 开始运行。冻结版 1c9cef7adb6c7d05063fa51aa7a1632daf284b30 每次只收到一个工程及 DBC 路径。答案隔离依赖任务分工和执行顺序，未使用独立操作系统。

[独立探针](code/probe.c)直接以 GCC 编译上游接口，检查左后故障位的完整编码与右前电机温度的负值解码。[结果](output/probe.txt)显示 B 把字节 1 从 0x02 变为 0x04，C 把原始值 −123 解成 32645。探针与控制器没有共用判定代码。

## 复现

在全新工作副本按验证目录准备 Python 依赖、Arm GCC 和 Renode，激活虚拟环境并将两个工具加入 PATH。在仓库根执行下列命令。首次运行日志须另存，避免覆盖留档。

```bash
E=integration/experiments/2026-12-30_blind958
R=integration/runs/blind958
mkdir -p "$R/engine"
git archive 1c9cef7adb6c7d05063fa51aa7a1632daf284b30 | tar -x -C "$R/engine"
bash "$E/code/prepare.sh"
bash "$E/code/test.sh"
```
