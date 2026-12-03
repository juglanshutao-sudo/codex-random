# 运行前约定

本实验在终端逐解执行一个小型 Horn 子句程序。学习者可以在同一子句中移动一次 `!`，用源码行、调用号和候选编号解释答案顺序。最危险的错误是内部 cut 同时移除了调用者 pick 的备用子句。

预先手算的主例中，pick、first、color 各留下一个待试子句。cut 放在 color 之后应删除 color.blue、first.other，保留 pick.gold，得到 red、gold。移到 color 之前应保留 color.blue，得到 red、blue、gold。删掉 cut 得 red、blue、other、gold。如果 cut 后的条件与 red 不统一，仍不能回 first.other，应仅得 gold。

V0 用独立的三层候选栈检验两种边界语义。V1 交付文本解析器、变量刷新与合一、源码顺序搜索、逐解命令、带源码位置的剪枝事件、JSON 回放；用以上手算答案、无 cut 的独立关系枚举、可用时的 SWI-Prolog 裁判复核。无限左递归到预算时应显示 truncated 和已经发现的答案，不能报告穷尽。范围仅为平坦项，不处理算术、列表或高阶调用。
