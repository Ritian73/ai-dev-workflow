---
name: to-tickets
description: "将本地规格按可独立演示的行为拆票，标明依赖、写入范围与验收编号。"
---

# 本地任务拆分

读取协调目录 `.ai-dev/planning/SPEC.md`、`ACCEPTANCE.md`、架构、术语和决策。结合代码与测试确认真正依赖和需要改动的文件。只要求候选方案时直接回复。

## 1. Draft vertical slices

Break the work into **tracer bullet** tickets.

<vertical-slice-rules>

- Each slice cuts a narrow but COMPLETE path through every layer (schema, API, UI, tests): vertical, NOT a horizontal slice of one layer
- A completed slice is demoable or verifiable on its own
- Each slice is sized to fit in a single fresh context window
- Any prefactoring should be done first

</vertical-slice-rules>

Give each ticket its **blocking edges**: the other tickets that must complete before it can start. The coordinator checks readiness, active write scopes and capacity before starting work.

**Wide refactors are the exception to vertical slicing.** A **wide refactor** is one mechanical change (rename a column, retype a shared symbol) whose **blast radius** fans across the whole codebase, so a single edit breaks thousands of call sites at once and no vertical slice can land green. Don't force it into a tracer bullet; sequence it as **expand–contract**. First expand: add the new form beside the old so nothing breaks. Then migrate the call sites over in batches sized by blast radius (per package, per directory), each batch its own ticket blocked by the expand, keeping CI green batch to batch because the old form still exists. Finally contract: delete the old form once no caller remains, in a ticket blocked by every migrate batch. When even the batches can't stay green alone, keep the sequence but let them share an integration branch that all block a final integrate-and-verify ticket; green is promised only there.

## 2. Quiz the user

If the user has already approved the breakdown, skip this discussion unless new conflicts change the plan. Otherwise present the proposed breakdown as a numbered list. For each ticket, show:

- **Title**: short descriptive name
- **Blocked by**: which other tickets (if any) must complete first
- **What it delivers**: the end-to-end behaviour this ticket makes work
- **Coverage and scope**: acceptance IDs, write paths and conflicts

Ask the user:

- Does the granularity feel right? (too coarse / too fine)
- Are the blocking edges correct: does each ticket only depend on tickets that genuinely gate it?
- Should any tickets be merged or split further?

Iterate until the user approves the breakdown.


## 3. 写入本地任务

只在未冻结的规划阶段写入。用户要求先预览时等确认再写。用 [样例](../shared/templates/example.md) 核对以下文件。禁止自动发布外部工单。

- `.ai-dev/tickets/manifest.json` 顶层为 `tickets` 数组。每票填写唯一 `id`（如 T001）、单行 `title`、`depends_on` 数组、非空 `write_scope` 和 `acceptance` 数组。无依赖填 `[]`。范围用项目相对路径，包含测试文件，不使用通配符。依赖必须存在且不能成环。
- `.ai-dev/tickets/T001.md` 等逐票文件必须包含“目标”“验收”“测试”，写清用户行为、前置原因、验收编号、反例和可执行的检查方法。每个场景至少一票承接，多票可复测同一场景。
- 在协调目录运行 `python3 dev.py check`，修正遗漏、未知编号、无效路径或依赖。报告逐票映射、首批候选和冲突。写入范围相交的任务不可同时执行。等待确认，由协调者负责 seal。
- 已冻结时保留原文件，按 [补充变更协议](../develop/references/cli.md) 提出 amend 或 extend。未初始化时只返回草案。
