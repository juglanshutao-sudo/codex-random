# 独立评审入口（作者维护的索引）

V1 / 工具 1.0.0：**独立评审 pass，findings=[]**，见评审者原始报告 [systems-v1.md](systems-v1.md) 和 [systems-v1.json](systems-v1.json)。V2 如实记录为无改动复核。

V3 / 工具 1.1.0：**pending independent recheck**。新增最短 syntactic future-use 解释、文本/JSON/聚焦 DOT；作者验证和差距记录见 [V3 负责人报告](../v3-report.md)。旧版本 pass 不覆盖新源码。此文件是入口索引，不是独立评审结论；作者没有修改 systems-v1 的报告或证据，也没有自签新版通过。

建议评审用自己的 `.own` 输入，并实际执行：

- NLL last-use 与单作用域 lexical 基线差别；move/use/drop 和共享/独占访问规则。
- `may_only.own` 的静态合流错误不能成为 concrete witness。
- 循环回边中的活跃引用，状态闭包和预算耗尽的区别。
- source→JSON/DOT/witness 保存→重新打开→replay；更改输入、路径、源文件或错误码后拒绝。
- 静态 liveness worklist 与解释器图搜索没有复用同一核心实现；共同 parser/CFG 的边界。
- 读取 docs/semantics.md，确认用户得到的是自定义有限 IR 的结论，而非 Rust 或 Polonius 的完整检查。

V3 还需独立核对最短性、kill/rebind、drop 作为使用、不可行 bool 支路、why_live 与 execution witness 的严格区分。新视觉材料位于 `evidence/v3/*.png`，是实际 DOT 生成的 Graphviz 图；作者已看图自查，新版尚待独立观察。V1 的独立看图记录只覆盖原图，不沿用为新版图的通过。
