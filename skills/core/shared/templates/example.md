# 本地笔记的规划示例

在 .ai-dev/planning/ 分别创建五份文件。下列内容假定用户已确认本地命令行工具的边界。示例命令是计划要实现的接口。

- SPEC.md 记录 S1 重启后能继续阅读本地笔记，S2 按标题找回笔记，S3 将一条笔记导出为 Markdown。正文检索与同步不在本轮。
- GLOSSARY.md 定义标题为单行名称，正文为其余内容，标题匹配指包含连续关键词。
- ARCHITECTURE.md 约定三个命令独立运行，共用 T001 提供的只读列表接口。用临时目录隔离测试数据。
- DECISIONS.md 记录只查标题的理由及无法通过正文找回笔记的代价。
- ACCEPTANCE.md 使用以下正文。

## A1 创建与重读（S1）

在空目录用存储命令保存中文标题和多行正文。退出再启动后，列表和正文应逐字一致。

## A2 按标题查询（S2）

一条标题为“会议”，另一条仅正文含“会议”。搜索“会议”只返回前者，清空关键词恢复两条。

## A3 导出文件（S3）

选定一条笔记导出。按 UTF-8 回读文件，一级标题及正文应匹配原笔记，源记录不变。

## 任务清单

从这里开始为 .ai-dev/tickets/ 下的文件。manifest.json 示例可直接用于 check。

```json
{"tickets":[
  {"id":"T001","title":"创建并重读笔记","depends_on":[],"write_scope":["src/store.py","tests/test_store.py"],"acceptance":["A1"]},
  {"id":"T002","title":"按标题查询","depends_on":["T001"],"write_scope":["src/search.py","tests/test_search.py"],"acceptance":["A2"]},
  {"id":"T003","title":"导出 Markdown","depends_on":["T001"],"write_scope":["src/export.py","tests/test_export.py"],"acceptance":["A3"]}
]}
```

每票另写同名 Markdown。T001 完成后 T002、T003 可在隔离工作树中并行。若两者都要修改共享命令注册文件，应先安排唯一写入者或调整顺序。

### T001.md

目标为创建并重新打开笔记，提供只读列表接口。验收 A1。测试用 `python -m unittest tests.test_store` 并在新进程读回保存数据。

### T002.md

目标为从命令行按标题查找笔记，依赖 T001 的列表接口，仅修改清单中的搜索与测试文件。验收 A2，正文命中应被排除，空关键词恢复列表。测试用 `python -m unittest tests.test_search` 并用两条新数据从真实入口复测。

### T003.md

目标为从命令行导出一条笔记，依赖 T001 的列表接口。验收 A3，确认文件内容和源数据。测试用 `python -m unittest tests.test_export` 并回读导出的文件。
