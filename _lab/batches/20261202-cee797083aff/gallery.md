# 作品与实验

批次 20261202-cee797083aff 的运行命令均从对应项目目录执行。

## 研究实验

### P01　发完牌还剩多少次序偏差？

按正向 Gilbert–Shannon–Reeds 模型，在每个标号排列上用逆位置序列的下降点数得到 a=2^k 次序概率。把质量分别投影到牌色串与每手指定颜色的张数，计算相对于均匀标号排列的对应总变差。

状态为独立终审通过。

```text
python3 -B riffle.py --deck RBRRBR --deal round --rounds 9 --tolerance 1/140
```

[源码与说明](../../../riffle-projection--cee797--p01) · [演示或结果](../../../riffle-projection--cee797--p01/examples/rebound.txt) · [独立审查](reviews/P01/README.md)

### P02　相同度数的二分图，匹配计数估计会差多少？

用独立随机正负符号替换邻接矩阵的非零项，取整数行列式平方估计永久量；以子集逐行 DP 求精确匹配数。对同阶二正则图扫描交替环数并独立计算矩。

状态为独立终审通过。

```text
python3 -B study.py --out run && python3 -B calibrate.py --run run
```

[源码与说明](../../../sign-permanent--cee797--p02) · [演示或结果](../../../sign-permanent--cee797--p02/evidence/v3/calibration.csv) · [独立审查](reviews/P02/README.md)

### P03　同样的请求频率会颠倒自组织列表的平均查找代价吗？

生成留在上次请求或按固定边际重新抽样的平稳序列，在同一请求上累计位置代价；小列表上按排列与上次请求联合状态作逐步概率递推，得到有限时域期望。

状态为独立终审通过。

![同样的请求频率会颠倒自组织列表的平均查找代价吗？](../../../list-inertia--cee797--p03/demo/principal/cost-gap.png)

```text
python3 -B reproduce.py
```

[源码与说明](../../../list-inertia--cee797--p03) · [演示或结果](../../../list-inertia--cee797--p03/demo/principal/summary.csv) · [独立审查](reviews/P03/README.md)

### P04　相同的分区边际能支持两种相反的组间差吗？

逐区以整数界 max(0,A+Y−N)≤x≤min(A,Y) 约束 A 组参与数；求全区加权率差的精确可达端点及各区端点表，再将按区参与率对 A 组占比的生态回归点估计与端点比较。

状态为独立终审通过。

```text
python3 margin_witness.py examples/decision.csv --plan 2 --weights --target=1/12
```

[源码与说明](../../../margin-witness--cee797--p04) · [演示或结果](../../../margin-witness--cee797--p04/evidence/v3/decision-k2.json) · [独立审查](reviews/P04/README.md)

## 资料处理

### P05　年轮样芯合成年表

按 Tucson RWL 固定列、系列 ID 和十年行拼接各芯的公历年份，识别宽度精度与终止标记。用每芯有效均值作水平基线，以比值标准化，按年用 Tukey 双权重位置估计合并，同时导出权重、算术平均对照和当年样芯深度。

状态为独立终审通过。

```text
python3 chronology.py influence demo 1183
```

[源码与说明](../../../ringwidth-chronology--cee797--p05) · [演示或结果](../../../ringwidth-chronology--cee797--p05/evidence/influence-1183.txt) · [独立审查](reviews/P05/README.md)

### P06　棋谱重复局面取证

按合法着法重放主线，为每个半回合按棋子布局、行棋方、有效易位权和合法吃过路兵可能性构造等价键，登记从初始局面起的出现序号；把已发生三次、拟走后第三次和已发生五次分别定位。

状态为独立终审通过。

```text
python3 -B witness.py examples/lindores-window.pgn --at 9 --candidates
```

[源码与说明](../../../repetition-witness--cee797--p06) · [演示或结果](../../../repetition-witness--cee797--p06/evidence/v3-lindores.txt) · [独立审查](reviews/P06/README.md)

### P07　探空气压层水汽积分

逐次解码 IGRA 的压强、温度与露点差，按声明的饱和水汽压公式推算露点水汽压及混合比；裁剪到目标压力边界并按气压对水汽混合比做梯形积分，列出插值来源、被排除层和未覆盖区间。

状态为独立终审通过。

```text
python3 column.py integrate data/AQM00091765_2026050500.txt --station AQM00091765 --utc 2026-05-05T00 --bottom 1000 --top 500 --break-at 850 700 --format diagnosis
```

[源码与说明](../../../sounding-column--cee797--p07) · [演示或结果](../../../sounding-column--cee797--p07/evidence/v3-interrupted.txt) · [独立审查](reviews/P07/README.md)

### P08　双相钢邻点取向差

解析相号、方形网格坐标及 Bunge 欧拉角，把取向转为旋转，在立方晶系 24 个正旋转对称操作下求代表等价类的最小夹角，再按显式四邻域与角阈值对同相有效邻点求均值。

状态为独立终审通过。

![双相钢邻点取向差](../../../cubic-neighbors--cee797--p08/examples/threshold-comparison.png)

```text
python -B compare.py data/sdss.ang --thresholds 1 5
```

