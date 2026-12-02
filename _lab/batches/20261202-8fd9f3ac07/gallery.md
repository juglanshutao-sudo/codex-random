# 项目目录 · 20261202-8fd9f3ac07

按类别浏览。每项的运行命令、样例和适用边界见项目说明。

## 艺术与交互

### P11 · 窗后城

版画观众生成并收藏同一条街的日夜叙事组画。种子形态语法划分建筑立面，逐户规则控制跨时段灯窗。

**已通过独立复验**　[项目与运行说明](../../../night-facades--8fd9--p11/) · [演示](../../../night-facades--8fd9--p11/index.html) · [实图](../../../night-facades--8fd9--p11/evidence/v3/household-print.png) · [参照与依据](../../../night-facades--8fd9--p11/README.md) · [评审记录](../../../night-facades--8fd9--p11/../_lab/batches/20261202-8fd9f3ac07/reviews/P11/visual_review.md)

在项目目录运行 `python3 -m http.server 8011 --bind 127.0.0.1`。

## 完整游戏

### P10 · 断层对弈

双人或单人棋手选择切口争取最后合法一步。分裂棋堆、禁切约束和组合博弈证明性走法。

**已通过独立复验**　[项目与运行说明](../../../faultline-duel--8fd9--p10/) · [演示](../../../faultline-duel--8fd9--p10/index.html) · [实图](../../../faultline-duel--8fd9--p10/evidence/v3-desktop-strategy.png) · [参照与依据](../../../faultline-duel--8fd9--p10/docs/design.md) · [评审记录](../../../faultline-duel--8fd9--p10/../_lab/batches/20261202-8fd9f3ac07/reviews/P10/visual_review.md)

在项目目录运行 `python3 -m http.server 8000 --bind 127.0.0.1`。

### P15 · 水阶庭园

玩家规划水闸顺序以有限的蓄量灌满不同梯田。有向闸门一次均衡与限步状态搜索。

**已通过独立复验**　[项目与运行说明](../../../lockgarden--8fd9--p15/) · [演示](../../../lockgarden--8fd9--p15/index.html) · [实图](../../../lockgarden--8fd9--p15/evidence/v3-branch-desktop.png) · [参照与依据](../../../lockgarden--8fd9--p15/docs/design.md) · [评审记录](../../../lockgarden--8fd9--p15/../_lab/batches/20261202-8fd9f3ac07/reviews/P15/visual_review.md)

在项目目录运行 `python3 -m http.server 8015 --bind 127.0.0.1`。

## 实用软件

### P05 · 字幕断行尺

字幕编辑逐条检查并改排长台词。保持所有时间不变，按 Unicode 显示宽度和句法断点做约束换行，并列出超速与无法排入的提示。

**已通过独立复验**　[项目与运行说明](../../../cue-measure--8fd9--p05/) · [演示](../../../cue-measure--8fd9--p05/evidence/sintel/captions.vtt) · [参照与依据](../../../cue-measure--8fd9--p05/docs/charter.md) · [评审记录](../../../cue-measure--8fd9--p05/../_lab/batches/20261202-8fd9f3ac07/reviews/P05/workflow_review.md)

在项目目录运行 `python3 cue_measure.py examples/sintel-en.vtt output --width 33`。

### P06 · 卷页编目

数字馆藏制作员编排带转录的扫描卷册。映射页序及语言标签至 IIIF Presentation 3 画布与补充标注。

**已通过独立复验**　[项目与运行说明](../../../canvas-folio--8fd9--p06/) · [演示](../../../canvas-folio--8fd9--p06/demo/manifest.json) · [实图](../../../canvas-folio--8fd9--p06/evidence/mirador-west.png) · [参照与依据](../../../canvas-folio--8fd9--p06/CHARTER.md) · [评审记录](../../../canvas-folio--8fd9--p06/../_lab/batches/20261202-8fd9f3ac07/reviews/P06/workflow_review.md)

在项目目录运行 `python3 folio.py check demo`。

### P07 · 图幅落界

GIS 资料接收员核对扫描栅格的落位和反算像素。六参 world file 像素中心仿射映射、半格边界和可逆性诊断。

**已通过独立复验**　[项目与运行说明](../../../raster-footfall--8fd9--p07/) · [演示](../../../raster-footfall--8fd9--p07/evidence/footprint.png) · [实图](../../../raster-footfall--8fd9--p07/evidence/footprint.png) · [参照与依据](../../../raster-footfall--8fd9--p07/README.md) · [评审记录](../../../raster-footfall--8fd9--p07/../_lab/batches/20261202-8fd9f3ac07/reviews/P07/workflow_review.md)

