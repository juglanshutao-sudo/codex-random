# P04 独立问题与文献终审

**通过。** 评审人 /root/research_sources，审阅提交 `83cbc8ed`，2026-12-03 UTC。原登记的平移、节点内和节点间冲击结论获得支持。V2 已区分可买到复制现金流与实际选中复制面额；V3 对一族连续冲击给出了可达的一阶上界和分别全价计量的例子。

重跑 `python -B verify.py`、`python -B check_envelope.py` 和 `python -B reviews/sources-probe.py`。从 grid.csv 同曲线、同菜单、同幅度配对，64 个可比的留出凸起中 48 个关键期限策略的绝对盈余偏离更大。把 3 年零息债加进原四项逐期复制菜单后，复制仍可行，但最近等权解的 +100 bp 凸起产生 +2.358850 个现值基点；V2 已在说明、输出与两菜单算例分别列明。新图 A/B 采用相同尺度，对照两段凸起时的排序；C 给出能实际达到一阶界的节点间曲线，并标明变化单位。

复查 Ho 命题 1 的关键利率方向分解与 Redington 第 290 页关于一阶驻点及二阶稳定条件的脚注。V3 新证明把零端点、斜率受限的连续曲线缩至付款日和节点上的折线，目标在这些日期的利率变化上是线性的。分段增量受盒约束且和为零，故可用按段长加权的尾和中位数构造原始与对偶等值的解。斜率限制的单位为每年利率基点，盈余的一阶界以初始负债现值基点计，与 Ho 的局部方向导数定义一致。[Ho 原文与命题 1](https://www.scribd.com/document/728952429/Key-Rate-Durations-Measures-of-Interest-Rate-Risks) · [Redington 原文及脚注](https://www.cambridge.org/core/journals/journal-of-the-institute-of-actuaries/article/abs/review-of-the-principles-of-lifeoffice-valuations/42DE39108ADCAD8D476B8E633F8E606F)

30 个策略配置中有 28 个可行。重跑付款日水平变量 LP 与十进制定价核对，最大对偶差 5.684×10⁻¹⁴、全价差 2.615×10⁻¹²，单位均为现值基点。另独立枚举上倾覆盖菜单各区间增量顶点，每次选一段作闭合自由量，其余段取正或负斜率上限。对 L=0、7、25、35，三策略穷举最大值与证书相差至多 2.843×10⁻¹⁴ 个现值基点。关键期限策略对应的上界为 0、46.14577、164.80633、230.72886。各策略的最大值允许各自选冲击；曲线极值证明只覆盖一阶目标。默认两条证书方向的全价约 +164.818 与 −164.817，其它方向的非线性全价极值尚未求解。真实冲击概率、交易成本及仓位约束仍在试验之外。

从项目根目录运行 `python -B reviews/sources-final-check.py`。[独立顶点枚举](sources-final-check.py) · [本次实测](sources-final-output.txt) · [各配置交叉核对](../evidence/envelope-validation.json)
