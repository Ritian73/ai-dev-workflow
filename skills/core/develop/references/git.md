# AI Dev Workflow 的 Git 操作手册

在项目主目录运行状态命令。这里称它为协调目录。每个任务可以另开工作树，工作树里的代码由实现者编辑，流程记录仍写在协调目录的 .ai-dev。下列示例采用 PowerShell，分支名和文件名按项目替换。提交、合并及清理都要在相应授权范围内进行。

## 谁负责什么

| 操作 | 脚本自动做的事 | 人或获授权的助手要做的事 |
|---|---|---|
| new | 复制通用文件，写忽略规则，执行 git init | 核对身份、初始文件和仓库位置 |
| seal | 记录 baseline、integration_branch 和文档摘要 | 先提交授权文件，再切换到专用集成分支 |
| start --tree | 从当前集成 HEAD 创建 task/ 分支及同级工作树 | 在 status 指出的工作树内开发、测试和提交 |
| submit | 核对任务分支、净差异范围、提交与实现报告 | 先完成 git commit，再登记实现证据 |
| review | 校验当前任务提交、报告结论和角色标识 | 新会话独立操作真实入口，写验收报告 |
| integrate | 核对分支、祖先关系、当前 HEAD 和复测报告，记录 DONE | 先合入已审提交，在合入结果上重测 |
| finish | 锁定 final_head 及四份报告摘要 | 在同一提交完成全量检查和需求验收 |
| next | 将旧轮次归档，开始新规划 | 确认额外变更、下一轮范围及是否清理旧工作树 |

脚本不配置 Git 身份，不自动提交、合并、打标签、推送或部署。项目中的 AI 助手可以在获授权后另外执行 Git 命令。Git 不会自动校验 .ai-dev 的任务状态，直接运行 Git 仍可改变现场。

## 1. 新项目与第一次提交

在发行包中运行 `python dev.py new "../MyFinance"`。进入新目录后执行下面的只读检查。

```powershell
Set-Location "../MyFinance"
git status --short
git branch --show-current
git config --get user.name
git config --get user.email
git check-ignore .ai-dev/state.json
```

初始分支名取决于本机 Git 设置。若身份未配置，确认使用哪个姓名和邮箱，再用仓库级 git config 设置。规划时生成的 .ai-dev 默认被忽略，初始提交不会替你保存这些文档。以下示例仅针对刚生成的项目，先核对暂存内容，再提交。

```powershell
git add -- .gitattributes .gitignore AGENTS.md 开发指南.md Skill适配说明.md dev.py .agents/skills/core
git diff --cached --stat
git commit -m "初始化开发工作流"
git switch -c integration
python dev.py check
python dev.py seal --note "范围已确认，集成分支 integration"
```

如有其他获准的文件也要逐项检查、提交。已有 integration 分支时先核对历史，再用 git switch integration。seal 把当下分支记下来，分支名由你选择，脚本不会自动辨认哪个分支是主分支。切勿在不希望接收开发改动的分支上 seal。工作区应干净且 HEAD 已指向一次提交。

## 2. 两张票怎样并行

假定 T001、T002 无依赖，写入范围不重叠。两条 start 分别由协调者在同一个项目根目录调用。

```powershell
python dev.py resume
python dev.py start T001 --agent dev-a --tree
python dev.py start T002 --agent dev-b --tree
git worktree list
python dev.py status
```

典型目录如下。每个工作树有自己的文件、暂存区与 HEAD，共享仓库对象和分支。它们不会自动隔离服务端口、数据库、外部文件或环境变量。

```text
MyFinance/                integration，协调目录
3a5c7e9012-r1-T001-3/     task/3a5c7e9012-r1-T001-3
3a5c7e9012-r1-T002-4/     task/3a5c7e9012-r1-T002-4
```

名称依次包含项目标识前十位、轮次、票号和领取前状态版本。用 status 的 in_flight 路径，不手拼目录名。第二轮复用票号会生成 r2 名称。每张票的 base 是领取时的集成 HEAD，可能晚于整轮 baseline。

省略 --tree 时就在集成分支直接提交，适合独占场景。此时验收前代码已在集成分支上，只是尚未被工作流认定为 DONE。直到该票 DONE，其他票不能启动。需要隔离未验收代码时优先用 --tree。

## 3. 提交、验收和合入是三件事

以下只展示 T001，示例路径要与实际 write_scope 一致。

