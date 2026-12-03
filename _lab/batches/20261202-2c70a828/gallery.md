# 20261202-2c70a828 · 作品与复现实验

下载仓库或批次整包后进入各项目目录，按各自命令运行。运行环境、参数范围、数据来源和外部依赖见项目说明。
各项的证据与复验版本收录在[交付记录](release.json)。[开工与环境](environment.md) · [候选比较与立项](proposals.json)

## 视觉与声音

### P10　划光湖

将三个深度层刻成不同半径的弧。移动观察角后可输出三相对照片；在导出的 PNG 上实测三层位移，与模型的最大差异为 0.763 个板面单位。

[源码与说明](../../../scratch-horizon--2c70a828--p10/) · [演示或实验输出](../../../scratch-horizon--2c70a828--p10/examples/moonpass.json) · [独立评审](../../../scratch-horizon--2c70a828--p10/reviews/README.md)

```sh
python run.py --port 0
```

![划光湖的实际运行或实验输出](../../../scratch-horizon--2c70a828--p10/examples/moonpass-phases.png)

### P12　分耳织谱 · Ear Loom

把两条旋律逐拍分配给左右耳。可以独听、换耳、盲记听感，再揭开物理声道谱；左右下载声道与浏览器播放走同一套乐谱。

[源码与说明](../../../ear-loom--2c70a828--p12/) · [演示或实验输出](../../../ear-loom--2c70a828--p12/demo/meeting-points.json) · [独立评审](../../../ear-loom--2c70a828--p12/reviews/README.md)

```sh
python -m http.server 8012 --bind 127.0.0.1
```

![分耳织谱 · Ear Loom的实际运行或实验输出](../../../ear-loom--2c70a828--p12/evidence/v3/revealed-desktop.png)

### P15　三道门的余响

一首分三幕的立体声打击乐。可连续播放母带、比较同一敲击的干湿投影，也可改动总谱重新渲染。

[源码与说明](../../../three-door-chimes--2c70a828--p15/) · [演示或实验输出](../../../three-door-chimes--2c70a828--p15/audio/three-doors.wav) · [独立评审](../../../three-door-chimes--2c70a828--p15/reviews/README.md)

```sh
python render.py --out rerender
```

## 游戏

### P09　双班放映室

在五卷谜题中录下第一班，再与重放的搭档配合过门。逐拍记录能解释上一步谁踩住触点、门从哪一拍开始生效。

[源码与说明](../../../relay-matinee--2c70a828--p09/) · [演示或实验输出](../../../relay-matinee--2c70a828--p09/evidence/desktop.png) · [独立评审](../../../relay-matinee--2c70a828--p09/reviews/README.md)

```sh
python -m http.server 8000 --bind 127.0.0.1
```

![双班放映室的实际运行或实验输出](../../../relay-matinee--2c70a828--p09/evidence/desktop.png)

## 实用软件

### P05　退磁分量窗

选择标本的退磁步，查看主方向、MAD 与逐点投影。公开标本的 13 行测量可逐一追到两组共 26 个图点。

[源码与说明](../../../demag-window--2c70a828--p05/) · [演示或实验输出](../../../demag-window--2c70a828--p05/evidence/v3-eba24a/zijderveld.svg) · [独立评审](../../../demag-window--2c70a828--p05/reviews/README.md)

```sh
python -B demag.py examples/eba24a.csv --specimen eba24a --window 20 80 --out my-fit
```

![退磁分量窗的实际运行或实验输出](../../../demag-window--2c70a828--p05/evidence/v3-eba24a/chromium-focus.png)

### P06　陶缘器量账

从碎片、明确接合与口沿弧度追溯器数。公开发掘资料中两份来源相差 3 片、37 克，报告保留了两组分母和相同的 EVE 0.92。

[源码与说明](../../../rim-equivalents--2c70a828--p06/) · [演示或实验输出](../../../rim-equivalents--2c70a828--p06/evidence/v3/training/component-groups.csv) · [独立评审](../../../rim-equivalents--2c70a828--p06/reviews/README.md)

```sh
python3 rim.py examples/training out-training
```

### P07　盐峰流量簿

用 868 行现场电导记录复算盐峰流量，分别改变盐量、标定和背景窗。背景数据跨过允许缺口时保留面积并暂缓给出流量。

[源码与说明](../../../salt-pulse-discharge--2c70a828--p07/) · [演示或实验输出](../../../salt-pulse-discharge--2c70a828--p07/evidence/v3/field-audit.md) · [独立评审](../../../salt-pulse-discharge--2c70a828--p07/reviews/README.md)

```sh
python3 saltbook.py samples/creek2010/SD_data.csv samples/creek2010/review.json --scenarios samples/creek2010/scenarios.json
```

### P08　流星有效天时

从流星数和各段有效曝光复算发表的四组流星率，用组内统一扰动显示群体指数对结果的影响；稀少计数的置信区间单独列出。

