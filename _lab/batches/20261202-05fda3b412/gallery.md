# 05fda3b412 作品与实验

[批次报告与验收状态](report.md) · [题目、已有工作和实用需求](discovery.md)

游戏可在本机从仓库或批次解压目录启动。进入对应项目目录运行 `python -m http.server 3000 --bind 127.0.0.1`，用浏览器打开 `http://127.0.0.1:3000/`。实验、行业工具和离散系统的命令见各自说明。原 P16 的[两张立体声作品与五人盲听材料](attempts/two-passengers--05fda3--p16/README.md)也可单独下载。

## 四个可复算实验

### P01　错格积分

**已通过独立复验**。输入任意四个预选平移，构造它们共同漏掉的单位积分信号。

[运行和源码](../../../alias-quadrature--05fda3--p01/README.md) · [体验材料](../../../alias-quadrature--05fda3--p01/examples/common-blind.png) · [独立审查](../../../alias-quadrature--05fda3--p01/reviews/README.md)

![错格积分的实际输出](../../../alias-quadrature--05fda3--p01/examples/common-blind.png)

### P02　孔数反推

**已通过独立复验**。面积和边界点完全相同的 L 形和方框可以分别有零孔和一孔。

[运行和源码](../../../hole-census--05fda3--p02/README.md) · [体验材料](../../../hole-census--05fda3--p02/demo/partial-witnesses.json) · [独立审查](../../../hole-census--05fda3--p02/reviews/README.md)

![孔数反推的实际输出](../../../hole-census--05fda3--p02/demo/three-contours.png)

### P03　截圆的可辨识边界

**已通过独立复验**。选择补测的截圆分界，观察哪些粒径档的数量范围真正收窄。

[运行和源码](../../../section-urn--05fda3--p03/README.md) · [体验材料](../../../section-urn--05fda3--p03/examples/design/report.json) · [独立审查](../../../section-urn--05fda3--p03/reviews/README.md)

![截圆的可辨识边界的实际输出](../../../section-urn--05fda3--p03/examples/design/one-cut.png)

### P04　圆窗里的点

**已通过独立复验**。比较同密度均匀点和抖动格点，并分别测出取窗与取图的不确定度。

[运行和源码](../../../window-grain--05fda3--p04/README.md) · [体验材料](../../../window-grain--05fda3--p04/results/comparisons.csv) · [独立审查](../../../window-grain--05fda3--p04/reviews/README.md)

![圆窗里的点的实际输出](../../../window-grain--05fda3--p04/results/curves.png)

## 六种行业工作

### P05　错打复核台

**已通过独立复验**。在所有最优解释中追踪哪条原始打卡必然被使用。

[运行和源码](../../../punch-verdict--05fda3--p05/README.md) · [体验材料](../../../punch-verdict--05fda3--p05/examples/decision-certainty.txt) · [独立审查](../../../punch-verdict--05fda3--p05/reviews/README.md)

### P06　纸样反求色版

**已通过独立复验**。由色卡反求两张墨版，给生产作业打印包含实际配方的复测条。

[运行和源码](../../../ink-inverse--05fda3--p06/README.md) · [体验材料](../../../ink-inverse--05fda3--p06/examples/demo/contact.jpg) · [独立审查](../../../ink-inverse--05fda3--p06/reviews/README.md)

![纸样反求色版的实际输出](../../../ink-inverse--05fda3--p06/examples/demo/contact.jpg)

### P07　砂锥测点复核

**已通过独立复验**。将每笔校准的变动追溯到现场试孔，显示最影响干密度的称量。

[运行和源码](../../../cone-density--05fda3--p07/README.md) · [体验材料](../../../cone-density--05fda3--p07/demo/dispersion.txt) · [独立审查](../../../cone-density--05fda3--p07/reviews/README.md)

### P08　踏板配系编译

**已通过独立复验**。按有限踏板编译织谱并核对交织图，逐轮计算含首尾的脚程。

