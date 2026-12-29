# 嵌入式构建证据

目标是按构建目标隔离宏、头文件和 ABI，分开核对实际产物与静态调用图。可用于可信项目的 CMake/Ninja + ARM GCC，TriCore 的 Make 输出和 ELF 分析通过 Python 接口使用。回归见[实验报告](../experiments/2026-12-29_build/output/report.md)。

从仓库根运行，先安装 requirements.txt、CMake、Ninja、相应交叉工具链。每个 preset 使用独立且位于源码树外的 OUT。CMake 和 Make 可以执行项目命令，先审查工程和依赖地址，使用隔离环境。工具没有自行烧录的步骤。

```sh
python -m understanding.build presets "$SRC" "$OUT"
python -m understanding.build deps "$SRC" "$OUT"
python -m understanding.build configure "$SRC" "$OUT" --trusted --preset "$PRESET"
python -m understanding.build build "$SRC" "$OUT" --trusted
python -m understanding.build expand "$SRC" "$OUT" --trusted --unit 0
python -m understanding.build analyse "$SRC" "$OUT" --system "$CLANG_HEADERS" --system "$NEWLIB_HEADERS"
python -m understanding.build compare "$REFERENCE" "$OUT/typed"
python -m unittest discover -s understanding/build/tests
```

deps 加 --trusted --fetch 才下载一级 Git 子模块。configure 可追加 -D NAME=VALUE。build 以可执行文件为目标，纯静态库需独立核查。expand 需要命令首项为与指定编译器匹配的路径，选择 C 单元。analyse 会拒绝同源文件的冲突配置。对使用相对路径、响应文件、参数包装器或其他构建生成器的工程需另行核查。原生 GCC 和 Clang 参数仍有差异，旧 context.py 过滤了部分浮点和指令集选项。binary.linked 仅收录唯一、带调试行号的直接调用，无法覆盖优化消除、间接调用和无调试信息的目标。构建结果不能作为安全发布依据。
