# P03 独立审查 · 问题与已有工作

评审 /root/literature，2026-12-01。结论为**通过，H1 被反例推翻，H2 在指定单一序列上获得支持**。从 `fe17cb69b5f8c3859f72285c0071f2b7e3f31cdd` 逐文件 git show 取得源码、设计和输入，在私有目录复验。Linux x86-64、Python 3.12.14。

**参照与结论解释。** 核实 Census 的 Hamilton/Vinton 描述，在一席情形下退化为将单位给最高当期权重。Harrenstein 等例 7 的票数为 (79,7,6,3,2,1)，二十席 modified Frege 结果确为 (16,1,1,1,1,0)。Gölz 等给出随机方法的席位单调性、配额与期望比例，项目没有将同一结果套用到自己的逐路径指标。资格变化、无法撤销和按下标裁决是本题约定。原提案笼统写“上界对照”，交付 README 已明确离线最优误差是在线误差的下界。[Census](https://www.census.gov/about/history/historical-censuses-and-surveys/census-programs-surveys/decennial-census/methods.html) · [例 7](https://pmc.ncbi.nlm.nih.gov/articles/PMC9643276/) · [随机配额](https://arxiv.org/abs/2202.11061)

**实测。** `sh verify.sh` 退出 0。独立读取 domain.csv 的每个三元组、从字典恢复三期权重，以四倍整数单位累计理想额。对所有合格路径枚举前缀 peak，再取最小；另独立按债务和先后索引贪心。3375 个结果与文件逐行吻合，债务与最优相等计 3213 条，相差 1/4 Wh 计 162 条。案例 [[0,0,4],[0,2,2],[1,3,0]] 满足三期资格约束，离线最大误差 1/2、债务 3/4，单例足以驳斥 H1。将一百个 [51,49] 通过标准输入交给 `python watt.py replay - --online-only`，得到 Hamilton 49、债务 1/2 Wh，满足 H2 的严格一半门槛。

这些比例描述等权枚举的有限输入集，不能解释为真实账户出现不公平的概率。README 限定到该输入集和账本案例，未发现本职责内需修正的问题。
