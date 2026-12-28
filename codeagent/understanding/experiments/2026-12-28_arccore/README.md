# arccore 直调交叉检查

在 inniyah/arccore 的 rte_simple 子集上使用同一目录布局、编译数据库和已有 GitNexus、Archify 索引。对[分析器](../../code/compare.py)输出按源文件、调用者、目标文件、目标函数去重。GitNexus 25 对中 25 对一致，Archify 9 对中 9 对一致。覆盖范围不同，不能由此计算全仓准确率。见[差异](output/comparison.json)和[分析摘要](output/summary.json)。