在项目目录运行 `python3 footfall.py --image examples/tilted.png inspect`。

### P08 · 字模点验

嵌入式显示制作者检查目标界面文案能否由 BDF 字模完整渲染。解析字符编码和位图度量，按真实语料计算缺字、行进宽度与可视裁切。

**已通过独立复验**　[项目与运行说明](../../../glyph-ration--8fd9--p08/) · [演示](../../../glyph-ration--8fd9--p08/evidence/fixed-preview.png) · [实图](../../../glyph-ration--8fd9--p08/evidence/fixed-preview.png) · [参照与依据](../../../glyph-ration--8fd9--p08/docs/research.md) · [评审记录](../../../glyph-ration--8fd9--p08/../_lab/batches/20261202-8fd9f3ac07/reviews/P08/formats_review.md)

在项目目录运行 `python3 glyph_ration.py show evidence/fixed-v2.json`。

## 创作工具

### P09 · 钟楼谱局

钟乐编排者把换钟法记号和段落连接成可演奏的谱。place notation 相邻换位、触段编排及重复行真值验证。

**已通过独立复验**　[项目与运行说明](../../../tower-method--8fd9--p09/) · [演示](../../../tower-method--8fd9--p09/examples/classroom/practice.mp3) · [参照与依据](../../../tower-method--8fd9--p09/README.md) · [评审记录](../../../tower-method--8fd9--p09/../_lab/batches/20261202-8fd9f3ac07/reviews/P09/formats_review.md)

在项目目录运行 `python3 tower.py prove examples/plain.json`。

### P16 · 双目刻片

创作者从灰阶深度图制作可打印的随机点立体图。逐扫描线视差等价约束与遮挡检测。

**已通过独立复验**　[项目与运行说明](../../../stereofold--8fd9--p16/) · [演示](../../../stereofold--8fd9--p16/examples/pelagic-bell/sheet.pdf) · [实图](../../../stereofold--8fd9--p16/evidence/print-preview.png) · [参照与依据](../../../stereofold--8fd9--p16/docs/design.md) · [评审记录](../../../stereofold--8fd9--p16/../_lab/batches/20261202-8fd9f3ac07/reviews/P16/formats_review.md)

在项目目录运行 `python3 stereofold.py verify examples/pelagic-bell`。

## AI 工作流

### P12 · 轨迹校对台

轨迹研究者从有标签散步记录训练道路匹配器并复核含歧义观测。从标记轨迹学习噪声及转移参数，用 Viterbi 路径比较和修正后再训练。

**已通过独立复验**　[项目与运行说明](../../../trail-likelihood--8fd9--p12/) · [演示](../../../trail-likelihood--8fd9--p12/evidence/trail-review.png) · [实图](../../../trail-likelihood--8fd9--p12/evidence/trail-review.png) · [参照与依据](../../../trail-likelihood--8fd9--p12/SOURCES.md) · [评审记录](../../../trail-likelihood--8fd9--p12/../_lab/batches/20261202-8fd9f3ac07/reviews/P12/formats_review.md)

在项目目录运行 `python3 trail.py evaluate examples/public-drive.json evidence/public-model.json public-eval.json`。

## 工程与科研

### P01 · 编号尽头

统计学习者由抽到的无重复编号估计总体末号。有限均匀总体的最大次序统计量、无偏修正与精确覆盖区间，测试缺号和偏抽反例。

**已通过独立复验**　[项目与运行说明](../../../serial-horizon--8fd9--p01/) · [演示](../../../serial-horizon--8fd9--p01/evidence/coverage.png) · [实图](../../../serial-horizon--8fd9--p01/evidence/coverage.png) · [参照与依据](../../../serial-horizon--8fd9--p01/PROTOCOL.md) · [评审记录](../../../serial-horizon--8fd9--p01/../_lab/batches/20261202-8fd9f3ac07/reviews/P01/science_methods.md)

在项目目录运行 `python3 -B serial.py estimate 3 14 15`。

[science_methods](../../../_lab/batches/20261202-8fd9f3ac07/reviews/P01/science_methods.md) · [science_repro](../../../_lab/batches/20261202-8fd9f3ac07/reviews/P01/science_repro.md) · [science_sources](../../../_lab/batches/20261202-8fd9f3ac07/reviews/P01/science_sources.md)

### P03 · 并路电阻簿

