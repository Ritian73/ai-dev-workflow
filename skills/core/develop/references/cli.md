# 状态与交接命令

发行包和初始化项目均支持 `python dev.py skills`，输出版本、通用清单、项目技能、四个入口及各阶段常用技能。运行 `python dev.py skills tdd` 阅读技能正文，`python dev.py skills verify` 查看独立验收命令。此命令只展示内容，执行由当前编程助手负责。Codex 按项目 AGENTS.md 读取相应入口。

在项目根用 Python 3.9+ 和 Git（推荐 3.10+），命令中的值按实际替换。脚本处理文件与状态，不启动模型、不代跑产品测试、不提交代码、不自动合并。Agent 负责按授权执行这些操作。默认的 .ai-dev/config.yaml 使用 YAML 的 JSON 子集，请保留双引号与 JSON 语法。parallel 为并发上限，max_retries 是首次失败后可重试的次数，independent 默认真。`model_policy` 默认为 `inherit-parent`，所有子 Agent 继承主会话模型。`agents` 记录角色分工。Codex 根据工作流指令执行委派，Python 脚本只记录偏好。

## 只读健康检查与归档恢复

在发行包或项目根运行 `python dev.py doctor`。该命令不会领取任务、改写状态或修复文件。返回 JSON 中 `checks` 列举通过项，`warnings` 提醒未提交改动等事项，`errors` 汇总异常。退出码 0 表示没有错误，1 表示需核对。诊断不获取写锁，请避开其他命令写入的瞬间。它检查环境、清单、状态、交接、分支、在途工作树和已登记证据，无法证明产品测试实际执行过。

`next` 在 .ai-dev/next.pending.json 记录项目、轮次及状态摘要。若移动目录或更新状态失败，旧状态仍在时尝试立即回滚。进程中断留下日志时，普通调度、升级和重置会停止。

1. 停止并发写入，保留现场和备份，先运行 `doctor`，再运行 `python dev.py resume`。恢复发生在常规证据校验之前。
2. 用 `status` 核对轮次与状态。仍为 done 表示旧轮已恢复，核对后重新运行原 `next` 命令。下一轮已是 plan 表示新轮已补齐，检查旧轮归档即可，无需再次发起。
3. 若目录重复、缺失、状态摘要不匹配或文件仍被占用，保留日志、原目录和 cycles 下对应目录，核对备份及错误提示。解除占用或解决冲突后再 resume。不要手改日志或用 reset 代替恢复。

## 规划到执行
- `python dev.py status` 只读核对。当前真相为 state.json、已确认的文档与 Git。progress.json、CURRENT.md、BOARD.md 为可重建视图。若阶段或验收文件漂移先核对差异，恢复已确认版本。不要手改状态跳过失败。常规调度写入使用操作系统锁，状态按版本保存在 checkpoints/。进程中断后核对最后有效版本和 Git 再 resume。状态文件本身损坏时，先保全现场，核实项目 ID、版本、Git 与证据后才从对应快照恢复。
- `python dev.py handoff --note "已确认事项、待办和接手者"` 或 `pause --note "..."` 记录暂停。先确认实际外部工作进度。resume 只恢复调度上下文和派生文件，不会启动进程。
- `python dev.py check` 检查五份文档、每票正文和依赖图。用户确认后，确保有已提交的 Git 基线与干净的本地集成分支。用 `python dev.py seal --note "已确认范围，下一步…"` 冻结计划并交接。未获提交授权或身份缺失时先记录阻塞。日后更正计划须保留原记录并与用户确认。
- 新规划在 planning/ACCEPTANCE.md 用 `## A1 场景名` 等二级标题定义编号。每张票在 tickets/manifest.json 用 `"acceptance":["A1"]` 引用。任一票启用后，全表须填写。check 与 seal 会拒绝编号重复、无效引用和无人承接的场景。允许不同票覆盖同一场景。全部省略时 check 会提示未检查覆盖，先补齐映射再冻结。仅校验约定格式的标题与清单关联，正文及测试质量须另行核实。见 [样例](../../shared/templates/example.md)。
- `python dev.py resume` 重新生成当前交接，核对 next 和实际状态，按相应 Skill 继续。

## 冻结后的分支与需求变更

规划时先切换到专用集成分支再 seal，脚本记录当前分支，不接受 detached HEAD。核对 status 的 current_branch、integration_branch 和 baseline。发现未绑定时，确认规划交接、分支和基线后执行一次 `python dev.py bind --branch integration --note "已核对规划交接与基线"`。按实际分支名替换 integration。详见 [Git 操作手册](git.md)。

仅在 execute 阶段，经用户确认后追加变更。先停下受影响的工作，核对依赖、在途票和旧验收是否需要复测。以下文件都相对于 .ai-dev，必须写明目标、验收、测试、影响和关联编号。

- 新任务先写 tickets/T004.md，再用 `python dev.py amend T004 --title "导出明细" --scope src/export.py tests/test_export.py --depends T001 --note "已确认新增导出，复测原读取接口"`。无依赖时省略 --depends。仅允许引用现有票。新任务存入 state 和看板，保留原 manifest。
- 已有任务漏列路径时先写 tickets/T001-change-1.md，再用 `python dev.py extend T001 --scope tests/test_store.py --note "已确认补充测试文件"`。后续补充序号依次为 2、3 等。仅 PENDING、READY、IMPLEMENTING、FIXING 可以扩展。补充文件见票的 extensions 字段。
- 变更会写入 01-change.md 并暂停调度。核对后 resume，通知正在工作的实现者。脚本不修改已冻结的 SPEC、已有依赖或完成状态。若新决定推翻原验收，请另立补充票写明替代关系和回归标准，不能把原 DONE 当作新要求已验证。

