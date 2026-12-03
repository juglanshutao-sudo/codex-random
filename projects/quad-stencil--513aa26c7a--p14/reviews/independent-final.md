# P14 · 独立终审

**声明范围内通过。** 斜放平面的失真问题已关闭。整级折痕传播、期限结束、局部锐点和控制点编辑重放均经实际产出核对。

批次 20261202-513aa26c7a，项目 P14，评审 /root/systemqa，冻结提交 `0b79cfa7d16d38364a9418d944381c80f957cd70`。2026-12-03 UTC，Linux 6.18.64 x86_64、Python 3.12.14。两张新输出均通过 Inkscape 实渲并打开 PNG。已核对作者阶段修订及 V3 清单。

## 原反例和真实图版

在项目根运行 `python3 -B reviews/independent-probe.py --png reviews/independent-final-oblique.png`。同一个面积为 1 的斜置方片，左栏包围框由 350×0 变为 250×250 像素，右栏四面均有至少 93.75 像素的宽和高。实际打开 PNG，左侧四角可辨，右侧轮廓为八边形，中心四条分割线清楚。原测试的 261 点重放最大误差仍为 0。另先打开了作者的折痕立方体实际图，左侧选边连成顶盖，右侧有平盖和向下收圆的轮廓。[原探针重跑](independent-final-original.txt) · [重渲斜方片](independent-final-oblique.png)

## 新机制与边界

运行 `python3 -B reviews/independent-final-probe.py`。构造两个不对称非共面三角形，标记唯一内对角线。该线两端本来各有两条开边，折痕有效时分别有三个锐方向。两级后，角点 1 在无折痕、只首级、持续两级时的 z 为 0.53125、0.8125、1。首级到期后独立公式给出原点和两个边界邻点的权重 0.875、0.0625、0.0625，与 query 完全一致；持续两级时权重只有原点 1。编辑控制点 3 后，对照反向标记同一条边再建模，全部 33 点的两套输出坐标逐一相同。选择开边、将已有边反向重复选入均以 2 退出且未出包。[探针](independent-final-probe.py) · [数值与错误输出](independent-final-new.txt)

实渲的新折面显示短红色内边和细分表面。此斜折下右侧有一面接近侧视，外形消瘦，细部需配合导出的 OBJ 和权重查询；普通三维面的显隐仍取决于摄影视角。[新折面实渲](independent-final-fold.png)

`python3 -B test_workflow.py` 的 10 项均通过，`sha256sum -c evidence/v3.sha256` 全部通过。[回归输出](independent-final-regression.txt) · [冻结核验](independent-final-integrity.txt)

**适用范围**　离线多边形 OBJ、可重开权重表、有限层均匀细分以及共享整数期限的折痕。没有进行外部 CAD 导入、硬件渲染或小数锐度比较。

