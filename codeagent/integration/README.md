# 运行与验收

[命令路由](code/cli.py)调用各功能模块。[归档程序](code/artifacts.py)供冻结实验、证据和规则回归共用。运行 `python -m codeagent --help` 查看入口，`python -m unittest discover -s codeagent/integration/tests` 核对绑定、诊断、检索、适配器和证据。实验记录由[所属目的](../../README.md)维护。
