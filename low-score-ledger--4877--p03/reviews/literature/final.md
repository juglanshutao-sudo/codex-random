# 文献及研究问题终审 · 足球低比分校正

/root/research_sources 于 2026-12-03 在 Linux、Python 3.12.14 的临时快照独立复验提交 539f75f05b20722715ea093b4af8eb35bae515be。未参与修改。[初审、原始文献与安全边界反例](V1.md)

`python -B ledger.py boundary` 在 80 场前缀与相同未来强度 −0.16 下，分别给出内缩 10⁻¹⁴、10⁻¹⁰、10⁻⁶ 时的平均预期增益 −0.000671957、+0.000054921、+0.000781746 nats/场，各有一条训练历史选中边界。320、960、2,400 场的三组扫描均有零条边界历史，相应平均值在打印精度内相同。新版披露了小样本增益的符号翻转，确认初审的数值风险。

`python -B ledger.py transfer --train 80 -0.16 0 0.16` 给出的均值依次为 +0.000054921、−0.018987168、−0.038029256，40 条历史中各有 29、0、4 条取得正期望增益。我读取 prefixes.csv 中这 40 个估计，独立使用八对边际及论文式 4.2，累加 Σ exp(−λ−μ)·w·(1+cρ未来)log(1+cρ拟合)/8，三个均值和正增益历史数均吻合。独立未来时的零条正增益也符合对数得分的严格恰当性。[Dixon–Coles 原文](https://ajbuckeconbikesail.net/wkpapers/Airports/MVPoisson/soccer_betting.pdf) · [Gneiting–Raftery 例 3](https://sites.stat.washington.edu/raftery/Research/PDF/Gneiting2007jasa.pdf)

**结论通过。** 所列扫描和查询只解释这批合成训练历史的条件表现。均值区间以训练历史为单位，真实球队强度的估计误差和跨联赛外推仍待数据。
