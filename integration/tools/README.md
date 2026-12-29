# CodeAgent 工具注册与调用

从仓库根目录运行。决策由 Codex 会话承担，每次选择一个工具。integration/code/agent.md 说明会话格式。工具代码使用 Python 入口，原有 evolution/adapters 仍保留独立的受限 JS 适配器回放。

~~~sh
python -m integration.code.agent integration/runs/example start 登记 '{"repo":"/path/to/checkout","goal":"核对静态任务注册"}'
python -m integration.code.agent integration/runs/example tools 查看可用工具
~~~

|工具|适用场景|关键参数与输出|
|---|---|---|
|build-db|从明确列出源码的 STM32 CubeMX CMake 或 Make 工程提取静态候选|system 为主机 Clang 和目标标准库头目录列表。返回 db 路径或证据不足。只用唯一 CPU 和芯片组合，不能完整解释变量、条件、链接和多目标构建。|
|resume|新会话中执行可恢复提取，或在同一会话继续|可选 db、soft、hard、until。默认每阶段软超时 600 秒、硬超时 3600 秒。断点按 bind、scan、assemble 保存。软超时继续等待，硬超时终止进程组，再调用重跑未完成阶段。源码、提取代码、数据库或结果变化时拒绝复用。外部 SDK 内容变更应另开会话。|
|align-index|检查导出路径差异|传 gitnexus 目录或 archify 文件。至少两个不同文件支持相同映射才接受唯一后缀。对比更新 comparison.json，另存 path_map.json，不提升绑定等级。|
|rtos|已有提取结果时补充任务注册和阻塞点|生成 rtos.json、rtos.mmd 和 topology_extended.json。已有 graph 时保留基础边。支持直接函数名、部分强转及同文件 CMSIS v1 定义。条件编译只标记候选，不推定实际执行。|
|rtos-expand|复核 rtos 的结果|补充同一头文件内的单层任务封装与别名，过滤根 CMake 各目标共同明确关闭的简单条件，保留原始预测。结果见 resolved_tasks.json、topology_resolved.json 和 resolved_tasks.mmd。复杂宏和完整预处理仍需单独验证。|

正式发布由 evolution/code/promote.py 负责。新实现先写入待验证目录或隔离工作分支，完成测试与回归，再执行 python -m evolution.code.promote 合同文件 证据目录 。证据为每个项目下 output/eval.json。按合同拒绝缺项、降级与摘要不一致，运行两套测试后原子替换 active.json。版本文件保存验证记录；恢复旧版本需同时恢复对应代码和激活文件。仅接收可信本地生成的证据，验证器不负责证明提交者身份。

所有输出是静态分析候选，目标编译、固件和运行轨迹仍需独立验证。
