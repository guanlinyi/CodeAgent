# 理解代码和调度

验收关注函数定位、调用来源和不确定性。运行 `python -m codeagent analyze 工程目录`。当前支持 C。编译数据库、IAR Debug、全仓头文件回退依次选用。多个构建配置请显式给出 --db。每个源文件仅保留一个配置，不能替代厂商构建。

[入口](code/run.py)调度 Tree-sitter、Clang、ARXML、OIL、任务宏和 ELF 解析。[图生成器](code/graph.py)合并规则和静态证据。report.md 展示跨层调用与前 120 条调度和调用关系。output_json 中的 sites.json 保留逐调用点等级，clang.json 保留宏、USR 与诊断，topology.json 为完整候选。按名称聚合的图可能合并同名节点。--investigate 仅尝试唯一的头文件大小写映射，在临时副本复查诊断和严格绑定变化，绝不改源仓。

可用 --gitnexus 指向 functions.json、calls.json 所在目录。已有 GitNexus 1.6.12 索引时，使用 Node 24 与 @ladybugdb/core 0.18.3 执行 `node understanding/code/export_gitnexus.cjs 工程目录 导出目录`。--archify 接收 cpp-source-direct-v1 的 raw-facts.json。只比较同范围、同路径的直接调用，外部索引不提升等级。

实验记录见 [arccore](experiments/2026-12-28_arccore/)、[S32K144](experiments/2026-12-28_s32/) 和 [TC387](experiments/2026-12-28_tc/)。进一步核对[二进制与运行证据](evidence/)。

[按目标恢复编译环境与核验 ELF](build/README.md) · [八工程回归与第九工程盲测](experiments/2026-12-29_build/output/report.md)

[原生 GCC 语义与多证据函数绑定](binding/README.md) · [九工程固定集评测](experiments/2026-12-29_native/README.md)
