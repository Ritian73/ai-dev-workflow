---
name: to-spec
description: "将已讨论的需求整理为本地规格、用户故事和可验证的验收场景。"
---

# 本地需求规格

读取协调目录中的 `.ai-dev/planning/`、相关代码和已确认的对话。只做归纳，遇到关键缺口交给 [需求访谈](../grill-with-docs/SKILL.md)。沿用已有术语和决定，明确从哪个公开接口验证行为。没有确定的内容标为待定。

- 在规划阶段，按下方模板整理 `.ai-dev/planning/SPEC.md`。按 S1、S2 等编号列出实际用户故事，明确范围外事项、约束和测试边界。
- 写入 `.ai-dev/planning/ACCEPTANCE.md`，每个场景以独立二级标题 `## A1 场景名` 开始。写前置条件、输入、操作、可观察结果、对应故事和必要反例。每个编号唯一，复用已有稳定编号。
- 参照 [可运行样例](../shared/templates/example.md)，交给 [to-tickets](../to-tickets/SKILL.md) 拆分。其余三份规划文档由协调者汇总。只读、未初始化或已冻结时返回草案，保留现有文件。不发布外部任务，不自行 seal。

## Problem Statement

The problem that the user is facing, from the user's perspective.

## Solution

The solution to the problem, from the user's perspective.

## User Stories

A numbered list of user stories. Each user story should be in the format of:

1. As an <actor>, I want a <feature>, so that <benefit>

<user-story-example>
1. As a mobile bank customer, I want to see balance on my accounts, so that I can make better informed decisions about my spending
</user-story-example>

Cover all agreed behaviours and link each story to its acceptance scenarios.

## Implementation Decisions

A list of implementation decisions that were made. This can include:

- The modules that will be built/modified
- The interfaces of those modules that will be modified
- Technical clarifications from the developer
- Architectural decisions
- Schema changes
- API contracts
- Specific interactions

Do NOT include specific file paths or code snippets. They may end up being outdated very quickly.

Exception: if a prototype produced a snippet that encodes a decision more precisely than prose can (state machine, reducer, schema, type shape), inline it within the relevant decision and note briefly that it came from a prototype. Trim to the decision-rich parts, not a working demo, just the important bits.

## Testing Decisions

A list of testing decisions that were made. Include:

- A description of what makes a good test (only test external behavior, not implementation details)
- Which modules will be tested
- Prior art for the tests (i.e. similar types of tests in the codebase)

## Out of Scope

A description of the things that are out of scope for this spec.

## Further Notes

Any further notes about the feature.
