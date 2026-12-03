# 本批作品与复现入口

点击项目名进入其独立目录。命令均从该项目目录运行。

## 数值与组合实验

### P01 · [交错级数的加速分界](../../../euler-crossover--28a1--p01/)

数值分析读者指定公比 q、项数或容许误差，找出应改用哪种求和及首次失去可见精度增益的位置。

版本 V3，研发状态 已通过独立终审。

```sh
python3 -B crossover.py --family geom --q 4/5 --n 16 --tol 1e-6
```

[立项与参照](../../../euler-crossover--28a1--p01/BRIEF.json) · [演示或实验结果](../../../euler-crossover--28a1--p01/evidence/v3-log-budgets.csv) · [审查记录](../../../euler-crossover--28a1--p01/REVIEW.md)

### P02 · [公平位能省几次抛掷](../../../recycled-die--28a1--p02/)

随机模拟作者输入面数和位预算，查每种采样器得到每面的概率、逾时率和平均用位。

版本 V3，研发状态 已通过独立终审。

```sh
python3 -B die.py 17 8 --bits 10001011101
```

[立项与参照](../../../recycled-die--28a1--p02/BRIEF.json) · [演示或实验结果](../../../recycled-die--28a1--p02/examples/demo.txt) · [审查记录](../../../recycled-die--28a1--p02/REVIEW.md)

### P03 · [两件量块先量哪一件](../../../drift-weighing-order--28a1--p03/)

计量实验设计者给出读数顺序、漂移多项式和换件延迟，判断哪一阶漂移能抵消、下一组测量该如何排。

版本 V3，研发状态 已通过独立终审。

```sh
python3 -B weigh.py examples/eight.json
```

[立项与参照](../../../drift-weighing-order--28a1--p03/BRIEF.json) · [演示或实验结果](../../../drift-weighing-order--28a1--p03/evidence/v3/fixed-step.json) · [审查记录](../../../drift-weighing-order--28a1--p03/REVIEW.md)

### P04 · [分母封顶的单位分数](../../../unit-fraction-cap--28a1--p04/)

数学教师设置可用分母上限，输入一个真分数或扫描约分分数表，找出贪心失败但短式存在的最小反例。

版本 V3，研发状态 已通过独立终审。

```sh
python3 -B lab.py solve 5/12 --cap 6 --terms 2
```

[立项与参照](../../../unit-fraction-cap--28a1--p04/BRIEF.json) · [演示或实验结果](../../../unit-fraction-cap--28a1--p04/evidence/witness.txt) · [审查记录](../../../unit-fraction-cap--28a1--p04/REVIEW.md)

## 领域工作工具

### P05 · [口沿份额簿 · Rim Account](../../../rim-account--28a1--p05/)

发掘项目陶器专家在移交报告前读入陶片批次 CSV，选一处地层或一种陶质，取回可直接核对的实物记录与报表。

版本 V3，研发状态 已通过独立终审。

```sh
python3 rim_account.py examples/west_mersea.csv --out output/site
```

[立项与参照](../../../rim-account--28a1--p05/BRIEF.json) · [演示或实验结果](../../../rim-account--28a1--p05/demo/west-mersea/report.txt) · [审查记录](../../../rim-account--28a1--p05/REVIEW.md)

### P06 · [河宽测流簿 · Current Verticals](../../../current-verticals--28a1--p06/)

水文技术员从现场测流簿转录垂线，核算此次断面实测流量，并找出哪条垂线占最大流量以回查原表。

版本 3.0.0，研发状态 已通过独立终审。

```sh
sh evidence/reproduce.sh
```

[立项与参照](../../../current-verticals--28a1--p06/BRIEF.json) · [演示或实验结果](../../../current-verticals--28a1--p06/demo/red-creek/verticals.csv) · [审查记录](../../../current-verticals--28a1--p06/REVIEW.md)

### P07 · [期刊卷期馆藏单 · Serial Runs](../../../serial-runs--28a1--p07/)

连续出版物馆员选择馆藏记录，核查某卷应显示的卷号、期号和年月，打印供馆际互借人员回答读者的卷期清单。

版本 3.0.0，研发状态 已通过独立终审。

```sh
python3 serial_runs.py examples/desk.xml
```

[立项与参照](../../../serial-runs--28a1--p07/BRIEF.json) · [演示或实验结果](../../../serial-runs--28a1--p07/demo/report.txt) · [审查记录](../../../serial-runs--28a1--p07/REVIEW.md)

### P08 · [鱼龄比例换算簿 · Catch Age Key](../../../catch-age-key--28a1--p08/)

渔业数据员合并码头长度频数与较小的读龄表，为当期调查导出分层年龄组成，并定位需要补读的体长档。

版本 V3，研发状态 已通过独立终审。

```sh
d=$(mktemp -d) && python3 catch_age.py examples/spot/lengths.csv examples/spot/ages.csv "$d/result" && cat "$d/result/ages.csv"
```

[立项与参照](../../../catch-age-key--28a1--p08/BRIEF.json) · [演示或实验结果](../../../catch-age-key--28a1--p08/evidence/v3/spot-audit/age_errors.csv) · [审查记录](../../../catch-age-key--28a1--p08/REVIEW.md)

