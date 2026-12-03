# 作品、实验与运行入口

每项的运行命令从项目自己的目录执行。图版、实验数据、可玩的界面和独立评审随对应源码保存。

## 视觉与交互

### P11 · [粉孔转印图版](../../../powder-cartoon--713f--p11/)

曲线等弧长刺孔、纸面偏移与粉末扩散叠印，形成逐工序图版三联

当前状态：V3 已通过独立复验。

```sh
python3 -m http.server 8011 --bind 127.0.0.1
```

[体验与演示](../../../powder-cartoon--713f--p11/index.html) · [独立审查](../../../powder-cartoon--713f--p11/../_lab/batches/20261202-713f199d/reviews/P11/final.md) · [评审原始依据](reviews/P11/)

### P12 · [线轴幻盘](../../../twine-disc--713f--p12/)

沿绳轴对正正反图、按旋转相位投影与有限曝光积累，导出真实动画与可剪印盘

当前状态：V3 已通过独立复验。

```sh
python atelier.py all --out replay
```

[体验与演示](../../../twine-disc--713f--p12/output/tide-post.mp4) · [独立审查](../../../twine-disc--713f--p12/../_lab/batches/20261202-713f199d/reviews/P12/final.md) · [评审原始依据](reviews/P12/)

### P16 · [最后一块版](../../../last-block--713f--p16/)

不可逆存留掩模、逐层叠印与套印偏移，通过阶段试样展示被后续刻除的色层

当前状态：V3 已通过独立复验。

```sh
python3 -m http.server 8016 --bind 127.0.0.1
```

[体验与演示](../../../last-block--713f--p16/index.html) · [独立审查](../../../last-block--713f--p16/../_lab/batches/20261202-713f199d/reviews/P16/final.md) · [评审原始依据](reviews/P16/)

## 游戏

### P10 · [隔石跳棋](../../../gap-jump--713f--p10/)

合法开局后同向连跳可中止，带残局推演、可复盘走谱及可重复的对手

当前状态：V3 已通过独立复验。

```sh
python3 -m http.server 8010 --bind 127.0.0.1
```

[体验与演示](../../../gap-jump--713f--p10/index.html) · [独立审查](../../../gap-jump--713f--p10/../_lab/batches/20261202-713f199d/reviews/P10/final.md) · [评审原始依据](reviews/P10/)

## 实用软件

### P05 · [重测哪一段](../../../traverse-witness--713f--p05/)

用测段网络的回路闭合向量与删边证据区分候选错误和无法辨认的桥段

当前状态：V3 已通过独立复验。

```sh
python3 witness.py examples/lantern.svx
```

[体验与演示](../../../traverse-witness--713f--p05/evidence/junction-order.md) · [独立审查](../../../traverse-witness--713f--p05/../_lab/batches/20261202-713f199d/reviews/P05/final.md) · [评审原始依据](reviews/P05/)

### P08 · [返始排练路书](../../../score-awake--713f--p08/)

MusicXML反复栈、房号与D.S./Coda导航状态机，生成双向小节索引和错误见证

当前状态：V3 已通过独立复验。

```sh
python3 score_awake.py examples/two-endings.musicxml
```

[体验与演示](../../../score-awake--713f--p08/evidence/rehearsal.json) · [独立审查](../../../score-awake--713f--p08/../_lab/batches/20261202-713f199d/reviews/P08/final.md) · [评审原始依据](reviews/P08/)

## 创作工具

### P07 · [轮廓对位](../../../glif-correspondence--713f--p07/)

匹配兼容闭合轮廓及循环起点，保留曲线拓扑且将不唯一映射显式呈现

当前状态：V3 已通过独立复验。

```sh
python3 demo.py
```

[体验与演示](../../../glif-correspondence--713f--p07/evidence/ambiguity-review.html) · [独立审查](../../../glif-correspondence--713f--p07/../_lab/batches/20261202-713f199d/reviews/P07/final.md) · [评审原始依据](reviews/P07/)

### P09 · [双面试印台](../../../duplex-proof--713f--p09/)

翻边坐标反射、四角测量拟合与逐卡前后面几何复核

当前状态：V3 已通过独立复验。

```sh
python3 proof.py deck examples/deck.json --edge long --out my-cards
```

[体验与演示](../../../duplex-proof--713f--p09/demo/print-long/cards.pdf) · [独立审查](../../../duplex-proof--713f--p09/../_lab/batches/20261202-713f199d/reviews/P09/final.md) · [评审原始依据](reviews/P09/)