电路学习者测量电阻网中单一路径近似何时失准。Kirchhoff 节点解、短路程串联近似与删边灵敏度，考察并联分流。

**已通过独立复验**　[项目与运行说明](../../../current-weave--8fd9--p03/) · [演示](../../../current-weave--8fd9--p03/evidence/bridge.json) · [参照与依据](../../../current-weave--8fd9--p03/PROTOCOL.md) · [评审记录](../../../current-weave--8fd9--p03/../_lab/batches/20261202-8fd9f3ac07/reviews/P03/science_methods.md)

在项目目录运行 `python3 -B weave.py measure examples/bridge.json`。

[science_methods](../../../_lab/batches/20261202-8fd9f3ac07/reviews/P03/science_methods.md) · [science_repro](../../../_lab/batches/20261202-8fd9f3ac07/reviews/P03/science_repro.md) · [science_sources](../../../_lab/batches/20261202-8fd9f3ac07/reviews/P03/science_sources.md)

### P04 · 重根清点

数值分析学习者查多项式中未变号的实根。比较固定网格变号扫描与精确有理 Sturm 计数、平方自由分解及区间隔离。

**已通过独立复验**　[项目与运行说明](../../../root-census--8fd9--p04/) · [演示](../../../root-census--8fd9--p04/results/stress.csv) · [参照与依据](../../../root-census--8fd9--p04/CHARTER.md) · [评审记录](../../../root-census--8fd9--p04/../_lab/batches/20261202-8fd9f3ac07/reviews/P04/science_methods.md)

在项目目录运行 `python3 -B census.py --coeffs=9,-6,1 --left=0 --right=1`。

[science_methods](../../../_lab/batches/20261202-8fd9f3ac07/reviews/P04/science_methods.md) · [science_repro](../../../_lab/batches/20261202-8fd9f3ac07/reviews/P04/science_repro.md) · [science_sources](../../../_lab/batches/20261202-8fd9f3ac07/reviews/P04/science_sources.md)

## 基础系统

### P02 · 寄存器普查

数据系统研究者估计流中不同元素数。固定寄存器预算比较原始 HLL 与线性计数修正并测哈希位宽碰撞。

**已通过独立复验**　[项目与运行说明](../../../sketch-census--8fd9--p02/) · [演示](../../../sketch-census--8fd9--p02/evidence/frontier.png) · [实图](../../../sketch-census--8fd9--p02/evidence/frontier.png) · [参照与依据](../../../sketch-census--8fd9--p02/SOURCES.md) · [评审记录](../../../sketch-census--8fd9--p02/../_lab/batches/20261202-8fd9f3ac07/reviews/P02/science_methods.md)

在项目目录运行 `python3 -B census.py estimate examples/ids.txt`。

[science_methods](../../../_lab/batches/20261202-8fd9f3ac07/reviews/P02/science_methods.md) · [science_repro](../../../_lab/batches/20261202-8fd9f3ac07/reviews/P02/science_repro.md) · [science_sources](../../../_lab/batches/20261202-8fd9f3ac07/reviews/P02/science_sources.md)

### P13 · 变迁可达簿

离散系统学习者寻找有界 Petri 网的死锁和最短见证。逐步使能判定、可达标识 BFS 与可回放反例。

**已通过独立复验**　[项目与运行说明](../../../token-reach--8fd9--p13/) · [演示](../../../token-reach--8fd9--p13/evidence/locks.svg) · [实图](../../../token-reach--8fd9--p13/evidence/locks.svg) · [参照与依据](../../../token-reach--8fd9--p13/docs/references.md) · [评审记录](../../../token-reach--8fd9--p13/../_lab/batches/20261202-8fd9f3ac07/reviews/P13/science_methods.md)

在项目目录运行 `python3 -m tokenreach basin examples/sorter.json`。

### P14 · 后缀书架

索引学习者对静态文本建压缩检索索引并定位子串。BWT、秩检查点与抽样后缀恢复。

**已通过独立复验**　[项目与运行说明](../../../bwt-shelf--8fd9--p14/) · [演示](../../../bwt-shelf--8fd9--p14/evidence/batch-demo.jsonl) · [参照与依据](../../../bwt-shelf--8fd9--p14/README.md) · [评审记录](../../../bwt-shelf--8fd9--p14/../_lab/batches/20261202-8fd9f3ac07/reviews/P14/formats_review.md)

在项目目录运行 `python3 shelf.py locate examples/cc0.bws Commons`。

