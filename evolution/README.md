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

## CAN 测试自主学习

运行 `python -m codeagent learn-can TRAIN GATE OUT --history OLD DBC`。只在隔离环境里使用可信源码。TRAIN 和 GATE 是不同的工程目录，每个目录默认仅一份 DBC，可分别用 --dbc 和 --gate-dbc 选择。每个 --history 指定一个回归工程及工程内的 DBC 路径，发布至少需要一份，可重复。OUT 必须是所有输入工程以外的新目录。编译与 Renode 依赖同[虚拟台架](../verification/#虚拟-can-台架)。

[学习器](code/learn_can.py)逐帧观察现有向量产生的位序列，寻找同字段内从未取过不同值的位对。它将位位置作为顶点，把无法区分的位对连边，反复按相邻顶点的分组情况产生新的整数输入。新规则只包含一组掩码。测试生成器按字段宽度截取掩码、处理补码和复用分支，保留已有向量。没有新缺口时返回 unchanged，未启动新一轮台架验收。

候选生成完毕后固定摘要。训练与验收工程分别在临时副本内交换一对编码输出位，原版必须漏报，新版必须在正确报文上检出。两个版本均须通过正常程序，候选还要保留原有测试并通过全部指定历史套件。各项行为检查都跑主机与虚拟 CAN。不会把未提供的项目当作已回归。判定或构建失败时保持旧版本，见 OUT/release.json 和各子目录的 summary.json。

[本地版本库](code/can_policy.py)默认位于 evolution/registry/can.db，可在启动命令前设置 CODEAGENT_CAN_REGISTRY 为独立数据库绝对路径。learn-can 成功后用 SQLite 事务更新当前版本，若父版本已变化，放弃本轮发布。bench 与 develop 自动加载当前版本。运行 `python -m codeagent rollback-can` 回退一级。只能在可信本机使用，摘要校验无法抵御恶意改写整个数据库。发布不上传代码，不烧录设备。

[冻结盲测与两轮实测](experiments/2026-12-30_growth/)列出新规则、留出工程、反例和回退记录。学习范围限定于现有解析器能够描述的整数信号，测试生成器不会自行修改解析器。
