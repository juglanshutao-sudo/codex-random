# 项目目录 · 20261202-8fd9f3ac07

按类别浏览。每项的运行命令、样例和适用边界见项目说明。

## 艺术与交互

### P11 · 窗后城

版画观众生成并收藏同一条街的日夜叙事组画。种子形态语法划分建筑立面，逐户规则控制跨时段灯窗。

**独立评审中**　[项目与运行说明](../../../night-facades--8fd9--p11/)

## 完整游戏

### P10 · 断层对弈

双人或单人棋手选择切口争取最后合法一步。分裂棋堆、禁切约束和组合博弈证明性走法。

**独立评审中**　[项目与运行说明](../../../faultline-duel--8fd9--p10/)

### P15 · 水阶庭园

玩家规划水闸顺序以有限的蓄量灌满不同梯田。有向闸门一次均衡与限步状态搜索。

**独立评审中**　[项目与运行说明](../../../lockgarden--8fd9--p15/)

## 实用软件

### P05 · 字幕断行尺

字幕编辑逐条检查并改排长台词。保持所有时间不变，按 Unicode 显示宽度和句法断点做约束换行，并列出超速与无法排入的提示。

**独立评审中**　[项目与运行说明](../../../cue-measure--8fd9--p05/)

### P06 · 卷页编目

数字馆藏制作员编排带转录的扫描卷册。映射页序及语言标签至 IIIF Presentation 3 画布与补充标注。

**独立评审中**　[项目与运行说明](../../../canvas-folio--8fd9--p06/)

### P07 · 图幅落界

GIS 资料接收员核对扫描栅格的落位和反算像素。六参 world file 像素中心仿射映射、半格边界和可逆性诊断。

**独立评审中**　[项目与运行说明](../../../raster-footfall--8fd9--p07/)

### P08 · 字模点验

嵌入式显示制作者检查目标界面文案能否由 BDF 字模完整渲染。解析字符编码和位图度量，按真实语料计算缺字、行进宽度与可视裁切。

**独立评审中**　[项目与运行说明](../../../glyph-ration--8fd9--p08/)

## 创作工具

### P09 · 钟楼谱局

钟乐编排者把换钟法记号和段落连接成可演奏的谱。place notation 相邻换位、触段编排及重复行真值验证。

**独立评审中**　[项目与运行说明](../../../tower-method--8fd9--p09/)

### P16 · 双目刻片

创作者从灰阶深度图制作可打印的随机点立体图。逐扫描线视差等价约束与遮挡检测。

**独立评审中**　[项目与运行说明](../../../stereofold--8fd9--p16/)

## AI 工作流

### P12 · 轨迹校对台

轨迹研究者从有标签散步记录训练道路匹配器并复核含歧义观测。从标记轨迹学习噪声及转移参数，用 Viterbi 路径比较和修正后再训练。

**独立评审中**　[项目与运行说明](../../../trail-likelihood--8fd9--p12/)

## 工程与科研

### P01 · 编号尽头

统计学习者由抽到的无重复编号估计总体末号。有限均匀总体的最大次序统计量、无偏修正与精确覆盖区间，测试缺号和偏抽反例。

**已通过独立复验**　[项目与运行说明](../../../serial-horizon--8fd9--p01/) · [演示](../../../serial-horizon--8fd9--p01/evidence/coverage.png) · [评审记录](../../../serial-horizon--8fd9--p01/../_lab/batches/20261202-8fd9f3ac07/reviews/P01/science_methods.md)

在项目目录运行 `python3 -B serial.py estimate 3 14 15`。

[science_methods](../../../_lab/batches/20261202-8fd9f3ac07/reviews/P01/science_methods.md) · [science_repro](../../../_lab/batches/20261202-8fd9f3ac07/reviews/P01/science_repro.md) · [science_sources](../../../_lab/batches/20261202-8fd9f3ac07/reviews/P01/science_sources.md)

### P03 · 并路电阻簿

电路学习者测量电阻网中单一路径近似何时失准。Kirchhoff 节点解、短路程串联近似与删边灵敏度，考察并联分流。

**已通过独立复验**　[项目与运行说明](../../../current-weave--8fd9--p03/) · [演示](../../../current-weave--8fd9--p03/evidence/bridge.json) · [评审记录](../../../current-weave--8fd9--p03/../_lab/batches/20261202-8fd9f3ac07/reviews/P03/science_methods.md)

在项目目录运行 `python3 -B weave.py measure examples/bridge.json`。

[science_methods](../../../_lab/batches/20261202-8fd9f3ac07/reviews/P03/science_methods.md) · [science_repro](../../../_lab/batches/20261202-8fd9f3ac07/reviews/P03/science_repro.md) · [science_sources](../../../_lab/batches/20261202-8fd9f3ac07/reviews/P03/science_sources.md)

### P04 · 重根清点

数值分析学习者查多项式中未变号的实根。比较固定网格变号扫描与精确有理 Sturm 计数、平方自由分解及区间隔离。

**已通过独立复验**　[项目与运行说明](../../../root-census--8fd9--p04/) · [演示](../../../root-census--8fd9--p04/results/stress.csv) · [评审记录](../../../root-census--8fd9--p04/../_lab/batches/20261202-8fd9f3ac07/reviews/P04/science_methods.md)

在项目目录运行 `python3 -B census.py --coeffs=9,-6,1`。

[science_methods](../../../_lab/batches/20261202-8fd9f3ac07/reviews/P04/science_methods.md) · [science_repro](../../../_lab/batches/20261202-8fd9f3ac07/reviews/P04/science_repro.md) · [science_sources](../../../_lab/batches/20261202-8fd9f3ac07/reviews/P04/science_sources.md)

## 基础系统

### P02 · 寄存器普查

数据系统研究者估计流中不同元素数。固定寄存器预算比较原始 HLL 与线性计数修正并测哈希位宽碰撞。

**已通过独立复验**　[项目与运行说明](../../../sketch-census--8fd9--p02/) · [演示](../../../sketch-census--8fd9--p02/evidence/frontier.png) · [评审记录](../../../sketch-census--8fd9--p02/../_lab/batches/20261202-8fd9f3ac07/reviews/P02/science_methods.md)

在项目目录运行 `python3 -B census.py estimate examples/ids.txt`。

[science_methods](../../../_lab/batches/20261202-8fd9f3ac07/reviews/P02/science_methods.md) · [science_repro](../../../_lab/batches/20261202-8fd9f3ac07/reviews/P02/science_repro.md) · [science_sources](../../../_lab/batches/20261202-8fd9f3ac07/reviews/P02/science_sources.md)

### P13 · 变迁可达簿

离散系统学习者寻找有界 Petri 网的死锁和最短见证。逐步使能判定、可达标识 BFS 与可回放反例。

**独立评审中**　[项目与运行说明](../../../token-reach--8fd9--p13/)

### P14 · 后缀书架

索引学习者对静态文本建压缩检索索引并定位子串。BWT、秩检查点与抽样后缀恢复。

**独立评审中**　[项目与运行说明](../../../bwt-shelf--8fd9--p14/)