[源码与说明](../../../cubic-neighbors--cee797--p08) · [演示或结果](../../../cubic-neighbors--cee797--p08/examples/threshold-comparison.png) · [独立审查](reviews/P08/README.md)

## 系统语义

### P09　异常分枝簿

对叶类型按内建异常继承关系切分，保留祖先、原始叶身份和次序。每个处理器只看前序剩余子树，再把原样重抛和未命中的叶按原树结构投影合并，将处理器中新抛的异常独立归集。

状态为独立终审通过。

```text
python3 bough.py --explain examples/branch-origins.json
```

[源码与说明](../../../exception-bough--cee797--p09) · [演示或结果](../../../exception-bough--cee797--p09/examples/branch-origins.trace.json) · [独立审查](reviews/P09/README.md)

### P10　保存点外键账

按行构造父键与子键、在语句末或最外层提交结算约束。用保存点栈重放 ROLLBACK TO / RELEASE；为受限子集区分 NO ACTION 和 RESTRICT 对父记录改删的检查时机，保留失败事务的后续修复能力。

状态为独立终审通过。

```text
python3 -B replay.py samples/shadow.json --probe-step 6 --probe-step 7 --probe-step 11 --probe-step 14
```

[源码与说明](../../../savepoint-debt--cee797--p10) · [演示或结果](../../../savepoint-debt--cee797--p10/evidence/v3-shadow-probes.json) · [独立审查](reviews/P10/README.md)

### P11　共用游标

显式分开进程 fd 表、打开文件描述（共享偏移）和底层文件内容。fork 复制 fd 表但保留描述引用；dup2 原子替换目的项并在新旧相同时保留标志；另一次 open 独立建立描述。

状态为独立终审通过。

```text
python3 -B shared_offset.py examples/equal-offsets.json --probe-aliases
```

[源码与说明](../../../shared-offset--cee797--p11) · [演示或结果](../../../shared-offset--cee797--p11/examples/equal-offsets.json) · [独立审查](reviews/P11/README.md)

### P12　跨块合字

按固定 UCD 版本递归典范分解、按 combining class 稳定重排、执行受阻合成和 Hangul 算法。在能证明的安全边界前提交；保留仍可能与后续块重排或合成的尾段，末尾 flush。确定性字节输出需要跨块保留状态。

状态为独立终审通过。

```text
python3 -B splice.py inspect examples/seams.json
```

[源码与说明](../../../normalization-splice--cee797--p12) · [演示或结果](../../../normalization-splice--cee797--p12/evidence/demo-v3.json) · [独立审查](reviews/P12/README.md)

## 创作与游戏

### P13　下一轮的邻居

为一支原创 duple minor improper 单次推进舞编排 A1、A2、B1、B2 共 64 拍。每个 figure 作用于有伴侣、相邻对与朝向身份的舞位。乐句结束重组四人小组，在无邻队端等待一轮并换向，贯穿完整往返。

状态为独立终审通过。

![下一轮的邻居](../../../next-neighbors--cee797--p13/demo/v3/desktop-drill.png)

```text
python -m http.server 8013 --bind 127.0.0.1
```

[源码与说明](../../../next-neighbors--cee797--p13) · [演示或结果](../../../next-neighbors--cee797--p13/demo/v3/head-return.pdf) · [独立审查](reviews/P13/README.md)

### P14　最后一筐床单

原创中文 pantoum 三联诗，每首四节四行，八个独立原句按 ABCD / BEDF / EGFH / GCHA 重现；新邻行与断句使旧句改变说话对象。三个时点各完成一个叙事转折。

状态为独立终审通过。

![最后一筐床单](../../../last-laundry--cee797--p14/evidence/print-contact.jpg)

```text
python build.py && python verify.py
```

[源码与说明](../../../last-laundry--cee797--p14) · [演示或结果](../../../last-laundry--cee797--p14/edition/last-laundry.pdf) · [独立审查](reviews/P14/README.md)

### P15　渡口两岸

借鉴 première partie / contre-partie 镶饰法，把两张坐标固定的不同原创纹纸叠在一份分区刀路下；逐区从上下两层各取一片，分别发到正板与副板，邻接边共用切线。水纹的深浅和方向决定潮水、船影与屋檐的前后关系，依两种底纹分别组织视觉重心。

状态为独立终审通过。

![渡口两岸](../../../ferry-counterpart--cee797--p15/evidence/blind-small.png)

```text
./run.sh
```

[源码与说明](../../../ferry-counterpart--cee797--p15) · [演示或结果](../../../ferry-counterpart--cee797--p15/edition/diptych.pdf) · [独立审查](reviews/P15/README.md)

### P16　芽在圈里

完整普通 Sprouts 的组合走法：面中边界圈记录顶点出现位置与孤立点。取同圈的两个可用角时拆面并分配其余边界分量；异圈则用新边连接边界。自环耗同一顶点两条余命，新点度二。全盘以同一面的可用端点/余命判终局。

状态为独立终审通过。

![芽在圈里](../../../inside-the-bud--cee797--p16/evidence/v3-comparison.png)

```text
python3 -m http.server 8000 --bind 127.0.0.1
```

[源码与说明](../../../inside-the-bud--cee797--p16) · [演示或结果](../../../inside-the-bud--cee797--p16/index.html) · [独立审查](reviews/P16/README.md)
