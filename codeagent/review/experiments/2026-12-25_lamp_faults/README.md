# 车灯缺陷注入与对照

[独立状态机](code/audit.py)检查 [16 个缺陷与 16 个等价变体](code/mutations.py)，按帧比对引脚、逻辑输出、左右状态及计数。用[组件实验](../../../composition/experiments/2026-12-28_lighting/)的同一上游源码与主机接口重建，无需复制固件。运行 `python -m codeagent lighting /path/to/turnlight --audit`。本次[复跑](output/review.json)检出 16 个，误报 0 个。测试已公开，未重演首次隔离出题与逐例修复。
