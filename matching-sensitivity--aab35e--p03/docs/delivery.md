# 资格调度台 · 交付与复验

撤销一条员工与岗位之间的资格，显示最多能保住几岗及最少几人需要换岗。

打开终端给出的调度台，对照六人单环与三对互换，分别撤掉原岗。

[演示或可用原件](../evidence/v3/structure-1280.png) · [验证材料](../evidence/structure.csv) · [源码与完整使用说明](../README.md)

## 运行

进入本项目目录运行。 浏览器打开终端给出的本地地址。

```sh
python3 serve.py
```

复验命令为 `python3 verify.py`。依赖及可选工具见项目 README。

## 范围与评审

采用无权二分图、单条资格撤销和给定原指派。多技能权重、工时和人员意愿未进入模型。

[问题与已有工作](../../_lab/batches/20261202-aab35e60dc/reviews/final-sources.md) · [方法与实现](../../_lab/batches/20261202-aab35e60dc/reviews/final-method.md) · [复现与反例](../../_lab/batches/20261202-aab35e60dc/reviews/final-replay.md)。初轮记录见 [V1 方法复核](../../_lab/batches/20261202-aab35e60dc/reviews/research-v1-method.md) · [V1 独立复算](../../_lab/batches/20261202-aab35e60dc/reviews/p03-replay.md) · [V1 文献与问题](../../_lab/batches/20261202-aab35e60dc/reviews/research-v1-sources.md)。

## 立项依据

[Tassa，Finding All Allowed Edges in a Bipartite Graph](https://arxiv.org/abs/1107.4711) · [NetworkX bipartite.matching 源码](https://networkx.org/documentation/stable/_modules/networkx/algorithms/bipartite/matching.html) · [SciPy maximum_bipartite_matching](https://docs.scipy.org/doc/scipy/reference/generated/scipy.sparse.csgraph.maximum_bipartite_matching.html)

[立项目标、三个参照与近题差异](brief.json) · [批次交付回执](../../_lab/batches/20261202-aab35e60dc/report.md)
