# 项目入口

## 选择入口
调用专业技能前读 [本地衔接说明](../shared/WORKFLOW.md)，核实任务系统、可用工具和授权。
用户要求 /develop doctor 或检查工作流健康状况时，在发行包或项目根运行 `python dev.py doctor`，报告错误、警告和建议后停止。若接管时发现归档中断，按 [恢复说明](references/cli.md) 先核对再 resume，不手动删除日志。

用户仅查询技能时，在发行包或项目根运行 `python dev.py skills` 查看入口和分组，`python dev.py skills 技能名` 阅读单项说明，无需创建项目。用户点名单项技能时，直接读取 core 下对应目录的 SKILL.md，按指定范围服务。单项调用不自动启动整轮、领取任务或登记通过。已在项目内且需要任务信息时先核对 status。需要实现改动时遵循执行阶段的任务分配与授权。

完整开发按下方接管流程进入 [规划](../plan/COMMAND.md)、[执行](../execute/COMMAND.md) 或 [收尾](../finalize/COMMAND.md)。阶段文件列出选择条件。只读取当前步骤需要的技能，直接按文件执行，跨阶段引用方法不会改变当前阶段。技能向调用者返回证据，由协调者负责状态命令。使用独立会话或并行委派须符合用户授权和客户端能力。

## 完整开发

从项目根目录执行 `python dev.py status`。若仅有发行包，使用其 dev.py new 新目录，随后切换到新目录。当前目录有用户代码且尚未初始化时先核实目标，new 只接受新目录或空目录。只读状态、初始化、重置、升级、技能管理见 [管理协议](references/admin.md)。状态写入、票据操作见 [命令表](references/cli.md)。

## 接管
Git 现场核对、分支绑定和交付后额外提交见 [Git 操作手册](references/git.md)。分支不符先核对现场。done 时如 delivery_changed 为真，明确告知旧结论仅适用于 final_head，不自动确认新提交。执行中有变更用命令表的 amend 或 extend，保留原计划。

1. 先读 .ai-dev/handoffs/CURRENT.md 和最近的阶段交接，核实 state.json 的 revision 与 .ai-dev/execution/progress.json 一致。查看 git worktree list，逐个核对在途工作树的 HEAD、分支和 git status。状态报错时先核实证据，不得跳关。上次被打断的恢复方式见命令表。
2. 用户仅询问进度或 status 时，报告当前阶段、票数、阻塞和下一步，停止。用户主动要求暂停或交接时，记录未完成工作、关键决定、阻塞、在途会话与路径，调用 pause 或 handoff。告知用户正在运行的外部进程需另行停止。
3. 普通 /develop 表示接管当前阶段。若标为 paused，先检查待接手者和授权，执行 resume。直接读取同级对应阶段 COMMAND.md 并遵循其步骤。不要依赖客户端能嵌套调用技能。plan 读 ../plan/COMMAND.md，execute 读 ../execute/COMMAND.md，finalize 读 ../finalize/COMMAND.md。完成状态总结交付成果，明确有新需求才调用 next 归档本轮。
4. 默认本次只做一个阶段，遇到 seal、最后一票 integrate、fix 或 finish 后展示证据与下一步并停下。下一次 /develop 可由同一或不同会话继续。仅明确指定 auto 时连续推进，仍遵守用户授权与待决事项，独立验收者缺失时不能冒充。
5. 只在获得相应授权时推送、提 PR、合入主分支、部署或调用外部模型发送项目数据。所有子 Agent 默认继承主会话模型，按 [分工约定](../shared/WORKFLOW.md) 分配独立上下文。

## 交接
每个有意义的检查点调用脚本保留进度。交付物都置于 .ai-dev/ 相应目录。需要保留原始设计取舍、未解决问题或下一阶段限制时，在阶段命令中附 --note。会话交接时读取对应项目专属 Skill 和本轮文档，不把历史聊天作为必需输入。
