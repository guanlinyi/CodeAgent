# 核验调用证据

L1 语法调用，L2 唯一候选，L3 唯一 USR 与规范类型一致，L4 调用和定义单元均无错误诊断，L5 指令、调试行、源文件与重定位相符，L6 同固件可匹配的已解码分支记录。L4 仍受编译选项恢复程度限制。

`python -m codeagent evidence` 复用冻结的 L1–L4 记录，重算 L5 和 L6 并核对[累计结果](output/levels.json)。第一列为样本数，其后是达到各级的数量。1,649 个样本中 27 个达到 L4，两个达到 L5，尚无真实 L6。A、B 的固定样本没有严格绑定。

--trace 接受可信 JSONL，字段 type 为 branch，还需 run_id、core、elf_sha256、from_pc、to_pc。只匹配已验证边，不解码硬件 Trace。新工程可用 analyze --elf 检查 ARM Thumb ELF，需 addr2line 和带符号固件，单独的 binary.json 不自动升级为 L5。[匹配逻辑](code/grade.py)与[回归依据](input/)可独立复核。