### P13 · [变格定弦谱台](../../../open-string-atlas--713f--p13/)

把实音和弦与指距、同弦互斥、跨指位换把代价联立分配并解释可达性

当前状态：V3 已通过独立复验。

```sh
python3 -B atlas.py examples/crosswind.json --out output
```

[体验与演示](../../../open-string-atlas--713f--p13/examples/folio/index.html) · [独立审查](../../../open-string-atlas--713f--p13/../_lab/batches/20261202-713f199d/reviews/P13/final.md) · [评审原始依据](reviews/P13/)

## 工程与科研

### P01 · [退水步长](../../../reservoir-step--713f--p01/)

比较端点梯形与分段常值精确解的段均出流、体积残差、非物理振荡阈值

当前状态：V3 已通过独立复验。

```sh
python3 -B reservoir.py --out run
```

[体验与演示](../../../reservoir-step--713f--p01/evidence/default/hydrograph.svg) · [独立审查](../../../reservoir-step--713f--p01/../_lab/batches/20261202-713f199d/reviews/P01/README.md) · [评审原始依据](reviews/P01/)

### P02 · [一个坏测点](../../../lag-contamination--713f--p02/)

以已知理论半变异的平稳剖面配对比较Matheron与Cressie–Hawkins抗异常能力

当前状态：V3 已通过独立复验。

```sh
python3 -B laglab.py experiment --out results
```

[体验与演示](../../../lag-contamination--713f--p02/evidence/run/curves.png) · [独立审查](../../../lag-contamination--713f--p02/../_lab/batches/20261202-713f199d/reviews/P02/README.md) · [评审原始依据](reviews/P02/)

### P03 · [褶皱罗盘](../../../fold-compass--713f--p03/)

三维旋转逐站点展平，扫描方向张量最大特征值与整站重抽，暴露层面同倾的退化

当前状态：V3 已通过独立复验。

```sh
python compass.py experiment --out replay
```

[体验与演示](../../../fold-compass--713f--p03/fold-compass.png) · [独立审查](../../../fold-compass--713f--p03/../_lab/batches/20261202-713f199d/reviews/P03/README.md) · [评审原始依据](reviews/P03/)

### P04 · [等容极限](../../../capacity-limit--713f--p04/)

同一浮点输入上比较直接逆流ε–NTU、平衡极限、expm1改写与高精度参照，定位误差地带

当前状态：V3 已通过独立复验。

```sh
python3 -B capacity.py sweep --out /tmp/capacity-replay
```

[体验与演示](../../../capacity-limit--713f--p04/evidence/capacity.png) · [独立审查](../../../capacity-limit--713f--p04/../_lab/batches/20261202-713f199d/reviews/P04/README.md) · [评审原始依据](reviews/P04/)

## 基础系统

### P06 · [判别式约化台](../../../discriminant-desk--713f--p06/)

用SL2整数基变换规范约化，回放变换并枚举负判别式的本原约化类

当前状态：V3 已通过独立复验。

```sh
python3 desk.py reduce 33 139 147
```

[体验与演示](../../../discriminant-desk--713f--p06/examples/reduction.json) · [独立审查](../../../discriminant-desk--713f--p06/../_lab/batches/20261202-713f199d/reviews/P06/final.md) · [评审原始依据](reviews/P06/)

### P14 · [整数格换基账本](../../../unimodular-ledger--713f--p14/)

整数行列幺模变换产生Smith标准形与左右变换证书，由证书提取整数解或整除障碍

当前状态：V3 已通过独立复验。

```sh
python3 ledger.py demo
```

[体验与演示](../../../unimodular-ledger--713f--p14/evidence/demo.txt) · [独立审查](../../../unimodular-ledger--713f--p14/../_lab/batches/20261202-713f199d/reviews/P14/final.md) · [评审原始依据](reviews/P14/)

### P15 · [禁模式排列工坊](../../../forbidden-orders--713f--p15/)

增量插入时裁剪新发生的经典模式，用索引子序列作可独立核验的包含证书

当前状态：V3 已通过独立复验。

```sh
python3 orders.py demo
```

[体验与演示](../../../forbidden-orders--713f--p15/evidence/demo.json) · [独立审查](../../../forbidden-orders--713f--p15/../_lab/batches/20261202-713f199d/reviews/P15/final.md) · [评审原始依据](reviews/P15/)
