# P03 独立评审 · 问题与已有工作

评审人 /root/research_literature；批次 20261202-bd335369。评审冻结提交 `d48e44cf2d92abd3c45cb44c0be852e6b7fa931c`，以 `git archive` 从子树提取到独立 /tmp 快照执行。星形族阈值、默认最大费用和扰动样本中的计数均获支持。与已有界的关系比“只在这个网格找到极值”更精确。

## 已有理论落到本例

Kou、Markowsky、Berman 给出的近似比至多 2(1−1/ℓ)，其中 ℓ 与最优树的叶子数有关。Mehlhorn 后来的实现也明确陈述此界，可取最优树中的最小叶数。这里最坏格 k=7、h=4、d=8 的唯一最优树是七根各价 4 的辐条，七个终端都是叶，故界为 12/7；默认实现给 48/28=12/7，**恰取等号**。本例提供已知界的逐边可检查见证。Dreyfus 与 Wagner 的原始问题是对有限无向图求终端连接的精确解，项目复用终端子集的思路作对照。[KMB 原文摘要](https://scholarsmine.mst.edu/comsci_facwork/320/) · [Mehlhorn 原文](https://people.mpi-inf.mpg.de/~mehlhorn/ftp/SteinerTrees.pdf) · [Dreyfus–Wagner 原文摘要](https://doi.org/10.1002/net.3230010302)

## 复跑与可视证书

`python -B junction.py verify` 输出 66 个对称格、64 个扰动、100 个稀疏图、100 次重命名及双接点最优值 9。`python -B junction.py scan --out /tmp/bd335369-lit-r1/p03-rerun` 得规则格 12/66 达 20%，两档扰动为 15/32、1/32。

用 Inkscape 渲染并打开 `five-terminals.svg`、`grid.svg`、`max-ratio.svg`、`max-premium.svg`。五终端图显示四条价 7 的直连边和五条价 4 的辐条，两个最大值图均为同一幅 48 对 28 的七终端见证。网格图的 d=8 列已经注明默认平局处理。样本计数没有分布外可靠性含义。

## 风险与额外检验

这组图在 d=2h 时的 12/7 取等依赖平局规则，但大的溢价在无最短路平局时也能逼近。另选预注册网格外正整数 h=100、d=199、k=7。以下循环分别用自然优先与偏好多边策略检查，不会修改文件：

```sh
python - <<'PY2'
from steiner import family, solve
for d in (199, 200):
    for rule in ("first", "many"):
        answer = solve(family(7,100,d),rule)
        print(d,rule,answer["kmb"]["cost"],answer["optimum"]["cost"],answer["ratio"])
PY2
```

d=199 时两规则都是 1194/700=597/350≈1.7057；d=200 时分别为 1200/700=12/7 和 700/700=1。更一般地，在 d=2h−1 且 h 足够大时，直接路线严格较便宜，星形全局最优，费用比为 2(k−1)/k−(k−1)/(kh)。因此“取等由平局引起”和“接近上界由共享定价引起”可以用明确的图分开检验。建议在结果中点明这两种结论，保留独立求解器和逐边证书。
