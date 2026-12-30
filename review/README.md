# 审核行为与风险

运行 `python -m codeagent review 工程目录 --requirements 需求文件`。复用[代码理解](../understanding/)生成 gaps.json 和 review-input.json。默认取三个片段，--limit 调整。安装 llama-cpp-python 后可用 --model 指定本地 GGUF，产生 hypotheses.json。代码和需求仅作为模型输入，模型输出未经验证。

以实际测试决定是否接受修改。当前有[水泵边界反例](experiments/2026-12-28_pump/)和[车灯故障对照](experiments/2026-12-25_lamp_faults/)。通用审核器不会自动执行未知仓库的构建脚本或模型生成的补丁。

[局部编辑器](code/edits.py)提供边界及位标志修复候选。通过 [develop](../integration/code/develop.md) 在可信工程副本中测试和回归，结果仅交付补丁。
