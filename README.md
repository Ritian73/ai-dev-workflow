# AI Dev Workflow 1.0.0

面向 Codex 的本地开发工作流。`develop` 根据进度选择规划、执行或收尾。Codex 按需读取 17 个专业技能并协调子 Agent，Python 脚本检查文件、Git 和任务状态。

## 快速开始

需要 Git 和 Python 3.9 或更高版本，推荐 Python 3.10 以上。工作流脚本只用标准库。解压后在含 `dev.py` 的发行包目录打开终端。Windows 可将 `python3` 换为 `python`。

```bash
python3 dev.py doctor
python3 dev.py new "../MyFinance"
cd "../MyFinance"
python3 dev.py status
```

用 Codex 打开新建的 MyFinance 目录，发送第一条消息。例如：

> 请读取 AGENTS.md，按 $develop 规划一个本地记账工具。先和我确认范围，再写规格、验收场景并拆分任务。展示每票的交付行为、依赖和写入范围，等我确认后再冻结，暂时不编码。

新项目根目录会生成 [开发指南.md](skills/core/shared/templates/开发指南.md) 和 [Skill适配说明.md](skills/core/shared/templates/Skill适配说明.md)。前者提供对话示例、技能速查和交接操作，后者说明执行条件、输出位置和适配原因。来源与许可见 [技能索引](UPSTREAM.md)。

## 开发和交接

| 入口 | 工作 | 交接结果 |
|---|---|---|
| [develop](skills/core/develop/COMMAND.md) | 核对状态、Git 和当前交接 | 确定下一步，默认只推进当前阶段 |
| [plan](skills/core/plan/COMMAND.md) | 需求访谈、架构设计、规格与拆票 | 用户确认后冻结五份规划文档、任务和 Git 基线 |
| [execute](skills/core/execute/COMMAND.md) | 按依赖与写入范围领取任务、实现和自测 | 提交后进入 VERIFYING，验收通过后合入并复测 |
| [verify](skills/core/verify/COMMAND.md) | 未参与实现的全新子 Agent 或新会话独立操作真实入口 | 记录证据，交给协调者登记，通过后仍需集成 |
| [finalize](skills/core/finalize/COMMAND.md) | 整体测试、需求验收、代码审查与复盘 | 记录修复票或完成交付，下一轮用 next 归档 |

在 Codex 里通过 AGENTS.md 约定的对话入口调用命令。若未识别，直接指定项目中的 `.agents/skills/core/develop/COMMAND.md`。

- `python3 dev.py skills` 查看分组，`python3 dev.py skills tdd` 读取正文。单独调用技能时说明输入、范围和输出。详见 [本地执行约定](skills/core/shared/WORKFLOW.md)。
- 换会话前写好交接。接手时读取 `.ai-dev/handoffs/CURRENT.md`，核对 `python3 dev.py status` 和 `git worktree list`。只有原项目协调目录写调度状态。`.ai-dev/` 默认不提交，跨电脑需另行备份。
- **默认单模型，多 Agent 协作。** 所有子 Agent 继承 Codex 主会话模型。方案设计、开发和审查可并行分工。独立验收由未参与实现的全新子 Agent 完成，不能继承实现对话。无法委派时先说明原因，独立验收未完成则交接。允许联网调研和浏览器实测，外部发布另行授权。
- 默认两个并行实现名额，每票最多三轮自动返工。`.ai-dev/config.yaml` 使用 JSON 语法。脚本不启动模型、不代跑产品测试、不自动提交、合并、推送或部署。
- 自定义技能放在 `.agents/skills/project/`。详细操作见 [规划样例](skills/core/shared/templates/example.md)、[命令与证据模板](skills/core/develop/references/cli.md)、[Git 操作手册](skills/core/develop/references/git.md) 和 [项目管理](skills/core/develop/references/admin.md)。

## 维护项目

`new` 只接受空目录或不存在的目录。也可从已建项目创建独立项目，业务资料、专属技能、根目录自定义文档和 Git 历史均不继承。

更新前备份项目及 `.ai-dev/`，核对通用文件的本地修改。在已初始化的目标根目录运行 `python3 "可信发行包绝对路径/dev.py" update .`。该命令覆盖通用层和启动器，保留项目状态、专属技能及定制过的根目录指南。更新时同步默认分工偏好，保留自定义配置。更新后运行 `python3 dev.py doctor` 并核对 Git 差异。

重置会把含源码、隐藏文件和 Git 历史在内的项目内容整体移到同级备份，再初始化空项目。仅在确实需要重置时使用，先按管理说明停止任务、收尾工作树并用 `python3 dev.py reset --dry-run` 查看范围。

## 维护发行包

在发行包内修改通用源码。核对技能来源与 [逐文件摘要](skills/core/shared/upstream.json)。适配内容经审核后登记 `local_sha256`，保留上游摘要。来源清单变化时同步工作流脚本中的 UPSTREAM_SHA256。运行以下命令重建并验证。

```bash
python3 tools/build_manifest.py
python3 dev.py doctor
python3 tests/test_workflow.py
```
