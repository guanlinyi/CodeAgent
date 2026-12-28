# TC387 多核调度

用[分析器](../../code/run.py)扫描 Tc387_Hightec。缺编译数据库，扫描 286 个单元，构建列表选出 282 个。识别出四核事件。Core0 名称包含 10ms，但启动实参为 2 ms。277 个单元有诊断，7 个 L4 来自全量调用点，与[固定 9 个目标](../../evidence/output/levels.json)的分母不同。[图表](output/report.md)和[摘要](output/summary.json)保留本次观测。
