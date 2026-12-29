# 从实际编译结果核对函数定义

目标是让调用图保留源代码、编译器和产物三种证据。按一个构建目标创建一个会话。成功标准是旧调用点可追踪到原目标，歧义可见，构建失败有日志，原始 L4 不被改写。当前覆盖 GCC C 工程、CMake/Ninja 和 TriCore 的部分链接，依赖 requirements.txt 和相应交叉工具链。详见[九工程实验](../experiments/2026-12-29_native/README.md)。

## 三个可独立调用的操作

先审查输入工程、数据库和构建脚本，使用隔离环境。构建脚本能执行任意命令，--trusted 仅表示已完成审查。输出放在源码树外，每次使用新目录。以下操作均从仓库根执行。

```sh
python -m understanding.binding recover "$SRC" "$OUT" --trusted
python -m understanding.binding bind "$OUT/recovery/work" "$RESULT" --trusted \
  --db "$OUT/recovery/compile_commands.json" --baseline "$BASE"
python -m understanding.binding partial "$TRICORE_SRC" "$PROBE" --trusted --db "$DB"
python -m unittest discover -s understanding/binding/tests
```

- recover 在副本内递归识别本地导入静态库，重建依赖，遇到已知 CMake 策略或裸机试编译问题才改变配置。每个目录最多三轮，未知错误停止，最终检查目标文件和 ELF。处理显式 IMPORTED_LOCATION 路径，复杂生成表达式、私有依赖及非 ARM 工具链需项目上下文。原项目自带库只在副本中替换。当前不支持源树里的符号链接。
- bind 的 BASE 为同版本、同目标的 CodeAgent 分析目录，至少含 sites.json 和 tool.json。也可直接输入已有的真实编译数据库和源码树。GCC 为各单元额外输出 GIMPLE，按文件、行、调用者和实际目标名交叉核对。函数式宏只接受能与原生调用相互印证的直接转发。头文件内联定义只在当前翻译单元内使用。弱符号只在本恢复器生成的同一工作目录内且校验 ELF 后启用。对象级证据仍可能在最终镜像被裁剪。
- partial 检查同一 TriCore 目标下的对象集合，可从数据库推导 CPU。若链接失败且诊断指向头文件的 extern inline 重复定义，则用独立目录尝试 GNU89 内联语义。输出为 ET_REL，不允许当作可烧录固件。仍须确认厂商版本、ABI 和芯片。

Agent 通过 integration.code.agent.step 的 native 动作调用，传入 operation、trusted 和可选 db、baseline。每次执行保留独立证据。原分析图保持可回退。bindings/bindings.jsonl 包含原始位置、调用者、源代码写法、目标名称、定义行与证据方法，provenance.json 包含原始调用点表哈希。method.json 与 native.json 按序一一对应。调用图路径、源码版本和编译选项必须一致，工具不对不同仓库自动换算行号。
