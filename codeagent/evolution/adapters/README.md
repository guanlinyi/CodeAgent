# 生成和检验适配器

`python -m codeagent adapters` 从[固定回答](input/attempts.json)重放 JS 解析器，通过 QuickJS 限时执行、正反例和注册表比对。只支持预过滤的三列 GNU nm 符号与简化的无空格编译路径。U/T 为符号，C/O 为源文件和目标文件。通过解析不证明已链接。

另装 llama-cpp-python==0.3.29，设置 MODEL 指向可信本地 GGUF 后可加 --live。模型自行选工具、写代码并重试，四类缺一则不发布。见[本次未完成的探索](experiments/2026-12-28_live/)。
