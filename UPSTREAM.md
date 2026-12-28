# 技能来源与许可

共 17 个专业技能，其中 11 个来自 Matt Pocock Skills，6 个来自 Cursor pstack。表中链接分别指向实际运行的本地文件和 GitHub 来源。具体执行条件见 [Skill 适配说明](skills/core/shared/templates/Skill适配说明.md)。

| 本地技能 | GitHub 来源 | 使用方式 |
|---|---|---|
| [architect](skills/core/architect/SKILL.md) | [cursor/plugins](https://github.com/cursor/plugins/blob/200f83121db39557df1aaed3bd11738d6b4f2eff/pstack/skills/architect/SKILL.md) | 本地适配 |
| [arena](skills/core/arena/SKILL.md) | [cursor/plugins](https://github.com/cursor/plugins/blob/200f83121db39557df1aaed3bd11738d6b4f2eff/pstack/skills/arena/SKILL.md) | 本地适配 |
| [blast-radius](skills/core/blast-radius/SKILL.md) | [cursor/plugins](https://github.com/cursor/plugins/blob/200f83121db39557df1aaed3bd11738d6b4f2eff/pstack/skills/blast-radius/SKILL.md) | 本地适配 |
| [code-review](skills/core/code-review/SKILL.md) | [mattpocock/skills](https://github.com/mattpocock/skills/blob/688f28b1fffc493a91d0d92f4a41ec1a8a853194/skills/engineering/code-review/SKILL.md) | 本地适配 |
| [create-verification-skill](skills/core/create-verification-skill/SKILL.md) | [cursor/plugins](https://github.com/cursor/plugins/blob/200f83121db39557df1aaed3bd11738d6b4f2eff/pstack/skills/create-verification-skill/SKILL.md) | 本地适配 |
| [diagnosing-bugs](skills/core/diagnosing-bugs/SKILL.md) | [mattpocock/skills](https://github.com/mattpocock/skills/blob/688f28b1fffc493a91d0d92f4a41ec1a8a853194/skills/engineering/diagnosing-bugs/SKILL.md) | 上游原文 |
| [domain-modeling](skills/core/domain-modeling/SKILL.md) | [mattpocock/skills](https://github.com/mattpocock/skills/blob/688f28b1fffc493a91d0d92f4a41ec1a8a853194/skills/engineering/domain-modeling/SKILL.md) | 本地适配 |
| [grill-with-docs](skills/core/grill-with-docs/SKILL.md) | [mattpocock/skills](https://github.com/mattpocock/skills/blob/688f28b1fffc493a91d0d92f4a41ec1a8a853194/skills/engineering/grill-with-docs/SKILL.md) | 本地适配 |
| [improve-codebase-architecture](skills/core/improve-codebase-architecture/SKILL.md) | [mattpocock/skills](https://github.com/mattpocock/skills/blob/688f28b1fffc493a91d0d92f4a41ec1a8a853194/skills/engineering/improve-codebase-architecture/SKILL.md) | 本地适配 |
| [interrogate](skills/core/interrogate/SKILL.md) | [cursor/plugins](https://github.com/cursor/plugins/blob/200f83121db39557df1aaed3bd11738d6b4f2eff/pstack/skills/interrogate/SKILL.md) | 本地适配 |
| [maintain-verification-skill](skills/core/maintain-verification-skill/SKILL.md) | [cursor/plugins](https://github.com/cursor/plugins/blob/200f83121db39557df1aaed3bd11738d6b4f2eff/pstack/skills/maintain-verification-skill/SKILL.md) | 本地适配 |
| [prototype](skills/core/prototype/SKILL.md) | [mattpocock/skills](https://github.com/mattpocock/skills/blob/688f28b1fffc493a91d0d92f4a41ec1a8a853194/skills/engineering/prototype/SKILL.md) | 本地适配 |
| [research](skills/core/research/SKILL.md) | [mattpocock/skills](https://github.com/mattpocock/skills/blob/688f28b1fffc493a91d0d92f4a41ec1a8a853194/skills/engineering/research/SKILL.md) | 本地适配 |
| [retro](skills/core/retro/SKILL.md) | [mattpocock/skills](https://github.com/mattpocock/skills/blob/688f28b1fffc493a91d0d92f4a41ec1a8a853194/skills/engineering/retro/SKILL.md) | 本地适配 |
| [tdd](skills/core/tdd/SKILL.md) | [mattpocock/skills](https://github.com/mattpocock/skills/blob/688f28b1fffc493a91d0d92f4a41ec1a8a853194/skills/engineering/tdd/SKILL.md) | 本地适配 |
| [to-spec](skills/core/to-spec/SKILL.md) | [mattpocock/skills](https://github.com/mattpocock/skills/blob/688f28b1fffc493a91d0d92f4a41ec1a8a853194/skills/engineering/to-spec/SKILL.md) | 本地适配 |
| [to-tickets](skills/core/to-tickets/SKILL.md) | [mattpocock/skills](https://github.com/mattpocock/skills/blob/688f28b1fffc493a91d0d92f4a41ec1a8a853194/skills/engineering/to-tickets/SKILL.md) | 本地适配 |

## 文件校验

[来源清单](skills/core/shared/upstream.json) 记录仓库、提交、路径与上游 Git blob 和 SHA-256。有 `local_sha256` 的条目按本地适配摘要校验。新增的本地文档、命令、客户端策略和脚本也由 bundle.json 管理。`python3 dev.py doctor` 检查本地完整性，无需联网。

[Matt Pocock 许可](skills/core/shared/licenses/matt-LICENSE) · [Lauren Tan 许可](skills/core/shared/licenses/cursor-LICENSE)