```powershell
$s = python dev.py status | ConvertFrom-Json
$tree = $s.in_flight.T001.path
git -C $tree status --short
git -C $tree diff
git -C $tree add -- src/store.py tests/test_store.py
git -C $tree diff --cached
git -C $tree commit -m "T001 保存并回读记录"
$task = git -C $tree rev-parse HEAD
```

实现者先自测、记录结果，按 [证据模板](cli.md) 在协调目录创建 .ai-dev/execution/results/T001-1.md，再在协调目录执行下列命令。

```powershell
python dev.py submit T001 --agent dev-a --evidence execution/results/T001-1.md
```

脚本比较 base 与任务 HEAD 的最终文件差异。临时改动后又还原的文件不会出现在净差异里，必要时还应查看逐提交历史。状态变为 VERIFYING。验收者在新会话从 status 重新取值，在任务工作树核对分支、提交和工作区，独立运行正向、边界及反例检查，写好 reviews 报告。以下命令仅用于通过的情况。

```powershell
$s = python dev.py status | ConvertFrom-Json
$task = $s.in_flight.T001.commit
git -C $s.in_flight.T001.path rev-parse HEAD
python dev.py review T001 --agent qa-a --at $task --result PASS --evidence execution/reviews/T001-1.md
```

PASS 后状态为 APPROVED。协调者在授权范围内，先核对当前分支和目标 SHA，再合并。仅在下面的分支和差异检查符合预期时继续。

```powershell
git branch --show-current
git status --short
git log --oneline --graph --decorate --all -15
git diff --stat HEAD...$task
git merge --ff-only $task
```

如果两票都从 B 出发，第一票 A 可以快进。第二票 C 从 B 分叉，合入时通常需保留历史的普通合并，例如在核对分叉后执行 `git merge --no-edit $task`，这里的 $task 应取第二票对应的完整 SHA。不要在任何快进失败后无条件改用普通合并。遇到冲突先停止，检查冲突文件、写入范围和验收影响。

```text
B ─── A ─── M     integration
 ╲         ╱
  ─── C ───       T002 的已审提交
```

M 的历史同时包含 A 和 C。若 squash、cherry-pick 或 rebase 生成了替代提交，原 SHA 可能不在集成历史中，即使文件相同也无法通过祖先检查。普通合并的冲突处理也可能改变实际行为，仍须复测。不要为了通过检查而伪造合并历史。

在集成目录重新运行受影响的测试。将实际集成 SHA 和结果写到 .ai-dev/execution/evidence/T001-1.md，成功后再登记。

```powershell
$merged = git rev-parse HEAD
python dev.py integrate T001 --agent lead --at $merged --evidence execution/evidence/T001-1.md
```

脚本通过 git merge-base 确认已审核 SHA 是集成 HEAD 的祖先或与之相同。APPROVED 不解锁依赖，DONE 才解锁。同样处理剩余票，最后一票完成后进入 finalize。

## 4. 异常处理和版本交付

| 现象 | 处理顺序 |
|---|---|
| 分支错误或 detached HEAD | 用 git status、git branch --show-current 和 git worktree list 核实现场，有未保存改动先保全，再切回原分支 |
| 验收失败 | 记录 FAIL，在原工作树重新 start，追加修复提交并用新文件重新送审 |
| 合入后复测失败 | 先停止后续合入，记录问题并 rework。已合入的 Git 提交不会自动回退。若要撤销，先审查影响和授权，使用保留历史的修复或 revert 并重新验证 |
| 未绑定 integration_branch | 核实交接后按 [分支绑定说明](cli.md) 一次性 bind，不能用 bind 改写已绑定分支 |
| 交付后出现额外提交 | 运行 status，检查 git log 和 git diff。确认新提交继承原交付后，用 next --at 显式接收差异，下一轮安排复测 |

finish 留下 final_head 和交付报告。交付到主分支、打标签、发布或推送由你另行授权。工作流也不会自动删除旧工作树。清理前核实状态为 DONE、提交已合入、工作区干净、没有待保留的忽略文件且不再需要现场。再经授权用 git worktree remove 指定实际路径，按需使用 git branch -d 清理已合入分支。不要直接删除文件夹或强制清理。

## 5. 怎样备份和换工具

同机换 AI 时打开协调目录，先读 .ai-dev/handoffs/CURRENT.md，再核对 python dev.py status、git worktree list 和各工作树的 git status。只复制 Git 或只推送主分支会遗漏本地记录、未推送的分支和未提交改动。跨机前应单独安全备份 .ai-dev、所需 Git 历史和工作区改动，确认工作树路径在新环境中有效。工作流的 checkpoints 保存调度状态，不能恢复所有源码或取代文档备份。
