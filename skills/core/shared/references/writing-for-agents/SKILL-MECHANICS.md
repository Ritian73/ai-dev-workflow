# Codex skill mechanics

Read the [writing guide](REFERENCE.md) for how to write focused instructions. Put the skill name and a precise description in the YAML frontmatter of `SKILL.md`. Preserve the invocation policy in `agents/openai.yaml` when editing an existing skill. For explicit-only invocation, that file uses `policy.allow_implicit_invocation: false`.

Keep reusable methods in local reference files and link them from the skill that needs them. A stage command can read the corresponding file directly. In this workflow, the coordinator selects only the current task’s skills and manages state separately. Project-specific procedures belong under `.agents/skills/project/`.
