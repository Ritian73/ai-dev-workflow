# 第一阶段 · 规划
先读 [专业技能与本地工作流的衔接说明](../shared/WORKFLOW.md)。
按下列条件直接读取对应技能的 SKILL.md，结果归入原有规划文档。已有充分依据时复用结论。

- 需求有歧义时用 [grill-with-docs](../grill-with-docs/SKILL.md) 确认行为和反例，记录术语与决定。
- 同名概念、状态转换或业务规则存在分歧时用 [domain-modeling](../domain-modeling/SKILL.md) 澄清边界。
- 接口、依赖版本或技术选型缺少事实依据时用 [research](../research/SKILL.md) 查证并标注来源。
- 需要操作才能判断交互或可行性时用 [prototype](../prototype/SKILL.md) 做最小实验。
- 接口、数据或跨模块变动用 [architect](../architect/SKILL.md) 确定契约、唯一写入者和依赖。
- 有多条实质不同且代价较高的路线时用 [arena](../arena/SKILL.md) 做同条件比较。方案比较优先委派多个继承主会话模型的 Codex 子 Agent，各自独立设计。

## 阶段交接
从项目根运行 python dev.py status，确认 stage 为 plan。先读当前交接和已有文档，保留用户明确约束。命令详见 [状态协议](../develop/references/cli.md)，完整样例见 [笔记应用](../shared/templates/example.md)。

1. 先看已有产品、测试和项目技能，弄清目标用户和痛点。每次只问对范围、架构或验收有实质影响的问题，给出建议，记录已确认与未确认项。必要时用可丢弃原型验证交互，明确选型原因。
2. 大型需求先在 DECISIONS.md 记录有依赖的待决问题、可选方案、解决依据和下一个阻塞点。未解决的问题不作为可开工的实现票。用 [to-spec](../to-spec/SKILL.md) 整理规格。协调者在 .ai-dev/planning/ 汇总 SPEC.md、ACCEPTANCE.md，核对 GLOSSARY.md、ARCHITECTURE.md（模块、接口、存储、运行方法）与 DECISIONS.md。小项目每份可仅几句。
3. 用 [to-tickets](../to-tickets/SKILL.md) 拆票。协调者按本地模板生成 .ai-dev/tickets/manifest.json 和逐票文档。每张新票在清单中填写 acceptance，核对每个场景的交付行为、依赖和测试。已有合格规格或任务时只补缺口，保留已确认内容。
4. 仅把有复用价值的项目经验写入 .agents/skills/project/，参见 [项目技能](../develop/references/admin.md)。运行 python dev.py check，检查输出中的逐票映射。冻结前从 manifest 的依赖和写入范围推导首批候选与冲突，status 中的 ready 和 conflicts 在冻结后生效。展示任务粒度、阻塞理由、真正可并行的第一批、主要风险与待决事项。等待用户确认，已明确批准可直接继续。等待时用 handoff --note 记录原因。
5. 确认计划并取得本地提交权限后，建立干净的 Git 基线，仅提交授权文件。新仓库可先提交初始化生成的工作流文件。不要把 .ai-dev/ 或密钥加入提交。确认 Git 身份可用，不修改全局设置。在专用集成分支上交接，运行 python dev.py seal --note "实际集成分支名、基线 SHA 与具体交接说明"。本阶段在此结束，默认不启动实现。
