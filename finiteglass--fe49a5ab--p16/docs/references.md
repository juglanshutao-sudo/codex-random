# 设计依据与参照

面向维护词法表或事件协议识别器的开发者。状态重命名、分裂合并和缺边会让逐行 diff 很难回答“识别的语言变了吗”。可观察的改善是交付可直接复放的最短反例，或判定整个语言等价，并把压缩结果追溯到旧状态。当前工作流从公开规范推导，未进行用户访谈。

2026-12-01 查阅以下公开材料。

| 参照与实际查看范围 | 从中选择的目标 | 可核对的实现及差距 |
| --- | --- | --- |
| [automata-lib DFA API](https://caleb531.github.io/automata/api/fa/class-dfa/)，查阅 allow_partial、to_complete、minify 条目 | 程序可直接重读最小机，明确补全语义 | 输入允许缺行缺边，输出全表及掉落状态名单。专注确定自动机与 token，未覆盖其语言代数、NFA 和图示 |
| [JFLAP 最小化教程](https://www.jflap.org/tutorial/fa/dfa2mindfa/index.html)，查阅教程索引的转换及树状分组步骤 | 让旧状态如何归并可查 | origin_map 列出每个原始状态及最终所属组，适合代码审查。JFLAP 的交互性体现在可以逐层解释拆分，本工具通过 JSON 保存最终证据 |
| [dk.brics.automaton BasicOperations](https://www.brics.dk/automaton/doc/dk/brics/automaton/BasicOperations.html) 与[最小化算法](https://www.brics.dk/automaton/doc/dk/brics/automaton/MinimizationOperations.html)，查阅最短接受/拒绝串及 Hopcroft 方法文档 | 差异必须给出真正的最短词；大机器上的细化效率值得测量 | 乘积 BFS 同时给出两条运行轨迹，零长度串可直接运算。字符区间压缩和通用正则表达式处理超出本工具的输入约定 |

实例按 [RFC 8259 §6](https://www.rfc-editor.org/rfc/rfc8259#section-6) 的十进制数词法自行编写。严格机、模拟改坏的机及其生成器均随附，数据完全可重建。没有复制上述程序的代码、数据集或图形资源。本工具对两个明确给定的 DFA 提供决策程序，不能据此证明任何特定解析器的完整实现合规。
