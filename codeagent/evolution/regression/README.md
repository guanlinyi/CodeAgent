# 固定回归数据

六个工程分别为 rb（S32K344 RBCM）、arc（arccore rte_simple）、t3（S32K144 TurnLight）、t4（S32K1xx Autosar）、A（AURIX TC297 EngineControl）和 B（TC387 HighTec）。压缩 JSON 保存语法、调用、配置与构建观测，移除了原始 Clang 报错文本。人工与历史复核标签独立保存。layout.json 恢复原验收程序的路径，fixtures.sha256 校验当前快照。由 `python -m codeagent evolve` 和 `evolve verify` 读取，固定集与新源码分析独立。
