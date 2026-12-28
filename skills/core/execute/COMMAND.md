# 第二阶段 · 实现和验收
先读 [专业技能与本地工作流的衔接说明](../shared/WORKFLOW.md)。
在协调目录运行 python dev.py status，确认 stage 为 execute。先读 [命令表](../develop/references/cli.md) 和 [执行者与验收者约定](references/roles.md)。读取项目对应技能、原始规格与票据。所有状态操作都在原协调目录执行。只处理用户指定的任务或角色。

## 调度
- 按命令表的证据模板写每份报告。核对 state 中的补充票和 extensions，不只读原 manifest。执行中新增任务或缺少写入范围时，先评估影响，用户确认后由协调者用 amend 或 extend 留档。原任务分支不变。
- 领取和恢复前核对包括 BLOCKED 在内的在途票及写入范围。共用协调目录的串行票在集成完成前保持现场，不启动下一张串行票，不合入其他分支。集成前核对规划交接记录中的目标分支。
- 先检查已交付待验收、待集成、返工与活跃任务。确认上个实现者退出后才能 recover。禁止自动重复领取。无人值守进程不由脚本启动或终止。
- 先用 status 核对 available_slots，满员时不启动返工或新票。就绪票每次领取一个，检查依赖与文件冲突。优先为无冲突的票分别启动 Codex 子 Agent，在 --tree 创建的独立工作区执行，每票一个新上下文。给执行者发送原协调目录、工作树、基线、允许范围、验收编号与结果路径。任务结束立即补位。各子 Agent 默认继承主会话模型。
- 仅要求实现或验收时遵守指定范围。完整执行默认在 submit 后启动未参与实现的全新 Codex 子 Agent 验收，默认继承主会话模型，不继承实现对话。无法创建时说明原因，保留 VERIFYING，handoff 并给出接手命令。仅当用户明确选择自验且配置 independent=false 时可按角色约定执行非独立自验。不得虚构运行中的 Agent 或用改名字来满足独立审核。
- 审查通过后，在授权的本地集成分支核实 HEAD 和工作区，按票逐个合入已审核提交，保留祖先关系。对冲突、合入后测试失败，交回原实现者并按命令表重新送审。禁止强推、擅自处理用户的未提交改动或删除在途工作树。
- 重跑相关检查后用 integrate 记录证据。依赖只在 DONE 后解除。全票完成时检查交接文档、保留复测依据，默认暂停。

## 角色与技能
按当前角色直接读取相应 SKILL.md。只实现时在 submit 后交接，只验收时不得代为修复或合并。

- 单票交接给出协调目录、目标工作树、基线、任务和规格文件位置、acceptance 编号、允许范围及证据路径。新会话据此定位原文，避免复制整段聊天。任务缺少映射时从票据及补充说明核对。每次 DONE 后重新读取 ready 和 conflicts。
- 需要重复验证真实入口或维护已有验收指南时分别使用 [create-verification-skill](../create-verification-skill/SKILL.md) 建立项目验收指南，或用 [maintain-verification-skill](../maintain-verification-skill/SKILL.md) 维护既有指南。验收期间仅复核并报告差异。先查 `.agents/skills/project/verify-*/` 及项目已有的指南。授权写入指南也须符合本票范围。
- 实现者对可自动测试的行为使用 [tdd](../tdd/SKILL.md)，遇到原因不明的失败或回归使用 [diagnosing-bugs](../diagnosing-bugs/SKILL.md)。自测结果交给协调者登记 submit。
- 独立验收者使用 [verify](../verify/COMMAND.md) 验证实际入口和确切提交。高风险假设再用 [interrogate](../interrogate/SKILL.md) 构造反例。执行了反证检查也不能跳过独立验收。
- 协调者登记前核对报告中的轮次、票号、尝试次数、完整 SHA、命令、实测和结论，使用全轮唯一的文件名。FAIL 返工，BLOCKED 记录障碍，PASS 才能进入集成与复测。缺少所需独立会话时保留 VERIFYING 并交接。
