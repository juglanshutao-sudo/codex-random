# P01 对 P04 的问题与文献独审

**对象**为批次 20261202-0c9c263bc407 的 P04 V1，主负责人指定快照 ac398af。独审者 /root/p01 未参与 P04 实现。运行 `sha256sum -c evidence/v1.sha256`，九项全通过。

Dobra、Fienberg 的摘要将问题限定为由已披露边际推求表格单元的整数锐界，文中没有替本项目证明一次查询策略优劣；README 正确注明此区别。[原始报告](https://www.stat.cmu.edu/tr/tr734/tr734.html) 。OR-Tools 定义供需、容量、费用及流守恒，足以支持运输建模；项目的独立实现仍由代码与小例核验。[官方示例](https://developers.google.com/optimization/flow/mincostflow) 。κ 定义与 scikit-learn 文档一致，机会项使用两组分别估计的标签边际，故边际固定且机会项小于 1 时可以单调转换命中数端点。[官方公式与 Cohen 1960 原始出处](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.cohen_kappa_score.html)

**独立核验。** 我用 `itertools.combinations_with_replacement(range(9), 6)` 枚举六份工单的全部无序格分配，仅保留样例边际与“常规→转介为零”。共四张可行表，命中数集合为 {1,2,4}。按行优先，九格补查后的最坏剩余宽度为 2,2,3,3,1,2,2,3,2。运行 `python3 -B run.py examples/desk.json --audit` 得到 κ 端点 −1/4 和 1/2，最大对角基线问第 0 格后宽度 2，问第 4 格后宽度 1，均符合独立结果。样例本身已是“结构零下仍总能用最大对角格”这一扩大主张的反例。

**需修正的表述。** PROTOCOL 的“若无严格改进则否定主动查核有增益”混淆了两种比较。225 个模糊边际可以靠一次查询完全解决，故和“不查”相比确有收益；784 对等宽的证据反驳的是“全格最优查询严格优于指定的最大对角基线”。README 主结果虽已限定无约束普查，却只说结构零仍需依据，漏报样例已测得的 2 对 1。建议保留原方案，在结果处补述两种参照、该结构零实例及证据边界。责任人为 P04。V1 对来源、整数端点与有限条件反驳通过，解释改进待复验。

**V3 复验通过。** 对 37435e3 的 `evidence/v3.sha256` 逐项复核成功。PROTOCOL 保留了原假设并在末尾明示，两种比较的参照分别为最大对角基线和完全不查。独立运行 `python3 -B run.py examples/desk.json --audit` 保持 1 至 4 个命中、基线最坏宽度 2、最优 1；运行同命令换用 `examples/structural-counterexample.json` 也得到总数 4、CC 最坏宽度 2、唯一最优为 BB 且宽度 1。README 将单结构零普查标明为事后探索，推论限制在所列的 3 类整数边际。原问题闭环。
