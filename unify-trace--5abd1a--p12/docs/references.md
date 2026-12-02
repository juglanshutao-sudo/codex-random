# 参照与需求

2026-12-01 对照了三份公开资料，使用场景来自编译课程中的类型约束求解与 Prolog 的有限项合一。未测量此工具的实际使用量。语法、例子、程序与测试由本项目编写，运行时无需外部服务。

| 参照 | 观察 | 本项目的取舍与验证 |
| --- | --- | --- |
| [Cornell CS3110 · Solving Constraints](https://courses.cs.cornell.edu/cs3110/2021sp/textbook/interp/unification.html) | 类型推导需要能实例化为所有其他解的最一般替换。 | 自由模型检查每条输出绑定，专门测试既解出等式却过度限制自由变量的伪证书。 |
| [SWI-Prolog · unify_with_occurs_check/2](https://www.swi-prolog.org/pldoc/man?predicate=unify_with_occurs_check%2F2) | 新产生的自包含绑定会形成循环项；文档另讨论输入中原已存在的环。 | 文本输入只有有限语法树，运行时追踪跨多次绑定形成的循环，残留自由参数也必须支持。 |
| [Bjørner 等 · Programming Z3，第 4.4 节](https://z3prover.github.io/papers/programmingz3.html) | 无解核能指出互不兼容的断言，极小核的每条断言均是必要条件。 | 源码行作为可删除单位，逐块尝试缩小，再用独立判定器检验每一行的必要性。输出另给局部项路径。 |
