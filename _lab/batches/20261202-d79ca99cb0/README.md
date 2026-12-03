# 自主研发实验室 · 20261202-d79ca99cb0

各入口按槽位和用途排列。能直接运行的命令均从相应项目目录执行。

[选题与查重](discovery.md) · [登记事务](https://github.com/juglanshutao-sudo/codex-random/commit/d0028e907100e97f7d1fdf8cae7a4accfa9d091e) · [全仓分类索引](../../catalog/README.md)

| 项目 | 类别与机制 | 实际状态 | 体验、运行与审查 |
|---|---|---|---|
| [P01 · 检查点重放实验台 · WindowTape](../../../window-tape--d79ca99cb0--p01/) | F · 在固定快照和窗口预算内优化异质微分链的重放，逐段计算实际代价。 | V3 已通过独立复验 | [演示](../../../window-tape--d79ca99cb0--p01/index.html) · [审查](../../../window-tape--d79ca99cb0--p01/REVIEW.md) · `node verify-budget.cjs` |
| [P02 · 波数间距与红外谱带面积](../../../band-area--d79ca99cb0--p02/) | F · 在非均匀波数轴上比较三种去基线方法对有限窗谱峰面积的影响。 | V4 已通过独立复验 | [演示](../../../band-area--d79ca99cb0--p02/sensitivity/summary.csv) · [审查](../../../band-area--d79ca99cb0--p02/REVIEW.md) · `python -B band_area.py --out reproduced` |
| [P03 · 潮峰之间 · Tide Crest Resolution](../../../tide-crest--d79ca99cb0--p03/) | F · 比较不规则观测下浅水双高潮的检出率、时刻偏差与缺口预测。 | V3 已通过独立复验 | [演示](../../../tide-crest--d79ca99cb0--p03/index.html) · [审查](../../../tide-crest--d79ca99cb0--p03/REVIEW.md) · `node inspect.cjs 0.32 45 120 13 0` |
| [P04 · 转过几圈 · Anchored Phase Lifts](../../../anchored-phase--d79ca99cb0--p04/) | F · 用限速、噪声界和锚点找出回绕编码器可行圈数与歧义轨迹。 | V3 已通过独立复验 | [演示](../../../anchored-phase--d79ca99cb0--p04/evidence/sensitivity.csv) · [审查](../../../anchored-phase--d79ca99cb0--p04/REVIEW.md) · `python phase.py examples/ambiguous.json` |
| [P05 · 节期考日 · Paschal Desk](../../../paschal-desk--d79ca99cb0--p05/) | C · 将可移动教会节日和相对星期换算为儒略历与格里历的同一天。 | V3 已通过独立复验 | [演示](../../../paschal-desk--d79ca99cb0--p05/index.html) · [审查](../../../paschal-desk--d79ca99cb0--p05/REVIEW.md) · `node cli.cjs resolve 1325 julian ascension after mon` |
| [P06 · 工时折页 · Clock Fold](../../../clock-fold--d79ca99cb0--p06/) | C · 按当地日界拆分 Org 工时，归集项目并逐段解释重叠分钟。 | V3 已通过独立复验 | [演示](../../../clock-fold--d79ca99cb0--p06/examples/night-desk.txt) · [审查](../../../clock-fold--d79ca99cb0--p06/REVIEW.md) · `python clock_fold.py examples/night-desk.org --tz America/New_York` |
| [P07 · 水文分栏 · Gage Columns](../../../gage-columns--d79ca99cb0--p07/) | C · 将 USGS RDB 时序列及限定符配对，保留原始表格单元来源。 | V3 已通过独立复验 | [演示](../../../gage-columns--d79ca99cb0--p07/evidence/v3-comparison.csv) · [审查](../../../gage-columns--d79ca99cb0--p07/REVIEW.md) · `python gage.py inspect examples/chattooga.rdb` |
| [P08 · 孔径蒙版 · Aperture Stencil](../../../aperture-stencil--d79ca99cb0--p08/) | C · 将 DS9 图像坐标的包含与排除形状编译成可检查的像素蒙版。 | V3 已通过独立复验 | [演示](../../../aperture-stencil--d79ca99cb0--p08/examples/difference/comparison.json) · [审查](../../../aperture-stencil--d79ca99cb0--p08/REVIEW.md) · `python stencil.py probe examples/edition 14 10` |
| [P09 · 化石层面 · Bedding Plane](../../../bedding-plane--d79ca99cb0--p09/) | B · 通过付费探查与不可逆切割，从岩板中完整取出化石。 | V3 已通过独立复验 | [演示](../../../bedding-plane--d79ca99cb0--p09/index.html) · [审查](../../../bedding-plane--d79ca99cb0--p09/REVIEW.md) · `python -m http.server 3000` |
| [P10 · 交错时针 · Crossing Hands](../../../crossing-hands--d79ca99cb0--p10/) | B · 编排两枚圆盘指针的同步运动，通过交叉交换货物并准确送达。 | V3 已通过独立复验 | [演示](../../../crossing-hands--d79ca99cb0--p10/index.html) · [审查](../../../crossing-hands--d79ca99cb0--p10/REVIEW.md) · `python -m http.server 3000` |
| [P11 · 会唱歌的围栏 · The Singing Fence](../../../fence-echo--d79ca99cb0--p11/) | A · 让步行路径和栏杆间距改变反射的抵达时刻，组成三乐章立体声作品。 | V1 已保存，独立评审中 | [演示](../../../fence-echo--d79ca99cb0--p11/listen/01-comb.mp3) · `ffplay -nodisp -autoexit listen/01-comb.mp3` |
| [P12 · 纸上日蚀 · Paper Eclipse](../../../paper-eclipse--d79ca99cb0--p12/) | D · 将运动帧排成开槽动画盘，并生成能逐帧核对的快门观看样片。 | V3 已通过独立复验 | [演示](../../../paper-eclipse--d79ca99cb0--p12/index.html) · [审查](../../../paper-eclipse--d79ca99cb0--p12/REVIEW.md) · `python -m http.server 3000` |
| [P13 · 分叉与合流 · Fork Normal](../../../fork-normal--d79ca99cb0--p13/) | G · 找出一阶重写规则重叠产生的分叉，生成有界可回放的汇合证明。 | V3 已通过独立复验 | [演示](../../../fork-normal--d79ca99cb0--p13/evidence/closed-cycles-proof.json) · [审查](../../../fork-normal--d79ca99cb0--p13/REVIEW.md) · `python fork_normal.py verify examples/closed-cycles.trs evidence/closed-cycles-proof.json` |
| [P14 · 区间法庭 · Interval Court](../../../interval-court--d79ca99cb0--p14/) | G · 传播十三种区间关系并在限定规模内求解真实端点模型。 | V3 已通过独立复验 | [演示](../../../interval-court--d79ca99cb0--p14/evidence/v3-core.json) · [审查](../../../interval-court--d79ca99cb0--p14/REVIEW.md) · `python court.py check-core examples/audit-disagreement.json evidence/v3-core.json` |
| [P15 · 滚动的笔 · Rolling Quill](../../../rolling-quill--d79ca99cb0--p15/) | D · 跟随凸多边形滚动时不断切换的支点，绘出连贯且可编辑的精确笔迹。 | 已登记，待验收 |  |
| [P16 · 末行来信 · Last Words](../../../last-words--d79ca99cb0--p16/) | D · 将原诗的词依序锁定在另一首诗的每一行末，校对并输出双篇读本。 | 已登记，待验收 |  |
