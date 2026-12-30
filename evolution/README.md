# 改进分析规则

目标是修复可解释的分析失败，同时保护已正确的样本。运行 `python -m codeagent evolve`，再用 `python -m codeagent evolve verify`。训练从[六项目快照](regression/)选择规则，检查变异样本和旧工程，发布本地版本。分析命令自动读取当前版本。默认策略见 [default.json](config/default.json)。

[补充测试筛选器](code/regressions.py)使用成对的 GoogleTest 报告选择有新增检出的用例，用独立样本评估能否迁移。命令见 `python -m evolution.code.regressions --help`，实测与限制见 [BTMS 盲修实验](../verification/experiments/2026-12-29_blind/)。

`evolve feedback 文件.csv` 接受带表头的工程代号、相对路径、层名、train 或 gate。只接受固定语料内未标注的新样本，要求训练与验证同时改善。回退用 `evolve rollback 版本号`。这是受约束的规则学习，不能任意重写分析器。

进展与边界见[六工程实验](experiments/2026-12-25_six_projects/)和[模型生成适配器](adapters/)。

[工具注册与版本管理](code/promote.py)配合[工具目录](../integration/tools/README.md)使用。[适配器实验](experiments/2026-12-29_adapters/input/protocol.md)和[任务宏复核](experiments/2026-12-29_task_macros/code/recheck.py)记录规则验证过程。复跑需恢复实验输入工程，仓库只提供脚本和精简证据。

## 跨工程知识与证据

[验收记录](../verification/experiments/2026-12-30_capabilities/) · [清单样例](../verification/experiments/2026-12-30_capabilities/input/lessons.json)

```bash
python -m codeagent knowledge DB --ingest MANIFEST
python -m codeagent knowledge DB --tags thermal diagnostics --exclude Stm32-vcu
python -m codeagent knowledge DB --id ID --export NEW_FILE
```

DB 为本地 SQLite 文件。导入 JSON 数组，每条记录包含来源工程 project、证据版本 revision、相对清单的文件 source、该文件的 sha256、经验 lesson、标签 tags 和策略 strategy。可信清单可以引用本地文件，导入时会把原始证据一起存入数据库。版本由清单声明，摘要用于校验内容，不认证来源。整批导入失败回滚，同一记录重复写入去重，内容变化产生新 ID。查询按命中标签数降序返回，使用 ID 可导出原证据，导出目标须不存在。读取时复核记录和证据摘要。

[业务测试生成器](../verification/)按标签选择策略。boundary 在阈值两侧增加 step 距离的样本，默认 1。preserve 根据 flags.seeds 预置已有标志，检查各段 flags.set 与种子的按位或。策略由清单指定，未实现自动从自然语言经验推导业务规则。

## 业务、硬件与原子组件

用 `python -m codeagent catalog DB --repo REPO --index MANIFEST` 从可信项目入库，用 `python -m codeagent catalog DB --find temperature ntc` 对记录字段做忽略大小写的多词交集查询。见[来源与仿真清单](../composition/experiments/2026-12-30_port/input/)和[整数契约测试](../composition/tests/test_port.py)。

[本地 SQLite 库](code/assets.py)按内容摘要保存信号和带来源许可的组件。清单提供版本、业务含义、边界、状态码和硬件参数。入库时检查证据片段唯一性，记录行号和文件摘要，同版本拒绝信号、引脚或通道冲突。版本标签由调用方提供，文本命中无法证明全部参数或实物接线。只有结构化字段参与判定，自由文本仅供检索。入库调用 composition 提取并验证函数，移植时从库中读取完整组件，复查目标证据。仅在可信源码、清单和本地库上运行，会编译执行项目代码。

[从陌生接口生成测试适配器](../verification/experiments/2026-12-30_auto_bench/)由 verification 实现，供 develop 和 bench 调用。生成范围限定在工程 DBC 与受支持的 C 编解码接口，尚不能自主扩展解析器并发布新规则。
