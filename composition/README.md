# 检索和组合组件

[检索器](code/components.py)从分析结果导出带签名和来源的函数候选。运行 `python -m codeagent find 图文件 查询词`。严格边用于排列依赖，出现循环时不提供线性顺序。静态函数尚未验证硬件副作用与独立运行条件。

[车灯实验](experiments/2026-12-28_lighting/)实现了具体接口的提取、探针、说明书、编排和主机验证。用 `python -m codeagent find composition/experiments/2026-12-28_lighting/output_json/graph.json half:200 --period 10` 查询能力。更换业务仍需提供接口契约并验证。

[整数纯函数编排器](code/pipeline.py)按签名搜索和试验两到三段组合。运行方式和输入限制见 [develop](../integration/code/develop.md)。

[跨工程移植](experiments/2026-12-30_port/)用 `python -m codeagent port DB REPO REQUEST OUTPUT` 匹配[知识库](../evolution/)中的其他工程组件。支持受限无状态 C 整数分段函数和 NTC 采样函数，目标为已有 C++ 头文件与实现文件。请求给出目标信号、路径、API 名、包含目录和主机回归数量。候选不唯一时停止，可指定 component_id。只对可信工程执行，输出目录须在目标外且未创建。验证通过后交付 change.patch，由调用方决定运行时接线。
