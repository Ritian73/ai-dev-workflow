# AI Dev Workflow · Codex
使用方法见项目根目录的 [开发指南](开发指南.md)，技能的执行条件见 [Skill 适配说明](Skill适配说明.md)。命令按本机环境选用 python3 或 python。
适合分工的调研、方案比较、实现、审查和验收优先委派 Codex 子 Agent。所有子 Agent 默认继承主会话模型，委派时省略 `model` 参数。按任务分配独立上下文。验收必须新建未参与实现的子 Agent，不继承实现对话。不能委派时先说明原因，只对允许的部分降级。允许联网调研和浏览器实测，外部发布另行授权。详见 .agents/skills/core/shared/WORKFLOW.md。
项目工作流入口是 .agents/skills/core/develop/COMMAND.md。用户请求 /develop 或 $develop 时读取并执行该文件。/plan、/execute、/finalize 及 /verify 同理读取对应目录下的 COMMAND.md。这些字符串也可作为普通对话指令。
协调者在项目根运行 python3 dev.py status。任务工作树中不运行主调度。只加载本次任务需要的 .agents/skills/project/ 下的项目专属技能。通用规则与业务资料分开放置。
先读 .agents/skills/core/shared/WORKFLOW.md 了解技能与本地工作流的衔接。运行 python3 dev.py skills 查看通用入口和专业技能分组。用户点名单项技能时，读取 .agents/skills/core/技能名/SKILL.md，仅处理指定范围，不自动推进阶段。单项检查不能替代独立验收。
.ai-dev 是本地交接记录，默认不提交。Git worktree 中的实现者应从协调者获得任务书与交接目录的绝对路径。仅协调者在原项目根写入状态，工作树内只做本票代码与测试。
