# AI Dev Workflow 1.0.0 · Codex 发行包

本目录用于发布和维护通用工作流。默认所有子 Agent 继承主会话模型，使用独立上下文分工。用户要求用 /develop 或 $develop 开发产品时，先读 [项目入口](skills/core/develop/COMMAND.md)。用 `python3 dev.py new "../目标项目"` 在独立目录创建产品。未指定名称时，根据需求选择未占用的同级目录。随后切换到目标目录，按新项目的 AGENTS.md 接管。项目资料只写入实际项目。

仅查看技能时使用 `python3 dev.py skills` 或直接阅读相应文件。维护工作流源码后，运行 `python3 tools/build_manifest.py`、`python3 dev.py doctor` 和 `python3 tests/test_workflow.py` 核实发行包。