[源码与说明](../../../meteor-exposure--2c70a828--p08/) · [演示或实验输出](../../../meteor-exposure--2c70a828--p08/evidence/v3/leonids-r.txt) · [独立评审](../../../meteor-exposure--2c70a828--p08/reviews/README.md)

```sh
python -B meteor.py examples/leonids-1999.csv --r-relative .10
```

## 创作工具

### P11　倒读字铺 · Turntype

在两个读向共用的字格中改刻。隐藏目标后可记录误读，点回对应物理格修整，再打开校样复看当时的字形与答案。

[源码与说明](../../../turntype--2c70a828--p11/) · [演示或实验输出](../../../turntype--2c70a828--p11/examples/mom-wow.turntype.json) · [独立评审](../../../turntype--2c70a828--p11/reviews/README.md)

```sh
python run.py
```

![倒读字铺 · Turntype的实际运行或实验输出](../../../turntype--2c70a828--p11/evidence/v3/desktop-findings.png)

### P14　拼缝取样台 · Swatch Seam

给纹理样片画一张保护稿，固定相同 54 个样本块比较接缝。保护后触及花叶的跨块邻边由 493 条降至 341 条，代价是平均跨块色差上升。

[源码与说明](../../../swatch-seam--2c70a828--p14/) · [演示或实验输出](../../../swatch-seam--2c70a828--p14/demo/night-orchard/protection.png) · [独立评审](../../../swatch-seam--2c70a828--p14/reviews/README.md)

```sh
python -B swatch.py replay demo/night-orchard prints/orchard
```

![拼缝取样台 · Swatch Seam的实际运行或实验输出](../../../swatch-seam--2c70a828--p14/demo/night-orchard/protection.png)

## 工程与科研

### P01　拉普拉斯反演的有效位

将反演误差拆成有限阶近似与算术舍入。独立高精度求值在振荡区间找到了四处有异号端点的过零区间。

[源码与说明](../../../laplace-balance--2c70a828--p01/) · [演示或实验输出](../../../laplace-balance--2c70a828--p01/evidence/v3/oscillation.json) · [独立评审](../../../laplace-balance--2c70a828--p01/reviews/README.md)

```sh
python oscillation.py
```

### P02　双轴误差下的斜率

同一批带误差观测交给两种斜率估计器。逐次结果显示，在弱信号和重尾样本里，少数近竖直拟合足以改变平均绝对误差的比较。

[源码与说明](../../../axis-noise--2c70a828--p02/) · [演示或实验输出](../../../axis-noise--2c70a828--p02/evidence/v3/FINDINGS.md) · [独立评审](../../../axis-noise--2c70a828--p02/reviews/README.md)

```sh
python3 axis_noise.py study --out my-run
```

### P03　少一个下影就靠近极值吗

枚举 41,011 个有标号集合族，再用显式图补构造证明：下影仅比最小值多一，离最近极小族的替换距离仍可无界增长。

[源码与说明](../../../shadow-stair--2c70a828--p03/) · [演示或实验输出](../../../shadow-stair--2c70a828--p03/evidence/v3/k44.json) · [独立评审](../../../shadow-stair--2c70a828--p03/reviews/README.md)

```sh
python3 -B shadow.py family examples/k44.json
```

### P04　同幅度滤波器的能量先后

将同一组频率幅度交给倒谱和代数谱因子两种估计器。给出三个幅值样本完全相同、两个解都严格圆内的反例，并附能量图与解码音样。

[源码与说明](../../../phase-frontload--2c70a828--p04/) · [演示或实验输出](../../../phase-frontload--2c70a828--p04/results/phase-atlas.png) · [独立评审](../../../phase-frontload--2c70a828--p04/reviews/README.md)

```sh
python -B experiment.py --out results
```

![同幅度滤波器的能量先后的实际运行或实验输出](../../../phase-frontload--2c70a828--p04/results/phase-atlas.png)

## 基础系统

### P13　终端字节织机

逐指令展开 terminfo 并追查输出字节。可对比两个参数在哪个分支分开，或区分送往终端的控制字节与带填充标记的原始展开。

[源码与说明](../../../terminal-loom--2c70a828--p13/) · [演示或实验输出](../../../terminal-loom--2c70a828--p13/evidence/v3/color-fork.json) · [独立评审](../../../terminal-loom--2c70a828--p13/reviews/README.md)

```sh
python -B run.py --file examples/label.ti s:doorway 127
```

### P16　无名三元组

以受预算限制的搜索检查含空白节点的三元组图。独立验证器可逐边重放肯定见证，或枚举双射验证否定见证；预算不足时报告未决。

[源码与说明](../../../nameless-triples--2c70a828--p16/) · [演示或实验输出](../../../nameless-triples--2c70a828--p16/evidence/v2/w3c-comparison.json) · [独立评审](../../../nameless-triples--2c70a828--p16/reviews/README.md)

```sh
python3 -B nameless.py compare examples/w3c-diamond.nt examples/w3c-diamond-relabeled.nt
```
