# 改进分析规则

目标是修复可解释的分析失败，同时保护已正确的样本。运行 `python -m codeagent evolve`，再用 `python -m codeagent evolve verify`。训练从[六项目快照](regression/)选择规则，检查变异样本和旧工程，发布本地版本。分析命令自动读取当前版本。默认策略见 [default.json](config/default.json)。

[补充测试筛选器](code/regressions.py)使用成对的 GoogleTest 报告选择有新增检出的用例，用独立样本评估能否迁移。命令见 `python -m evolution.code.regressions --help`，实测与限制见 [BTMS 盲修实验](../verification/experiments/2026-12-29_blind/)。

`evolve feedback 文件.csv` 接受带表头的工程代号、相对路径、层名、train 或 gate。只接受固定语料内未标注的新样本，要求训练与验证同时改善。回退用 `evolve rollback 版本号`。这是受约束的规则学习，不能任意重写分析器。

进展与边界见[六工程实验](experiments/2026-12-25_six_projects/)和[模型生成适配器](adapters/)。

[工具注册与版本管理](code/promote.py)配合[工具目录](../integration/tools/README.md)使用。[适配器实验](experiments/2026-12-29_adapters/input/protocol.md)和[任务宏复核](experiments/2026-12-29_task_macros/code/recheck.py)记录规则验证过程。复跑需恢复实验输入工程，仓库只提供脚本和精简证据。
