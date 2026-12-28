# S32K144 IAR 工程恢复

用[分析器](../../code/run.py)读取[车灯实验的同一上游版本](../../../composition/experiments/2026-12-28_lighting/)，从 IAR Debug 和配置识别 19 条调度候选。73 个单元中 72 个有错误诊断，缺失编译依赖限制了严格绑定。[图表](output/report.md)与[摘要](output/summary.json)用于复核，不代表板端执行。
