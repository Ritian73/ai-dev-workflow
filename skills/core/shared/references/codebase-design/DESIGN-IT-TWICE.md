# Design It Twice

Apply [arena](../../../arena/SKILL.md) to a proposed module. Read the [vocabulary](REFERENCE.md) and [dependency categories](DEEPENING.md). State the constraints and common caller first.

Compare a minimal interface, a flexible interface, and one optimized for the common caller. For each, show signatures, invariants, failure modes, calling example, hidden implementation and dependency strategy. In a single session write the alternatives separately before scoring.

### 3. Present and compare

Present designs sequentially so the user can absorb each one, then compare them in prose. Contrast by **depth** (leverage at the interface), **locality** (where change concentrates), and **seam placement**.

After comparing, give your own recommendation: which design you think is strongest and why. If elements from different designs would combine well, propose a hybrid. Be opinionated: the user wants a strong read, not a menu.
