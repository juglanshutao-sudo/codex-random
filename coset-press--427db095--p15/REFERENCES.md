# 参照与输入来源

本批查阅于 2026-12-02 至 03 UTC。程序、演示及置换检验均在本项目中编写。未附上游手册、论文或 SymPy 源码。

| 参照 | 实际查阅或执行 | 对本项目的影响及差距 |
| --- | --- | --- |
| [GAP ITC 1.4 手册](https://docs.gap-system.org/pkg/itc/doc/manual.pdf) | 阅读 PDF 第 1.2、3.3 及 4 章相关小节。3.3 描述同一生成元出现两个目标后保存、合并旧行信息，并处理新出现的重合。 | 逐步事件使用稳定原号，最后才转成连续表号。ITC 的交互式策略选择和 XGAP 教学窗口比本 CLI 更灵活。本项目提供可移植 JSON 历史；未运行 XGAP。 |
| [SymPy 1.14，Finitely Presented Groups](https://docs.sympy.org/latest/modules/combinatorics/fp_groups.html) | 阅读 S₄ 表示、Coset Enumeration 和 CosetTable 小节；实际运行 1.14.0 的 relator_based 与 coset_table_based 两种策略，见 evidence/v0.txt。 | 借用文档中 S₄ 的数学表示作为真实回归样本，以四点置换另核对 96 格。SymPy 有两种成熟策略，本项目当前专用一套偏重可讲解性的前向策略。 |
| [Beetham、Campbell，《A note on the Todd-Coxeter coset enumeration algorithm》](https://doi.org/10.1017/S0013091500015790) | 阅读[出版社 PDF](https://www.cambridge.org/core/services/aop-cambridge-core/content/view/D6EFC0FFC3CDE6226FF7BD8D8D605598/S0013091500015790a.pdf/note_on_the_toddcoxeter_coset_enumeration_algorithm.pdf) 第 2 节 (i)–(iii)，并区分后续附加算法。 | 从基点扫描子群、从各行扫描关系，并为新行同时建立逆向边。本文另给从枚举提取子群表示的方法；本版只构造右陪集作用，不求子群的表示。 |

许可边界：数学关系、置换和示例输入由本项目自行转写。SymPy（BSD-3-Clause）仅作 V0 对照；Graphviz 仅用于将本项目生成的 DOT 转成示意图。日常运行、重放及 V1 测试均不加载第三方包。
