# 借用路径镜 · 设计冻结（V0 前）

日期：2026-12-02。项目 `20261202-d5305138-P10`；负责人 `/root/p10`。

## 目标和价值

写一个用户能够输入自己的小程序、看清借用结束点、定位 move/drop 冲突、保存并重新播放证据的独立工具。它使用自定义所有权 IR，**不是 Rust 编译器或 Rust 兼容性判定器**。对象是学习所有权与数据流分析的开发者、教学者和编译器实验者。

真实需求依据：Rust Book §4.2 用最后一次使用解释借用结束，并说明重叠可变借用使初学者困惑；rustc-dev-guide 明确列出 move、未初始化、借用期间访问等检查职责；Polonius 官方工具提供 facts、可选算法、tuple 输出用于实验和比较。这些是可核实的学习与分析工作流依据；“更容易理解”仍是设计假设，未做用户访谈或可用性实验。实际阅读、来源与差距见 research.md。

## 范围与操作

- Python 3.10+ 标准库，`python -m borrow_lens analyze FILE`，也可从 stdin 读取。
- 显式 owner/ref/input/bool 声明；命名基本块；new、move、shared/mutable borrow、use、write、drop、布尔赋值、branch、jump、return。
- 严格 parser、带行列的输入错误、CFG、向后 liveness 固定点、向前 may 状态固定点、源位置诊断、生命周期点集和 DOT 导出。
- 同一语法的独立小步解释器，枚举未绑定的布尔输入，记录实际可达错误；JSON witness 包含源文件哈希、输入、节点路径和错误，可以重新校验。
- 文本与 JSON 报告；用户指定路径保存结果；保存后重开/replay；错误和预算状态都有稳定退出码。

## 关键语义决策

1. owner 是一个不可复制的资源槽，状态为 uninitialized/alive/moved/dropped；new 和 move 不能覆盖活着的目标。move 转移资源，不能在活跃借用存在时进行。shared 引用只读；mutable 引用允许 write；owner 的 write/drop/move 排斥任何活跃借用，owner 的 use 排斥 mutable 借用。
2. 默认 NLL 模型：引用在当前点活跃，当且仅当绑定存在且 CFG 中存在一条从该点出发、在重新定义或 drop 杀死它前会 use/write/drop 该引用的路径。这里的 CFG 包括语法分支，不做布尔路径精化。drop(ref) 是最后一次引用使用及显式释放。借用创建本身始终检查冲突，即使新引用以后不用。
3. `--lifetime lexical` 是**单函数作用域教学基线**，引用绑定保持到显式 drop/rebind/return。它不等价于历史 Rust 编译器的全部词法生命周期规则。
4. 静态分析把所有语法 CFG 边加入 may 合流。输入值及分支条件不会精化静态状态；因此报警仅为 `static_may`。只有独立解释器从 entry 按具体布尔值到达同一位置和错误，才附 `confirmed` witness。无见证不自动证明不可达。
5. 独立解释器不调用静态 liveness/transfer/diagnostic 实现。它用逐引用图搜索回答 use-before-def，用具体 owner/ref 状态执行指令。parser/CFG 数据结构可以共享。生命周期按 CFG 定义，避免截断 trace 把借用过早结束造成伪证据。
6. 解释器状态空间有限：控制点、布尔值、owner 状态、引用绑定。重复完整状态说明该具体输入的安全闭包已走完，但不证明终止。遇到 max_steps/max_states/input 枚举预算时标记 incomplete；即使未见错误，也不得声称无错或路径不可达。预算内发现的错误仍可重放。

## 算法和独立对照

静态 liveness：`OUT[n] = union(IN[s])`，`IN[n] = USE[n] union (OUT[n] - DEF[n])`；worklist 到固定点。所有权和引用绑定分别用有限集合；合流取并集，move/new/borrow/drop 用强更新；到固定点后独立扫描诊断，避免中间状态产生过期报警。

解释器：每个确定布尔输入按语义执行；NLL 活跃性是另一套图可达性搜索；只在执行到真实错误时产生 witness。按完整状态去重，记录已执行状态数、完成输入数、循环闭包与截断原因。重放重新执行，核对文件哈希、输入、路径、错误码，不信任 witness 的结论字段。

## V0 冻结探针

最大风险是把“引用声明仍在作用域内”当作“借用仍活跃”。先实现明确标识为废弃基线的微型词法检查，给它 last-use 后独占借用的已知答案，运行一次应失败，保留原始输出。成功标准：V1 NLL 接受该程序；词法基线拒绝；V1 在同一程序加入后续共享 use 后拒绝。V0 只检验此语义，不作为生产代码，不通过有意改坏生产实现制造阶段。

V1 验证矩阵：parser 源位置/错误；move 后 use；共享并存；独占冲突；借用期间 write/drop；rebind；分支相关性造成 may-only；loop back-edge 的 last-use；完整状态循环；预算截断；见证保存/篡改/源变化；生成小程序中所有具体错误都被 may 检出。对照结果只证明被测输入，不能替代正确性证明。

## CLI 表达与取舍

实际读取 Codex Designer 的 SKILL.md 与 design-methodology.md。CLI 无需强造四套视觉方向。采用诊断优先的文本布局：状态、静态/具体计数、`file:line:column`、原文和插入符、冲突借用来源、见证输入/路径、下一条可执行命令。`--details` 才显示 CFG 活跃集。纯文本不依赖颜色、终端宽度或 Unicode 图框；JSON 是稳定自动化接口，DOT 是可选精确图导出。未运行浏览器，不提供伪造截图。

## 质量与边界

不实现 Rust 语法、类型推导、函数、字段拆借、reborrow、lifetime 参数、析构、unsafe、多线程或指针别名。明确声明固定布尔有限控制模型及 syntactic CFG NLL，不宣称等价于 Polonius。文件上限、节点上限与探索预算防止意外资源耗尽。V2 由根代理安排独立评审，作者不自签。V3 候选是解释一条借用为何跨循环仍活跃的 use-path 证据，以及静态 may-only 的路径相关性解释，须由实际评审/实验选择。
