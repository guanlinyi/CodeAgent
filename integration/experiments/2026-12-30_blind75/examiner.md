# 独立出题与复核

选择 [commaai/opendbc](https://github.com/commaai/opendbc/tree/0f11193e0e7ee83e6ab190f896a1c563fd9b0c50/opendbc/safety) 的汽车安全检查模块。冻结前对本仓历史检索 opendbc 和 commaai 无命中。该工程包含可独立编译、可明确判断边界归属的整数控制逻辑。样本只覆盖一个 C 工程的三个函数和单点注入故障。不能据此推断跨工程成功率、自然缺陷分布或实车安全性。

[准备脚本](code/prepare.py) 从上游 helpers.h、safety.h、longitudinal.h 抽取函数体，去掉静态链接限制，制作用于 C++ 调用的 C 链接声明。保留上游 MIT 许可证。将制动限值参数固定为全局配置 400，按 GM 限值建立主机夹具。用最小状态结构模拟控制允许、油门状态和接收记录。在校验和与质量标志均有效时，索引 0 到 7 分别对应错误计数 0、1、2、3、4、5、5、5。主机测试、状态夹具和独立判定程序均为本次编写，未移植整套上游测试或 CAN 运行时。

| 题 | 场景 | 注入的变化 | 主机与独立检查退出码 |
|---|---|---|---|
| 1 | 接收记录 | 错误计数达到 5 仍放行 | 3 / 4 |
| 2 | 扭矩下限 | 等于 −300 被判越界 | 1 / 2 |
| 3 | 制动对照 | 保持原版 | 0 / 0 |
| 4 | 扭矩上限 | 上限增加 3，超出比较等号编辑能力 | 1 / 2 |
| 5 | 制动上限 | 等于 400 被判越界 | 2 / 1 |

[见证](output/witness.json) 逐题记录交卷前的双重自测。未注入的基线两项均为零。隐藏判定逐项改变上下限、控制允许与油门状态、校验和、质量标志及错误计数，包含未公开的组合。[评分器](code/grade.py) 先校验整份提交和公开输入，再在临时副本应用补丁，仅接受修改 checks.c、进程正常退出、主机和独立程序均通过的修复。干净对照需退出 0 且不交付补丁。故障分母为 4，其中范围内 3。

## 首次执行异常

提交 a8a784c 对应的[首次评分](output/launch-failure.json)为全部故障 0/4，范围内 0/3，误交付 0。五次均在导入模块时退出 1，[日志](output/launch.log)一致。执行脚本在实验子目录运行 git archive，冻结提交还没有该目录，导出目录为空。干净对照独立检查通过且未改动，控制器未能确认。越界题未交付，无法认定控制器主动停止。首次结果只说明执行失败，不能评估修复能力。封存摘要为 0abc6231f73434e3998dfabe238fb2d16e21bb27319943ef9af7245e9ee5c1bb。

## 修正导出路径后的同题执行

提交 d7655e6 的[独立评分](output/replay-grades.json)为全部故障 3/4，范围内 3/3，误交付 0。第 1、2、5 题交付补丁，主机和隐藏检查全部通过。第 3 题确认无需改动。第 4 题尝试两次后报告 no_verified_candidate，未交付，仍计修复失败。封存摘要为 16bb33fd092ecc0c0db80a412e611e54fe670db0d96eacdf64d563d8b76c50b9。

两轮公开输入清单逐字节相同，评分器及冻结控制器版本保持不变。第二轮在首次提交完成核验后执行，属于修正运行环境后的同题复跑，不能作为另一套独立盲题，亦不覆盖首次记录。样本很小，三道范围内故障都是比较符错误，未测标志更新、跨文件修复及功能新增。

## 复核入口

在 CodeAgent 根目录，启用已安装项目依赖的 Python 3.12 环境，确保 Git、tar、GNU Make、GCC 和 G++ 可用。对现有锁定目录只执行评分，勿设置 Python 优化模式，以保留断言校验。

~~~sh
E=integration/experiments/2026-12-30_blind75
R=integration/runs/blind75
sha256sum "$R/seal.json" "$R/replay/seal.json"
python -B "$E/code/grade.py" "$R" | diff - "$E/output/launch-failure.json"
python -B "$E/code/grade.py" "$R/replay" | diff - "$E/output/replay-grades.json"
~~~

若需在新目录从上游重新制作题面并复跑修正后的脚本，沿用上述 E，选用未创建的路径。准备脚本需联网获取指定提交。首次异常脚本保留在 a8a784c。复跑产生的绝对路径会影响日志摘要，按逐题行为结果比对。

~~~sh
W=integration/runs/blind75-reproduction
python -B "$E/code/prepare.py" "$W"
python -B "$E/code/run.py" "$W"
python -B "$E/code/grade.py" "$W" | diff - "$E/output/replay-grades.json"
~~~
