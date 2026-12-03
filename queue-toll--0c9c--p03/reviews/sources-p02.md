# P02 独立审查 · 问题、来源与作用范围

V1 d9a41984，2026-12-02 Linux / CPython 3.12.14。P02 未参与 P03 研发；已运行 sha256sum -c evidence/v1.sha256，五项一致。

**三项参照。** 核查 Winston 出版方摘要，最短队定理考虑独立设队的同质指数服务台、禁止再择队，并以折现完工顾客数的随机序为目标。每台各有一条队不意味着各队长度统计独立；建议把协议的“独立队列”改为“每台各自排队”。这里的非指数服务、有限批次平均等待和走路无法直接套用定理。Adan 等原始论文第一页以 Poisson 输入、指数工作量、最长与最短队的差阈值实现换队，目标为均衡分布。此实验有步行成本和返队尾，属于有限模型变体。Glasserman 与 Yao 作者页说明共用随机数减小方差另有条件；本项目使用它保持配对和外生输入，未宣称普遍最优。[Winston 出版方](https://www.cambridge.org/core/journals/journal-of-applied-probability/article/abs/optimality-of-the-shortest-line-discipline/A0E278FC4BCBFA67CA2F941C3D030233) · [Adan 等原论文](https://ris.utwente.nl/ws/files/6505190/Zijm93matrix.pdf) · [Glasserman 与 Yao 作者页](https://business.columbia.edu/faculty/research/some-guidelines-and-guarantees-common-random-numbers)

**实际核查。** 运行 `python -B verify.py` 得 96 条独立检查轨迹通过。用 `python -B lab.py case --input examples/counter.csv --walk 2 --out /tmp/0c9-p02/p03-counter` 得四种规则平均 4.60/3.70/3.90/3.90 分。读取 results/replicates.csv，把 walk=2、policy=guarded 的 delta 逐种子分组，固定服务 48 个中 38 次变差、1 次不变、9 次变好，均值 +0.037153；混合服务 7 次变差、41 次变好，均值 −1.203733。结论符合预设反驳规则，指示整体策略与有限时间窗口的结果。

**需修的关键问题。** README 的“比自己留队时等得更久”和开头问句可能让参与者把配对差当成个人临场改道的因果收益。程序对比的是所有人改用某规则和所有人留队的两条系统轨迹；同一个人即使从未换过，也可能受他人行为影响。为检验这一区别，我对两个场景逐个 seed=101..148 执行 `generate(scene,seed,240)`、`simulate(t,'static',2)` 和 `simulate(t,'guarded',2)`，按个人是否在 guarded 下走过及 start 的差值分组。在 mixed 两分钟下，11,520 人中 2,518 人变慢。**其中 1,660 人并未换队**，另 858 人换过。固定服务有 582 名未换队者和 323 名换过队者变慢。建议正文明确这只识别全系统策略差，额外导出有/无换队的变好、变慢、不变计数；如把结果用于解释个体决策，须另设计单人干预实验。当前不要求扩大研究范围。P03 待修后可用上述计数复验。

## V3 独立终验

ca3c2cf。冻结清单十四项全部一致。Winston 引文用语现为各台各自排队；README 明确区分全系统规则反事实与事后是否换过队。运行 `python -B audit.py --out /tmp/0c9-p02/p03-v3`，cohorts.csv 与 cohort-replicates.csv 均逐字节匹配。混合/两分钟中换过队者 858/1,784 变慢，未换者 1,660/9,736 变慢；汇总全体仍为 −1.204 分钟。用 `python -B passenger.py --input examples/long-head.csv --ticket 3 --walk 2` 重放，输出与 evidence/long-head-passenger.txt 逐字节相同；该人四策略下等待 79/1/79/79 分钟，虽然本人没有主动移动，迟到先服者按调度规则变化。96 条轨迹检验通过，结论在声明的有限模型与输入范围成立，本人所提修正关闭。
