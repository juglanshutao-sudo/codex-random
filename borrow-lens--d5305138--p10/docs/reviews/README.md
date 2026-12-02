# 独立评审状态

当前：**pending independent V2 review**。

作者 `/root/p10` 完成 V0/V1 和本地验证；没有给自己的项目签发独立通过。根代理负责确定被审源码提交、指派实际评审者、保存评审记录及复验结论。

建议评审用自己的 `.own` 输入，并实际执行：

- NLL last-use 与单作用域 lexical 基线差别；move/use/drop 和共享/独占访问规则。
- `may_only.own` 的静态合流错误不能成为 concrete witness。
- 循环回边中的活跃引用，状态闭包和预算耗尽的区别。
- source→JSON/DOT/witness 保存→重新打开→replay；更改输入、路径、源文件或错误码后拒绝。
- 静态 liveness worklist 与解释器图搜索没有复用同一核心实现；共同 parser/CFG 的边界。
- 读取 docs/semantics.md，确认用户得到的是自定义有限 IR 的结论，而非 Rust 或 Polonius 的完整检查。

视觉材料 `evidence/loop-conflict.png` 是实际 DOT 生成的 Graphviz 图；作者已看图自查。尚无独立视觉观察，不使用“截图验收通过”表述。
