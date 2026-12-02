# 实质阶段记录

## V0 · 核心语义探针（完成）

- 目标：检验词法作用域基线是否会错误拒绝最后一次共享引用使用后的独占借用。
- 先决工作：实际阅读 COMMON/P10、根说明书相关 0–15 条、Designer 方法及三项一手参照；先写 design.md，再写冻结探针。
- 实际变化：独立 `experiments/probe_v0.py` 微型词法基线与一条 known-answer 测试。没有先写生产实现再故意破坏它。
- 验证：`python3 experiments/probe_v0.py` 退出 1；1 test / 1 failure；原始输出 `evidence/v0-failure.txt`。
- 结论：词法基线被该反例否定，生产工具必须计算后续使用的 CFG liveness。V0 不是成品，也不是算法新颖性实验。

## V1 · 完整 CLI 和两套语义实现（完成，待独立审查）

- 目标：把输入、错误、分析、证据保存/重开和解释器对照连成完整流程，防止把 may 报警包装成可执行路径。
- 实际变化：严格 parser/CFG、owner/ref/布尔控制 IR、向后 liveness 固定点、向前所有权/引用集合固定点、源位置诊断、loan 点集、独立图搜索生命周期+具体解释器、布尔输入枚举、重复状态闭包、预算结果、JSON/text/DOT 导出、源哈希 witness 重放、no-clobber 文件保存、标准 Python 包入口。
- 实现中的风险处理：没有采用截断 trace 的最后使用作为生命周期（会产生伪证据）；定义语法 CFG 生命周期，由两种不同算法分别计算。重放不信任保存的 trace；JSON 字段类型/深度异常返回输入错误。
- 实际验证：33 项 unittest 通过；其中 180 个固定种子分支/循环程序在 NLL、lexical 两种模式下与独立执行对照；10 个命名证据场景；用户自有临时文件→导出→重开→重放→源修改拒绝；离线安装后在隔离目录运行已安装 CLI。命令/结果见 evidence/commands.json、unittest.txt、summary.json、install.json。
- 表达验证：Graphviz 实际渲染 loop-conflict.png，作者实际打开检查了节点、源行、true/false 边、循环回边和冲突色。是图渲染自查，不是浏览器测试或独立视觉审查。
- 剩余问题：独立审查尚未发生；CFG NLL 与 Rust 的差距明确保留。诊断能显示 loan 来源和活跃点，但尚不能直接打印“通过哪条 use-path 保持活跃”。

## V2 · 待独立评审与修正

根代理将冻结被审源码并指派独立评审。作者不自签通过；当前没有可以冒充独立评审结论的记录。收到真实问题后逐项复现、修复、交回独立复验。

## V3 · 有依据的深化候选，尚未实施

当前 loop-conflict 例在 write 点显示 reader 活跃，但使用者需手工沿回边查找下一次 use。这是实际输出与 Rust Book last-use 解释能力之间的具体差距。建议增加：对每条冲突借用生成从诊断点到下一次 use、且不跨 rebind 的最短 CFG 路径；在 JSON/text/DOT 中标出对应使用源行，明确该路径是 liveness 的语法证据，而不是第二条可执行 witness。若独立评审发现更严重的缺口，优先处理其真实发现。

不把改版本号、重跑测试、文档补充或无变化复核计作 V3 实质迭代。
