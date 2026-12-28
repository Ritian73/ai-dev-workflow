# Skill 适配说明

本项目提供 17 个专业技能。16 个入口按 Codex 的子 Agent 能力、本地任务目录和权限做了调整。`diagnosing-bugs` 保留上游正文，其复现和诊断方法可以直接使用。调度入口为 `develop`、`plan`、`execute`、`verify`、`finalize`，使用各自目录下的 COMMAND.md。

## 调整了什么，为什么

| 技能 | 实际执行方式 | 这样做的原因 |
|---|---|---|
| grill-with-docs | 直接读提问参考和领域建模文件，复杂事实交给只读子 Agent，主会话分轮提问 | 保持访谈连续，避免依赖未注册的嵌套命令 |
| domain-modeling | 统一术语与决策模板，在规划目录维护 GLOSSARY.md、DECISIONS.md，冻结后只提变更 | 保持一套可交接的术语和决策记录 |
| research | 优先派子 Agent 查源码、联网核对一手资料和实验，附出处与未核实项 | 没有后台助手时也能调研，离线时能区分已知与未知 |
| prototype | 用隔离副本验证，按需保存演示和结论，正式实现另走任务 | 规划实验不应自动提交或污染业务分支 |
| architect | 设计争议直接链接 arena，交付接口、数据归属及取舍 | 让架构结论能够进入本地规划文档 |
| arena | 同一模型的多个子 Agent 在相同条件下独立给出候选，再交叉复核 | 用不同设计约束探索备选方案，保持评价标准一致 |
| to-spec | 将确认内容写入 SPEC.md 和 ACCEPTANCE.md，关联用户故事和验收编号 | 让本地拆票和验收能追溯到需求，无需外部工单平台 |
| to-tickets | 生成 manifest.json 和逐票 Markdown，记录依赖、写入范围和验收编号，运行 check | 本地调度器需要结构化任务才能判断依赖、冲突和覆盖 |
| tdd | 读取本地设计参考与已确认测试边界，按票记录失败及通过证据 | 复用规划决定，让自测可以交接 |
| create-verification-skill | 将可复用指南写到 `.agents/skills/project/verify-应用名/` 并实跑核对 | 让项目技能目录能发现指南，并保护被验收的代码 |
| maintain-verification-skill | 按功能派子 Agent 并行阅读源码，协调者串行实测，授权后本地修订 | 避免多人同时操作同一实例或把产品回归误改成文档 |
| interrogate | 优先委派多个子 Agent 在隔离数据上尝试反例，关键问题重跑，只报告复现结果 | 各自检验不同的高风险假设，减少遗漏 |
| blast-radius | 从本地提交与调用链出发，复测受影响入口，链接本地写作清单 | 无 PR 时也能分析共享契约引发的回归 |
| code-review | 以本地基线、规格和票据为依据，优先由两个全新子 Agent 分别输出 Standards 与 Spec | 防止遗漏需求审查，同时避免把单会话结果当成独立审查 |
| retro | 复用本地写作参考、交接、任务和证据，区分正式复盘与单独建议 | 跨会话可追溯，专项复盘不会覆盖交付报告 |
| improve-codebase-architecture | 优先委派只读子 Agent 走读模块，默认 Markdown，按需生成离线 HTML，通过本地方法比较接口 | 主会话复核证据，报告可离线阅读 |

## 项目入口与文档

Codex 通过项目根的 `AGENTS.md` 读取任务入口，无需为其他客户端生成命令。`new` 和重置从通用模板生成两份根目录文档。`update` 只同步内容仍与安装模板一致的指南，缺失时补齐，同名目录冲突时停止，避免覆盖项目自定义说明。`doctor` 会提示缺失或冲突。

## 执行边界

- 直接读取技能目录下的 SKILL.md 即可。辅助材料位于 `shared/references/`，已修正设计和写作资料的相对链接，并说明委派受限时如何直接查证和顺序比较。原型的 UI 和逻辑参考也按隔离方式交付。
- Codex 的显式调用约束放在技能目录的 `agents/openai.yaml`。规划、执行与收尾由阶段命令按需读取对应文件，缺少客户端菜单时仍可通过路径调用。
- 默认单模型、多 Agent。所有子 Agent 继承主会话模型，按角色分配独立上下文。方案比较、反例检查与代码审查保持并行分工。确实不能委派时，先说明原因再顺序完成可降级的分析，报告注明实际模式。
- 独立验收由同模型的全新子 Agent 执行，要求未参与实现、不继承实现对话。无法满足时保留 VERIFYING 并交接。Web 界面通过浏览器实测，环境受限则标明未验证项。
- 工单、报告和交接写入协调目录的 `.ai-dev/`。支持联网调研与浏览器实测，外部发布必须另外获得授权。单项技能不会自行完成调度或推进验收。

## 来源和校验

来源为 [Matt Pocock Skills](https://github.com/mattpocock/skills/tree/688f28b1fffc493a91d0d92f4a41ec1a8a853194/skills/engineering) 与 [Cursor pstack](https://github.com/cursor/plugins/tree/200f83121db39557df1aaed3bd11738d6b4f2eff/pstack/skills)。许可文本随 `shared/licenses/` 分发。

项目中查看 `.agents/skills/core/shared/upstream.json`。`blob` 和 `sha256` 标识上游内容，`local_sha256` 标识经审核的本地适配文件。运行 `python3 dev.py doctor` 可检查本地文件完整性。它不测试客户端能力，也不能证明产品行为。用法和示例见 [开发指南](开发指南.md)。
