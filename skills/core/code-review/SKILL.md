---
name: code-review
description: "委派 Codex 子 Agent 分别检查工程规范和需求符合度，汇总两组独立结论。"
---

# 代码审查

## 1. 确认审查范围

优先用用户指定的基线。整轮收尾用协调目录 `python3 dev.py status` 中的 baseline 和当前集成 HEAD，单票用本票 base 和对应提交。核实完整 SHA，检查 `git status --short`、`git log --oneline <base>..<tip>` 和 `git diff <base> <tip>`。审查未提交工作时另列暂存、未暂存和未跟踪文件，明确与提交范围的区别。基线无法解析或差异为空时说明原因，不据此判通过。

## 2. 确认需求依据

读取指定规格，或从协调目录 `.ai-dev/planning/SPEC.md`、`ACCEPTANCE.md`、任务书、补充票及 extensions 提取应交付的行为。不依赖远程任务平台。需求缺失时仍可审查规范，标明需求部分未验证，正式收尾不能判为 PASS。

## 3. Identify the standards sources

Search the repo for every file that documents how code should be written. When `CODING_STANDARDS.md` or `CONTRIBUTING.md` exists, it must be on the list.

On top of whatever the repo documents, the Standards axis always carries the **smell baseline** below: a fixed set of Fowler code smells (_Refactoring_, ch.3) that applies even when a repo documents nothing. Two rules bind it:

- **The repo overrides.** A documented repo standard always wins; where it endorses something the baseline would flag, suppress the smell.
- **Always a judgement call.** Each smell is a labelled heuristic ("possible Feature Envy"), never a hard violation. Like any standard here, skip anything tooling already enforces.

Each smell reads *what it is* → *how to fix*; match it against the diff:

- **Mysterious Name**: a function, variable, or type whose name doesn't reveal what it does or holds. → rename it; if no honest name comes, the design's murky.
- **Duplicated Code**: the same logic shape appears in more than one hunk or file in the change. → extract the shared shape, call it from both.
- **Feature Envy**: a method that reaches into another object's data more than its own. → move the method onto the data it envies.
- **Data Clumps**: the same few fields or params keep travelling together (a type wanting to be born). → bundle them into one type, pass that.
- **Primitive Obsession**: a primitive or string standing in for a domain concept that deserves its own type. → give the concept its own small type.
- **Repeated Switches**: the same `switch`/`if`-cascade on the same type recurs across the change. → replace with polymorphism, or one map both sites share.
- **Shotgun Surgery**: one logical change forces scattered edits across many files in the diff. → gather what changes together into one module.
- **Divergent Change**: one file or module is edited for several unrelated reasons. → split so each module changes for one reason.
- **Speculative Generality**: abstraction, parameters, or hooks added for needs the spec doesn't have. → delete it; inline back until a real need shows.
- **Message Chains**: long `a.b().c().d()` navigation the caller shouldn't depend on. → hide the walk behind one method on the first object.
- **Middle Man**: a class or function that mostly just delegates onward. → cut it, call the real target direct.
- **Refused Bequest**: a subclass or implementer that ignores or overrides most of what it inherits. → drop the inheritance, use composition.


## 4. 分开审查

按 [Codex 调度约定](../shared/WORKFLOW.md) 优先启动两个全新只读子 Agent，使用同一基线、提交和范围。两个子 Agent 默认继承主会话模型，分别使用独立上下文。一个只查 Standards，另一个只查 Spec。将第 3 节规范和需求路径分别交给相应审查者，保持彼此结论独立。若无法委派，先说明具体原因，再由当前会话分两轮记录。报告标明实际方式，单会话结果不得声称独立或并行。

- **Standards** 逐项列出规范来源、文件行号、触发条件、影响和最小修正建议。区分明确违规与设计判断。
- **Spec** 按验收编号核对实现、测试和真实入口，区分漏做、部分实现、错误行为和超出范围。列出证据和未覆盖项。

## 5. 输出

保留两组发现、各自结论及最严重问题。单项调用直接回复，不修改代码或登记验收。完整收尾按 [证据模板](../develop/references/cli.md) 在 `.ai-dev/reports/code-review.md` 开头写摘要，再附两组结果。检查缺失写 BLOCKED，证实缺陷写 FAIL。代码审查不替代 [独立验收](../verify/COMMAND.md)。
