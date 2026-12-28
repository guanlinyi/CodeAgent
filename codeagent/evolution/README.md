# 改进分析规则

目标是修复可解释的分析失败，同时保护已正确的样本。运行 `python -m codeagent evolve`，再用 `python -m codeagent evolve verify`。训练从[六项目快照](regression/)选择规则，检查变异样本和旧工程，发布本地版本。分析命令自动读取当前版本。默认策略见 [default.json](config/default.json)。

`evolve feedback 文件.csv` 接受带表头的工程代号、相对路径、层名、train 或 gate。只接受固定语料内未标注的新样本，要求训练与验证同时改善。回退用 `evolve rollback 版本号`。这是受约束的规则学习，不能任意重写分析器。

进展与边界见[六工程实验](experiments/2026-12-25_six_projects/)和[模型生成适配器](adapters/)。
