# 第三阶段 · 集成验收和复盘
先读 [专业技能与本地工作流的衔接说明](../shared/WORKFLOW.md)。
运行 python dev.py status，查看 .ai-dev/handoffs/ 与原始规格、依赖图、已集成提交和测试证据。正常交付要求 stage 为 finalize。单独请求 --review-only 或 --retro-only 允许就当前状态报告，不能把局部结果标为全局完成。详见 [命令表](../develop/references/cli.md)。

## 选择检查
只审查时读取 [code-review](../code-review/SKILL.md)，只复盘时读取 [retro](../retro/SKILL.md)。局部请求返回独立报告后停止，不覆盖正式交付报告，不调用 fix 或 finish。

完整收尾时直接读取以上两项技能。优先委派两个继承主会话模型的只读子 Agent，分别审查工程规范和需求符合度。共享契约、数据或配置变化时用 [blast-radius](../blast-radius/SKILL.md) 找出需要复测的其他入口。反复出现跨模块返工或用户提出架构改进时，用 [improve-codebase-architecture](../improve-codebase-architecture/SKILL.md) 提出下轮候选。可选重构不影响本轮验收结论。

## 完整交付
检查 state 内所有补充任务与 extensions，逐条复测变更涉及的原行为。在三份正式验收报告开头使用 [命令表的证据模板](../develop/references/cli.md)，省略票号。复盘另写正文。

1. 对照规划交接确认实际集成分支、Git 工作区、基线和完整 HEAD。在干净可重复的环境运行全套检查、关键用户流程、跨模块回归与必要的性能比较。涉及 Web 界面时用浏览器实测并保留脱敏证据。列出真实命令、数据与日志证据。报告性能变化时对齐输入规模、环境和成功工作量，交错多次运行基线与候选，列出波动、错误及未完成请求。单次观测仅作初步参考。
2. 对比初始基线到 HEAD 的差异，独立核对需求覆盖和代码规范。检查共享接口、迁移、重复逻辑、越界变更、异常和回退影响。按影响注明文件、行号和触发条件。
3. 从 ACCEPTANCE.md 出发逐条核对原始编号、关联任务、变更说明、预期和当前集成版本的实测证据。即使每票都通过，也要验证跨票连接点。报告位于 .ai-dev/reports/ 下的 integration-test.md、code-review.md、acceptance-report.md。首行只能为 PASS、FAIL 或 BLOCKED，正文包含完整 HEAD 和证据。发现遗漏就建立 FIX-001 等修复票并执行 fix，回到第二阶段。环境阻塞时保留报告并 handoff。修复后须复验全部受影响路径。
4. 写 retro.md，区分产品缺陷与流程诱因，基于事实复盘拆票、依赖冲突、返工和漏检。每项改进列明责任范围与下一次验证方法。仅有依据时统计成本。优先用测试、脚本或规则解决重复问题，再考虑更新项目专属 Skill。改动需验证，若 HEAD 变化，重跑相应检查并更新报告。不要把业务信息写入通用层。
5. 仅完整通过后运行 finish，生成最终交接，说明范围、实际通过的检查、遗留风险与回退方式。合并主分支和发布需要单独授权。
