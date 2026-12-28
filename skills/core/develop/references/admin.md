# 项目与技能管理

## 新建
用户说 /develop new 时，定位当前发行包或已初始化项目中的 dev.py，执行 python dev.py new "目标目录"。相对路径以调用时工作目录为基准。从已有项目创建时请用同级目录。文件清单由 skills/core/bundle.json 定义。只继承通用文件，重新生成 开发指南.md、Skill适配说明.md、AGENTS.md、.gitignore、Git 空仓库、状态与默认配置。业务源码、密钥、所有运行记录和专属 Skill 均不继承。切换目录后从规划开始。不要从不受信任的项目运行脚本。

## 重置与升级
- /develop reset 对应先执行 python dev.py reset --dry-run。确认目标为本包创建的项目，关闭其余 Agent 和文件占用，检查外部工作树。展示绝对路径与全部顶层内容，明确包含源码、隐藏文件与 Git 历史。拿到对本次范围的明确授权后，执行 python dev.py reset --confirm 本次预览码。旧目录内容整体移到同级私有备份，当前目录重建。备份可能包含密钥，不上传，不自动删除。共享仓库、联接目录或失败时不得用递归删除绕过检查。
- /develop update 使用可信发行包。在目标项目根执行 `python3 "发行包绝对路径/dev.py" update .`。先备份并检查通用文件和启动器的本地修改，更新会覆盖这些文件。保留项目专属技能和项目状态。更新时补齐缺失的模型继承策略，并同步方案比较与代码审查的默认分工。保留自定义角色设置。根目录两份指南缺失时补齐，仍与已安装模板一致时同步更新，已定制时保留。更新后运行 doctor，并核对 Git 差异。

## 项目技能
- skills 或 skills audit：运行 python dev.py skills，core 为受清单校验的通用技能，project 为本项目技能，unlisted 为 core 下额外的技能目录。按名称、用途、适用入口、失效命令、重复覆盖和最近实测结果分析，默认只读。额外目录与项目技能均不会随 new 继承。
- skills init 或 skills update：读取架构、真实命令和复盘。只对需要复用的场景在 .agents/skills/project/project-主题/ 下编写 SKILL.md。用英文小写加连字符命名，YAML 头含 name、description，再写触发条件、前置、执行、证据、清理和异常处理。简单约束直接写入 AGENTS.md。可执行步骤要跑通后再标记有效。
- 真实入口的验证步骤需要跨票复用时，用 [创建指南](../../create-verification-skill/SKILL.md) 或 [维护指南](../../maintain-verification-skill/SKILL.md) 处理。只读审计不写项目技能。
- skills promote：把通用候选先写到 .ai-dev/reports/，移除业务名称、路径、代码、密钥及特定接口，另附测试和影响范围。经用户审阅再在发行包源中变更、重测、重新生成清单并通过 update 分发。禁止把项目专属 Skill 无条件带到新项目。
- 所有 / 命令都是约定的对话意图。客户端可能保留 /plan 等名字。若无法发现，直接点名文件路径，工作流命令读 COMMAND.md，专业技能读 SKILL.md。
