# 水泵阈值审核

验证审核器是否能脱离车灯代码。输入是[水位要求](input/requirement.txt)、应用、驱动替身和 OIL 配置。用本地 Qwen2.5-Coder-3B-Instruct Q4_K_M 审核一段代码。[模型](output/hypotheses.json)指出条件不符，但解释错误，建议直接输出水位。将此建议在临时副本中执行，79、80、81 三点均不满足布尔输出约定。原版仅 80 错，改为大于等于 80 后三点均通过。见[实测](output/boundary.json)。

在仓库根目录运行以下命令。第一条生成审核材料，提供 `--model 路径` 时才调用模型。第二条比较三个固定版本。

~~~sh
D=codeagent/review/experiments/2026-12-28_pump
python -m codeagent review "$D/input" --requirements "$D/input/requirement.txt" --limit 1
python "$D/tests/run.py"
~~~
