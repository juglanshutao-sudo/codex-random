# 一手参照与需求依据

实际读取日期：2026-12-02。以下均通过网页工具打开正文；没有宣称运行 rustc 或 Polonius。仅借鉴公开规则和概念，源码由本项目独立实现，无复制外部代码。

| 一手来源 | 实际阅读范围与发现 | 本项目采用 | 保留差距 |
|---|---|---|---|
| [The Rust Programming Language §4.2](https://doc.rust-lang.org/book/ch04-02-references-and-borrowing.html) | 共享/可变借用、E0499/E0502 示例、last-use 后重新借用、悬垂引用与规则总结 | NLL/词法对照；借用来源与冲突位置同时显示 | 仅自定义 IR，无 Rust 字符串、函数及 lifetime 类型规则 |
| [Rust Compiler Development Guide: MIR borrow check](https://rustc-dev-guide.rust-lang.org/borrow-check.html) | 检查职责、MIR 简化、基于 CFG 的非词法生命周期、dataflow/region/diagnostic 阶段 | parser/CFG、独立固定点和诊断阶段；move/init/borrow 规则 | 无 MIR 导入、region inference 或 rustc 兼容性 |
| [Polonius: Loan analysis](https://rust-lang.github.io/polonius/rules/loans.html) | loan issue/kill/invalidate；沿 CFG 依 liveness 传播；live loan 的 invalidation 是错误；LocationInsensitive 产生 potential errors | loan id/借用点/活跃点集；保守可能错误不能直接冒充可执行 witness | 不是 Polonius 实现；没有 origin subset/placeholder/跨函数约束 |
| [Polonius 官方仓库 README](https://github.com/rust-lang/polonius) | 文档说明其用于实验，rustc 有自身实现；算法选择、facts 生成、tuple 输出 | 可读报告、JSON、独立解释器对照 | 未运行 Rust/nightly；工具链在本环境不可用 |

另打开过 [Polonius liveness 页面](https://rust-lang.github.io/polonius/rules/liveness.html)，正文明确尚未描述规则，因此**没有**把它当作已阅读算法依据。

## 需求观察与推断

1. Rust Book 专门解释 mutable/immutable 重叠为何报错以及最后一次使用的作用，并指出学习者容易在此困惑。这是学习场景的直接文档证据。本工具把这些规则展开成逐点状态；能否提升学习效率仍未被用户研究验证。
2. rustc-dev-guide 把数据流、region 计算、诊断分为多个阶段，表明“报错位置”背后有不可直接看到的控制流事实。把 CFG、活跃集和诊断一起输出是面向教学/调试的设计推断，不是官方功能请求。
3. Polonius README 直接介绍 facts、算法比较、`--show-tuples` 的实验流程。本项目借鉴可审计输出与参考解释器对照，但用更小的独立语言降低入门所需环境；不声称满足生产 Rust 开发全部需求。

## 许可与署名

- Rust Book 源项目以 MIT/Apache-2.0 双许可发布（[源仓库](https://github.com/rust-lang/book)）；此处链接与概念性归纳，没有复制文本或源代码。
- Polonius 官方仓库提供 MIT 与 Apache-2.0 许可；本项目不包含其源码。
- rustc-dev-guide 的[官方仓库](https://github.com/rust-lang/rustc-dev-guide)显示 MIT/Apache-2.0 双许可（LICENSE-MIT 与 LICENSE-APACHE）；未复制正文或实现，最终分发不包含其正文。先尝试的旧 `/blob/master/LICENSE` 地址不可读取，随后实际打开当前仓库核对。
- Codex Designer `feat/codex-wish-native` 是本次实际读取的工作方法来源（MIT），未复制模板或脚本到本项目。

本项目的新贡献是这个独立 DSL、解释性 CLI、明确分离的 may 报警与可重放具体执行证据，不是发明借用检查、数据流固定点或 NLL。