## 证据模板

单票 submit、review、integrate 及收尾的 integration-test、acceptance-report、code-review 均用下列 Markdown 摘要开头。按本次实测替换示意文字。单票必须有票号，三份整体验收报告省略票号。每个字段独占一行且只出现一次，详细记录放在摘要后。retro.md 另写复盘正文。

```text
PASS
票号：T001
提交：此处填完整 Git SHA
检查：python -m unittest tests.test_store
预期：新建记录后重启，可读回原始中文标题
实测：2 项测试通过，退出码 0，重启后标题与输入一致
```

submit 与 integrate 首行必须 PASS。review 首行与 --result 相同，失败或阻塞写实际现象和复现方式。整体验收报告有 FAIL 或 BLOCKED 时不执行 finish。实现和独立验收用任务提交号，集成与收尾用协调目录当次 HEAD。记录验收编号、轮次、尝试次数、命令、日志与未验证项。文件名全轮唯一，返工使用新文件。校验摘要不代表测试已运行。

## 一票一轮

`tickets` 的 READY 仅表示前置已完成。`ready` 按可使用 --tree 计算当前无冲突且有并发名额的候选，`available_slots` 是剩余实现名额。候选之间仍可能互斥，每次领取后重新查询。当前名额为零时也不能启动 FIXING。只有 IMPLEMENTING 占用并发名额，所有在途票继续占用写入范围。领取前还要确认 Git 现场和授权。
1. `python dev.py start T001 --agent ds-01 --tree` 创建同级目录与任务分支。去掉 --tree 时直接在当前集成分支串行操作，仅适合可独占目录的任务。核实 status 中 in_flight 的 path。实现者只提交授权变更。并行场景都用 --tree。文件范围填写相对路径，目录表示整个子树，不填通配符。
2. `python dev.py submit T001 --agent ds-01 --evidence execution/results/T001-1.md` 校验 HEAD 和写入范围。所有 evidence 路径相对于原项目 .ai-dev，须提前写入非空、唯一的 Markdown。
3. `python dev.py review T001 --agent qa-01 --at 完整任务SHA --result PASS --evidence execution/reviews/T001-1.md`。FAIL 回到 FIXING，用 start 重新领取原工作区。BLOCKED 或重试耗尽后，先解决阻塞，再由人工确认并通过 recover 解除。历史失败次数保留，新的 PASS 可正常通过，再次 FAIL 仍按累计次数判断。脚本核验角色标识差异，不验证人的身份，禁止同会话伪装。单人明确选择自测可将 independent 设为 false，报告中标记非独立。
4. 批准后在原项目的集成分支合入已审核提交，如 git merge --ff-only 完整任务SHA；已分叉则核实后做普通保留历史的 merge。严禁 squash 后伪造关联。串行模式已在集成分支，直接复测。若集成失败，停止相关依赖，解决冲突后用 rework 退回重做。
5. `python dev.py integrate T001 --agent lead --at 完整集成SHA --evidence execution/evidence/T001-1.md` 确认提交为祖先并核实证据齐全。每票之后看下一步。最后一票自动切到 finalize 并暂停。

## 异常恢复
- `python dev.py recover T001 --agent new-worker --note "原会话已退出，核对…"` 接管 IMPLEMENTING，不重建分支。处于 BLOCKED 时解除阻塞并进入重验或返工。不能用它抢占运行中的任务。
- `python dev.py rework T001 --agent lead --note "集成检查失败的具体原因"` 将 APPROVED 或 VERIFYING 退回 FIXING。重新 start 后在原任务分支上修正并提交新 SHA。原有集成检查记录不能复用。范围外的问题单独记录。
- 计划变更、Git 历史不符、工作树丢失、证据丢失时，先查 git worktree list、git log 和检查点，恢复原始证据或重验。没有事实依据不得继续标记通过。

## 最终验收
- 未通过时先写 tickets/FIX-001.md，再执行 `python dev.py fix FIX-001 --title "修复跨模块错误" --scope src tests --note "复现条件和风险"`。该命令为补充票留档并回到 execute，原 manifest 保持冻结，补充票从 state 和看板读取。每轮可汇总多个相关失败点。旧报告归到 reports/attempt-N。
- 按 finalize 指令输出四份报告，运行 `python dev.py finish --agent final-01 --note "结果与剩余风险"`。脚本校验 Git 和报告，内容真实性由验收者负责。完成后有新需求再执行 `python dev.py next --note "下一轮目标"`，旧资料归档到 cycles/，保留代码和专属 Skill。
- 如 status 显示 delivery_changed，先核对工作区和 final_head 到 head 的差异。仅在干净的原集成分支、原交付提交仍在历史中且用户确认后，用 `python dev.py next --at 完整当前HEAD --note "额外提交内容、待复测范围及下一轮目标"`。额外提交记录在旧轮次的 post_delivery 字段，不属于上轮验收范围。
