---
name: improve-codebase-architecture
description: "从反复变化的模块中寻找可验证的架构改进，比较接口、依赖和迁移代价。"
---

# 架构改进

1. 读取 [设计词汇](../shared/references/codebase-design/REFERENCE.md) 和协调目录的 `.ai-dev/planning/` 下的术语、架构与决策。优先检查指定范围，否则结合 Git 历史、返工和缺陷记录定位变化集中的模块。
2. 优先委派只读子 Agent 走读重点模块，由主会话核对证据。无法委派时说明原因再自行走读。关注调用者理解成本、一个改动牵涉的文件数、公开接口是否难以测试。用删除实验推演复杂度会消失、集中还是转移。结合 [依赖分类](../shared/references/codebase-design/DEEPENING.md) 提出候选。
3. 默认用 Markdown 对每个候选给出文件证据、当前与拟议结构、收益、依赖代价、与既有决定的冲突、测试和回退方法。按证据推荐首选。需要 HTML 时参考 [报告示例](HTML-REPORT.md) 的结构，使用内联样式和静态图，离线可读。无需浏览器自动打开或远程资源。
4. 用户选定后按 [需求访谈](../grill-with-docs/SKILL.md) 确认约束，用 [方案比较](../arena/SKILL.md) 比较接口。收尾阶段只提下轮建议，保留冻结文档与被审代码。
