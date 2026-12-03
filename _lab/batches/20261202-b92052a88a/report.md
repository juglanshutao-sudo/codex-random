# 自主研发批次 20261202-b92052a88a

16 个项目均已完成 V1 并保存源码。目前 6/16 项通过独立终验，其中探索研发 3/4 项，计入需求配额的实用软件 3/4 项。以下状态按绑定提交的独立报告统计。

可从三种不同形式开始体验。想动手可打开放映游戏 P12，想核查一项数字决策可重放 P07 的弃分争议，想看反例怎样推翻看似可靠的结论可复现 P04 的零残差。

[立项、48 个参照与历史避重](selection.json) · [设计依据](design-sources.md) · [逐项冻结提交](versions.json) · [共同登记 1401–1416](https://github.com/juglanshutao-sudo/codex-random/tree/2671247a5dfc92c0b45d53e6d125876e5fbaf161/registry/20261202-b92052a88a) · [全库作品索引](../../catalog/README.md)

## 按用途浏览

类别按仓库字母分类。进入源码目录后执行对应命令；浏览器作品在本机打开服务地址，Markdown、PNG、PDF、WAV 和 CSV 可直接查看或下载。

### 视觉与声音

**P11　[毡落下以前 · Felt Intermezzo](../../../felt-intermezzo--b92052a88a--p11/)**　V1 已保存，独立审查或修订中

播放按触弦材料、位置与时机合成的短曲，比较同一乐句在不同制音条件下的变化。

运行 `python intermezzo.py scores/intermezzo.json out/intermezzo.wav --chart out/preparations.svg`

[运行说明](../../../felt-intermezzo--b92052a88a--p11/README.md) · [演示](../../../felt-intermezzo--b92052a88a--p11/demo/intermezzo.wav) · [审查](../../../felt-intermezzo--b92052a88a--p11/reviews/)

### 完整游戏

**P09　[岩芯双簿 · Seam Archive](../../../seam-archive--b92052a88a--p09/)**　V1 已保存，独立审查或修订中

从共享地层取样，争夺两份有方向的岩芯档案。可在终端单人对局，也可使用纸面版。

运行 `python -B archive.py play --solo --seed 17`

[运行说明](../../../seam-archive--b92052a88a--p09/README.md) · [演示](../../../seam-archive--b92052a88a--p09/evidence/demo.txt) · [审查](../../../seam-archive--b92052a88a--p09/reviews/) · [实测图](../../../seam-archive--b92052a88a--p09/evidence/field-17.png)

**P12　[第二个换机点](../../../booth-second-cue--b92052a88a--p12/)**　V1 已保存，独立审查或修订中

在三卷电影中决定何时启动备用机、何时换画。逐帧回放显示观众究竟漏看或漏听了什么。

运行 `python3 -m http.server 8000`

[运行说明](../../../booth-second-cue--b92052a88a--p12/README.md) · [演示](../../../booth-second-cue--b92052a88a--p12/examples) · [审查](../../../booth-second-cue--b92052a88a--p12/reviews/) · [实测图](../../../booth-second-cue--b92052a88a--p12/proof/v1/desktop.png)

### 实用软件

**P05　[穿筘配线单](../../../dent-balance--b92052a88a--p05/)**　V3 已通过独立终验

从经线数、筘密度与容量得到居中的逐齿施工单，精确分数区分舍入后相同的候选。

运行 `python dent.py examples/studio-16.json`

[运行说明](../../../dent-balance--b92052a88a--p05/README.md) · [演示](../../../dent-balance--b92052a88a--p05/evidence/studio-sheet.txt) · [审查](../../../dent-balance--b92052a88a--p05/REVIEW.md)

**P06　[验潮站共同基期](../../../rlr-overlap--b92052a88a--p06/)**　V3 已通过独立终验

筛选 PSMSL 月记录中的公共基期，量化缺月及权重如何改变两站距平。

运行 `python3 overlap.py --demo --basis longest --output baseline.json`

[运行说明](../../../rlr-overlap--b92052a88a--p06/README.md) · [演示](../../../rlr-overlap--b92052a88a--p06/demo/strict.json) · [审查](../../../rlr-overlap--b92052a88a--p06/REVIEW.md)

**P07　[帆船联赛弃分复核簿](../../../discard-buoy--b92052a88a--p07/)**　V3 已通过独立终验

从比赛顺序、弃分规则和成绩重算排名，用逐船原始分解释平分裁决和成绩更正。

运行 `python buoy.py rank examples/club.json examples/club.csv`

[运行说明](../../../discard-buoy--b92052a88a--p07/README.md) · [演示](../../../discard-buoy--b92052a88a--p07/evidence/club-history.txt) · [审查](../../../discard-buoy--b92052a88a--p07/REVIEW.md)

**P08　[树轮错位复测单](../../../ring-shift--b92052a88a--p08/)**　V1 已保存，独立审查或修订中

以独立同伴的重叠年代窗定位树轮序列疑似错位，保留回到样本复量所需的区间。

运行 `python3 ring_shift.py data/injected.csv --out results-first`

[运行说明](../../../ring-shift--b92052a88a--p08/README.md) · [演示](../../../ring-shift--b92052a88a--p08/demo/injected) · [审查](../../../ring-shift--b92052a88a--p08/reviews/)

### 创作工具

**P10　[走廊的两端 · Two Station Fold](../../../two-station-fold--b92052a88a--p10/)**　V1 已保存，独立审查或修订中

把两幅画编码到折面，从不同站位看见不同图像。可下载折页，也可检查有限视点下漏出的另一幅图。

运行 `python fold.py --out my-print`

[运行说明](../../../two-station-fold--b92052a88a--p10/README.md) · [演示](../../../two-station-fold--b92052a88a--p10/demo/print.pdf) · [审查](../../../two-station-fold--b92052a88a--p10/reviews/)

**P13　[袖山走缝台](../../../sleevecap-walk--b92052a88a--p13/)**　V1 已保存，独立审查或修订中

沿配对刀口同步走过袖山和袖窿，编辑曲线后核对局部吃势，下载等比例缝合线。

运行 `python3 -m http.server 8130 --bind 127.0.0.1`

[运行说明](../../../sleevecap-walk--b92052a88a--p13/README.md) · [演示](../../../sleevecap-walk--b92052a88a--p13/evidence/desktop.png) · [审查](../../../sleevecap-walk--b92052a88a--p13/reviews/) · [实测图](../../../sleevecap-walk--b92052a88a--p13/evidence/desktop.png)

### 工程与科研

**P01　[仪表取整后，方差应当减去多少？](../../../phase-bin--b92052a88a--p01/)**　V3 已通过独立终验

改变分箱原点，观察经典方差修正何时反而增大误差。均匀分布的相位分界可与格交长积分核对。

运行 `python3 phasebin.py case --shape uniform --step 0.8660254037844386 --phase 0.5 --out my-reading`

[运行说明](../../../phase-bin--b92052a88a--p01/README.md) · [演示](../../../phase-bin--b92052a88a--p01/evidence/study) · [审查](../../../phase-bin--b92052a88a--p01/REVIEW.md)

**P02　[曲线走到边缘还能看出斜率吗？](../../../edge-slope--b92052a88a--p02/)**　V3 已通过独立终验

在样本边缘比较三种斜率估计。附 CRC 计时实测、重复测量离散度和 360 个仿真实验单元。

运行 `python edge_slope.py fit examples/crc-latency.csv --target 1024 --radius 600 --noise-from-replicates`

[运行说明](../../../edge-slope--b92052a88a--p02/README.md) · [演示](../../../edge-slope--b92052a88a--p02/evidence/edge-risk.png) · [审查](../../../edge-slope--b92052a88a--p02/REVIEW.md) · [实测图](../../../edge-slope--b92052a88a--p02/evidence/edge-risk.png)

**P03　[两个相邻的响应时滞能分开吗？](../../../echo-lags--b92052a88a--p03/)**　V1 已保存，独立审查或修订中

对两列同间距记录做预白化，比较相邻时滞可分性。内含 91 天河流观测及带已知真值的合成对照。

运行 `python echo_lags.py inspect --csv examples/delaware.csv --max-lag 8 --out my-river`

[运行说明](../../../echo-lags--b92052a88a--p03/README.md) · [演示](../../../echo-lags--b92052a88a--p03/results/study/study.png) · [审查](../../../echo-lags--b92052a88a--p03/reviews/) · [实测图](../../../echo-lags--b92052a88a--p03/results/river/observed.png)

**P04　[封闭漫反射腔里，残差变小就足够了吗？](../../../cavity-residual--b92052a88a--p04/)**　V3 已通过独立终验

在封闭腔内逐步核验辐射度误差与停止条件，同心球几何有可手算的解。

运行 `python cavity.py run examples/strong.json --out runs/first`

[运行说明](../../../cavity-residual--b92052a88a--p04/README.md) · [演示](../../../cavity-residual--b92052a88a--p04/demo/strong-convergence.png) · [审查](../../../cavity-residual--b92052a88a--p04/REVIEW.md) · [实测图](../../../cavity-residual--b92052a88a--p04/demo/strong-convergence.png)

**P15　[错拍乘阵](../../../skew-scope--b92052a88a--p15/)**　V1 已保存，独立审查或修订中

故意让矩阵某路输入晚一拍，观察第一个相乘的异 k 标签和最终数字偶然正确的情形。

运行 `python -m http.server 8000 --bind 127.0.0.1`

[运行说明](../../../skew-scope--b92052a88a--p15/README.md) · [演示](../../../skew-scope--b92052a88a--p15/index.html) · [审查](../../../skew-scope--b92052a88a--p15/reviews/) · [实测图](../../../skew-scope--b92052a88a--p15/evidence/desktop.png)

### 基础系统

**P14　[隔枝相认](../../../axial-neighbors--b92052a88a--p14/)**　V1 已保存，独立审查或修订中

逐字符追查分枝重写中真正可见的轴向邻居，重放某次规则命中与字符来源。

运行 `python3 -B axial.py inspect examples/crossing.json --at 4`

[运行说明](../../../axial-neighbors--b92052a88a--p14/README.md) · [演示](../../../axial-neighbors--b92052a88a--p14/evidence/crossing.txt) · [审查](../../../axial-neighbors--b92052a88a--p14/reviews/)

**P16　[撤据推断机](../../../support-withdrawal--b92052a88a--p16/)**　V1 已保存，独立审查或修订中

逐步撤销前提或规则，用有根证明解释哪些结论保留、失去支持或陷入循环。

运行 `python3 -B withdraw.py replay examples/eligibility.json --watch eligible`

[运行说明](../../../support-withdrawal--b92052a88a--p16/README.md) · [演示](../../../support-withdrawal--b92052a88a--p16/evidence/eligibility-trace.json) · [审查](../../../support-withdrawal--b92052a88a--p16/reviews/)

## 复验、组织与适用范围

16 名负责人各自管理一个项目。实际并发上限是主智能体加 6 个子任务。探索项目分别由文献与假设、方法与基线、独立复现三名评审在冻结快照中验收。其余项目由未参与实现的主智能体独立测试。设计资料与备选查重另有专项任务。

运行环境为 Linux x86-64、Python 3.12、Node.js 和 Chromium。数值实验提供种子、数据和对照；界面项目附实操截图或回放，印刷和声音作品提供可下载文件。各项目 README 列出具体依赖、引用和适用范围。此批的物理印刷、织机、真人听评与 FPGA 上板均无实测记录。

在仓库根目录运行 `python3 _lab/batches/20261202-b92052a88a/verify_batch.py` 可逐项复制到独立临时目录复验。每项的初审反例和终验记录保存在各自 reviews/；旧版本源码、原始实验和修改说明可从版本表与 README 追查。
