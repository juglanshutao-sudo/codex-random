# P04　文献问题终验

审查者 /root/demand。复验提交 `13228c6999a0ef9ee5d66637b69f4d839e1fdb68` 的全部 263 个工况，含 245 个预注册点、18 个边界和控制点，每个输入四种算法。运行 `python -B capacity.py sweep --out /tmp/capacity-review` 与 `python -B mesh.py --out /tmp/capacity-mesh-review.csv`，sweep.csv、summary.json、mesh.csv 三份重建结果分别与冻结版逐字节相同。

**全扫描的最大绝对误差。** 独立脚本读取 CSV 中的二进制浮点输入，用 100 位精度的双曲余切等价式重算。直接分式为 0.2307692307692308，仅修分子为 0.06923076923076922，二者均出现在 NTU=0.3、Cr 为 1 下方第一个浮点邻点。提前换极限法为 3.940798405208965×10⁻⁷，稳定法为 1.068778749953423×10⁻¹⁶。四个最大值及输入均与 all_worst 一致。原主网格的直接法最坏值仍为 0.10256410256410255。1024 段的单元热平衡计算对最近邻点给出 ε=0.230769230769231。[100 位复核脚本](literature-sweep.py) · [独立扫描输出](literature-all-v3.txt) · [ht 逆流公式](https://ht.readthedocs.io/en/latest/_modules/ht/hx.html#effectiveness_from_NTU)

**双边能量残差。** 在最近邻点，直接法的热负荷为 0 W，由其两个出口温度回算的残差也为 0 W；独立参照为 20,769.2307692308 W。将 263 个工况中有有限热容率的两侧输出温度按原浮点值精确提升到高精度，再分别重建热流，最大差为 1.94×10⁻¹¹ W，和导出残差因运算顺序产生的最大数值差为 5.33×10⁻¹² W。再运行 `python -B capacity.py point --ntu 1 --cr 1e-18`。稳定法得到 56,890.8503 W，冷侧应升温 3.79272×10⁻¹⁷ K，但舍入出口为 20 °C，cold_change_lost 为真，出口回算残差等于全部热负荷。这是温度表示精度造成的独立边界。[扫描记录](literature-all-v3.txt) · [主实验及边界](../../../../../capacity-limit--713f--p04/evidence/summary.json)

**范围与结论。** 原模型假设稳态、恒物性、单程绝热逆流且无相变。Cr=0 表示无限热容率一侧的数学极限。报告已清楚区分主网格、边界和全扫描最坏值，并给出相邻点和能量闭合的实际后果。原文献审查项已关闭。复验命令为 `python -B _lab/batches/20261202-713f199d/reviews/P04/literature-sweep.py /tmp/capacity-review`。[模型参照](https://bigladdersoftware.com/epx/docs/8-8/engineering-reference/heat-exchangers.html#plant-loop-fluid-to-fluid-heat-exchanger) · [首次审查](literature.md)