### P10 · [地层倾斜还原簿 · Bedding Untilt](../../../bedding-untilt--28a1--p10/)

古地磁实验室助理把现场层面记录与已经解释好的方向表按站号配对，复核地层校正前后的差异并追踪异常站点。

版本 V3，研发状态 已通过独立终审。

```sh
python3 -B audit_examples.py
```

[立项与参照](../../../bedding-untilt--28a1--p10/BRIEF.json) · [演示或实验结果](../../../bedding-untilt--28a1--p10/demo/pmagpy/samples.csv) · [审查记录](../../../bedding-untilt--28a1--p10/REVIEW.md)

### P11 · [击剑小组赛签表复核 · Poule Proof](../../../poule-proof--28a1--p11/)

赛事成绩台人员核对签字记分表，定位抄反的单场分数与缺赛，随后产生淘汰赛排位依据。

版本 3.0，研发状态 已通过独立终审。

```sh
python3 poule.py demo
```

[立项与参照](../../../poule-proof--28a1--p11/BRIEF.json) · [演示或实验结果](../../../poule-proof--28a1--p11/evidence/v3/world-cup/report.txt) · [审查记录](../../../poule-proof--28a1--p11/REVIEW.md)

## 游戏

### P09 · [十二只杯子的冲刺 · Cupyard Sprint](../../../cupyard-sprint--28a1--p09/)

在练习桌上拆一列六杯，摆成三、二、一层再收起；随后选择左手领或右手领，从松手开始跑 3-3-3 或 3-6-3，挑战自己的上次成绩并重看掉杯的位置。

版本 V3，研发状态 已通过独立终审。

```sh
python -m http.server 8000 --bind 127.0.0.1
```

[立项与参照](../../../cupyard-sprint--28a1--p09/BRIEF.json) · [演示或实验结果](../../../cupyard-sprint--28a1--p09/index.html) · [审查记录](../../../cupyard-sprint--28a1--p09/REVIEW.md)

## 文学与交互作品

### P12 · [船台留声 · Slipway Verses](../../../slipway-verses--28a1--p12/)

在成册的原诗里逐条翻页，合成告别诗、记下六位页码给另一位读者重读；手工版沿断续切线剪开四张书叶装订。

版本 V3，研发状态 已通过独立终审。

```sh
python -m http.server 8000 --bind 127.0.0.1
```

[立项与参照](../../../slipway-verses--28a1--p12/BRIEF.json) · [演示或实验结果](../../../slipway-verses--28a1--p12/index.html) · [审查记录](../../../slipway-verses--28a1--p12/REVIEW.md)

## 可执行的系统模型

### P13 · [谁有资格留下 · 有向论证图的三种外延](../../../defence-extension--28a1--p13/)

添一条反驳或撤一条反驳，查一个论点在所有、部分或零个外延出现；要求程序出示正反例，分辨无稳定外延与空集合恰为某个外延。

版本 V3，研发状态 已通过独立终审。

```sh
python3 -B defence.py samples/hearing.json --query 应开放 --add 有顶棚 雨天质疑
```

[立项与参照](../../../defence-extension--28a1--p13/BRIEF.json) · [演示或实验结果](../../../defence-extension--28a1--p13/evidence/v1-demo.txt) · [审查记录](../../../defence-extension--28a1--p13/REVIEW.md)

### P14 · [哪个控制点不能省 · 可变字形的稀疏位移](../../../contour-delta--28a1--p14/)

给一条真实或自画简单字形的点轮廓去掉标记；检查哪一个点首先偏离目标，再求最多还能删多少点。

版本 V3，研发状态 已通过独立终审。

```sh
python3 -B contour.py examples/aperture.json
```

[立项与参照](../../../contour-delta--28a1--p14/BRIEF.json) · [演示或实验结果](../../../contour-delta--28a1--p14/demo/aperture.svg) · [审查记录](../../../contour-delta--28a1--p14/REVIEW.md)

### P16 · [一剪值半步 · 红蓝 Hackenbush 的接地局值](../../../ground-cut--28a1--p16/)

调换同一枝上红蓝两段的顺序，或给悬枝加一条地面支撑；剪边后看掉落结果，并检验为何红蓝边数相同仍能相差整整一步。

版本 V3，研发状态 已通过独立终审。

```sh
python -B cut.py examples/crowned.json
```

[立项与参照](../../../ground-cut--28a1--p16/BRIEF.json) · [演示或实验结果](../../../ground-cut--28a1--p16/demo/choice.txt) · [审查记录](../../../ground-cut--28a1--p16/REVIEW.md)

## 创作工具

### P15 · [三线相会 · 给速度卡农指定碰面的那一拍](../../../meeting-beat--28a1--p15/)

在有三个可辨声部的原创小品中，把三人碰面的位置从主题中段挪到句尾，再加一个不可能的汇合；分别听速度交错的变化、检查哪几个约束不可能同时成立。

版本 3.0，研发状态 已通过独立终审。

```sh
python canon.py examples/middle.json "$(mktemp -d)/middle"
```

[立项与参照](../../../meeting-beat--28a1--p15/BRIEF.json) · [演示或实验结果](../../../meeting-beat--28a1--p15/demo/middle/mix.wav) · [审查记录](../../../meeting-beat--28a1--p15/REVIEW.md)
