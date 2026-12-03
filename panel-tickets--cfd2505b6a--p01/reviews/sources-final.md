# P01 · 研究评审 A · 最终复验

任务 20261202-cfd2505b6a，项目 panel-tickets--cfd2505b6a--p01，冻结提交 01dd1b7ecfb7fc2e2d0848bbf7da47ab3feca659。独立评审者 research_sources，未参与实现。2026-12-03，Linux x86_64，Python 3.12.14、SciPy 1.17.0。在 /tmp 用 git ls-tree 和 git show 提取冻结树后运行。

## 目标、对照与上一轮复核

对照前轮查阅的 NeurIPS 原文第 2、4 节，自由赋权最优、固定票号数的最优、所有合格团等权是三个可分别评估的量。V3 给出前两者之差，科研对照已经覆盖原文所讨论的有限均匀彩票损失。README 修正了个人概率的分母，列明 M 或 B；结构性零、小票册漏人和无合格团也已分开。比较目标始终是已报名的给定名册中最低个人机会，没有将合成图族频数解释作人口调查结果。[NeurIPS 原文](https://proceedings.neurips.cc/paper/2021/file/d7b431b1a0cc5f032399870ff4710743-Paper.pdf) · [Nature 原文](https://pmc.ncbi.nlm.nih.gov/articles/PMC8387237/)

## 运行和可以推翻结论的检查

`python panel.py examples/crossing.json -b 3` 得有限值 1/3，连续上下界同为 1/2、损失 1/6。`python panel.py examples/star.json -b 2` 得有限值 0，连续 1/3。星图中每次最多接纳一名轮值者，三人最小机会至多 1/3，三个团各取 1/3 达界。十人三席运行 `python panel.py examples/large.json -b 1` 得到 [1/4,3/10]，界未重合，文稿只报告区间。

独立用 csv.DictReader 和 Fraction 读取 evidence/graphs.csv，对每行 `allowed`、`committee_probabilities`、`person_prices_ABCD` 检查两组权重非负且和为一。逐人累计所在团概率并取最小值，逐团累计成员权重并取最大值，核对二者及减有限值后的损失。252 组全部相合，166 组损失为零，88 组具有结构性零，最大损失 1/2。任何一套见证不归一、界反向或其中一端与所报精确值不同都可推翻该行。另运行 `python compare_lp.py --out /tmp/rsacfd/lpfinal.csv`，48 组 HiGHS 结果与有理数吻合，重建文件经 cmp 与冻结原表相同。`python regression.py` 接受 4 份有效证书，拒绝 23 份篡改证书。

**判定**　原文定位、固定/连续对照、精确值和有限预算退化为区间的标注通过。剩余边界为小规模固定样本与求解预算，十人案例的连续真值未由项目精确证明。