[运行和源码](../../../treadle-cover--05fda3--p08/README.md) · [体验材料](../../../treadle-cover--05fda3--p08/demo/tim-cycle/score.csv) · [独立审查](../../../treadle-cover--05fda3--p08/reviews/README.md)

### P09　里程平整度

**已通过独立复验**。按连续金车模型和双轮迹检查可疑路段；公开算例的 2,161 个窗口归并为 13 处事件。

[运行和源码](../../../profile-quartercar--05fda3--p09/README.md) · [体验材料](../../../profile-quartercar--05fda3--p09/examples/report.json) · [独立审查](../../../profile-quartercar--05fda3--p09/reviews/README.md)

### P10　掩星弦册

**已通过独立复验**。对实际掩星的两种局部投影逐个查候选；另可联立同一时钟的阳性接触和阴性曝光。

[运行和源码](../../../occultation-chords--05fda3--p10/README.md) · [体验材料](../../../occultation-chords--05fda3--p10/demo/projection/summary.json) · [独立审查](../../../occultation-chords--05fda3--p10/reviews/README.md)

![掩星弦册的实际输出](../../../occultation-chords--05fda3--p10/demo/chariklo/chords.svg)

## 五个可玩的解谜作品

### P11　废法成墙

**已通过独立复验**。推法条，为它废止后留下的墙预留通道。

[运行和源码](../../../statute-rubble--05fda3--p11/README.md) · [体验材料](../../../statute-rubble--05fda3--p11/index.html) · [独立审查](../../../statute-rubble--05fda3--p11/reviews/README.md)

![废法成墙的实际输出](../../../statute-rubble--05fda3--p11/docs/evidence/v3/A.png)

### P12　两盏灯的纸戏

**已通过独立复验**。折同一连体纸景，同时使两个投影成为指定的纸戏画面。

[运行和源码](../../../hinge-shadows--05fda3--p12/README.md) · [体验材料](../../../hinge-shadows--05fda3--p12/index.html) · [独立审查](../../../hinge-shadows--05fda3--p12/reviews/README.md)

![两盏灯的纸戏的实际输出](../../../hinge-shadows--05fda3--p12/docs/evidence/desktop.png)

### P13　方言失物处

**已通过独立复验**。用三地同源词挑出能区分两种祖形的证据，再预测留出词。

[运行和源码](../../../dialect-locker--05fda3--p13/README.md) · [体验材料](../../../dialect-locker--05fda3--p13/index.html) · [独立审查](../../../dialect-locker--05fda3--p13/reviews/README.md)

![方言失物处的实际输出](../../../dialect-locker--05fda3--p13/docs/evidence/v3/desktop-receipt.jpg)

### P14　余字回信

**已通过独立复验**。从一封信选出一首诗，余字仍要按原序构成另一封回信。

[运行和源码](../../../remainder-letter--05fda3--p14/README.md) · [体验材料](../../../remainder-letter--05fda3--p14/index.html) · [独立审查](../../../remainder-letter--05fda3--p14/reviews/README.md)

![余字回信的实际输出](../../../remainder-letter--05fda3--p14/docs/evidence/revision/desktop-editions.png)

### P15　绳图修复师

**已通过独立复验**。在固定钉阵之间逐片拨绳，保留穿越并恢复原轮廓。

[运行和源码](../../../peg-isotopy--05fda3--p15/README.md) · [体验材料](../../../peg-isotopy--05fda3--p15/index.html) · [独立审查](../../../peg-isotopy--05fda3--p15/reviews/README.md)

![绳图修复师的实际输出](../../../peg-isotopy--05fda3--p15/docs/evidence/v3-hint-desktop.jpg)

## 离散系统与证明

### P16　共闩九连环

**已通过独立复验**。三排五环长架在 3,500 次总展开预算内，用成对投影证得最短 61 拉；另附所有双排可达而联合不可达的反例。

[运行和源码](../../../linked-ring-latches--05fda3--p16/README.md) · [体验材料](../../../linked-ring-latches--05fda3--p16/demo/three-pairs.json) · [独立审查](../../../linked-ring-latches--05fda3--p16/reviews/README.md)
