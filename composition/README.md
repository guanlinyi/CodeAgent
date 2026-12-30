# 检索和组合组件

[检索器](code/components.py)从分析结果导出带签名和来源的函数候选。运行 `python -m codeagent find 图文件 查询词`。严格边用于排列依赖，出现循环时不提供线性顺序。静态函数尚未验证硬件副作用与独立运行条件。

[车灯实验](experiments/2026-12-28_lighting/)实现了具体接口的提取、探针、说明书、编排和主机验证。用 `python -m codeagent find composition/experiments/2026-12-28_lighting/output_json/graph.json half:200 --period 10` 查询能力。更换业务仍需提供接口契约并验证。

[整数纯函数编排器](code/pipeline.py)按签名搜索和试验两到三段组合。运行方式和输入限制见 [develop](../integration/code/develop.md)。
