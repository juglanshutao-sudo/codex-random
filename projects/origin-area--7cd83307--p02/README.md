# Surveyor’s Sum · 多边形面积的误差从哪里来

本批交付核对已通过。被审版本、复验命令与结论见[独立评审记录](reviews/README.md)。

边长为 1 的方块向两个方向各平移 2³⁰ 个单位，顶点仍可精确存储，直接鞋带求和却给出面积 0。把偏移增加到 2⁵⁴，四个顶点在 binary64 中合为一点。这个离线实验用两套精确面积区分读入丢失的几何信息与计算产生的消去误差。适合需要核对平面几何程序或讲解浮点数值误差的人。

![不同面积算法在三类多边形上的失败比例](evidence/frontier.png)

## 运行

在本目录执行，Python 3.10+，核心程序只用标准库。已验证环境为 CPython 3.12.14、Linux x86_64、binary64。可选的作图脚本使用 Matplotlib。

```bash
python surveyor.py inspect examples/parcel.csv
python surveyor.py sweep --out results
python -m unittest -v
python plot.py results/by_offset.csv results/frontier.png
```

单项坐标按约一万位的文本和指数边界读取，避免向极端输入分配无界内存；面积可能比输入位数长，JSON 仍会完整保留。输入文件为 UTF-8 的 `x,y` 两列 CSV，至少三个顶点，末点可重复首点。十进制、小数科学记数和分数均按精确有理数读入。顶点顺序决定符号，逆时针为正，单位是输入坐标单位的平方。经纬度需要先选定适当的平面坐标系。输入的语义是单条有向边界，自交环返回代数面积；该工具不检测或修复拓扑，也不处理多个环和洞。如果 CSV 来自已舍入的其他系统，原始参考面积仅对应 CSV 中保留的数据。

`inspect` 打印每种方法的 JSON 记录。示例中矩形的输入面积与存储面积同为 6，原始鞋带和得到 0，平移后得到 6。每个有理数用约分后的字串表示，`estimate_hex` 用 Python 的 `float.fromhex` 可无损恢复。原面积为零时，百分比阈值为未定义，对应 JSON 的 null。超出 binary64 存储范围、或计算中间值超出范围，分别用 `coordinate_overflow`、`arithmetic_overflow` 标记，并继续其他方法。[示例输出](evidence/parcel.json)

`sweep` 默认用八个种子和协议中的完整尺度。定制扫描可用 `python surveyor.py sweep --out narrow --seeds 12 --exponents 24 26 28 30`，零偏移总是保留。仅完整默认种子与偏移组合产生协议判定。其他完整窗口显示 `custom grid`，缺少指定验证窗口时，判定列显示 `incomplete grid`。输出目录中四个具名 CSV 将被重写。

## 分解方法

设 A 为精确原始顶点的鞋带面积，B 为所用存储坐标的精确三角扇有向面积，C 为所选 binary64 算法的结果。每条有限结果满足 C−A = (B−A) + (C−B)。全部差值保留符号。输入与算术误差可能部分抵消，不能把两个绝对值直接相加。我们用同一分母 |A| 比较二者，以偏差绝对值达到 |A| 的 1% 计一次失败。

| 方法 | 存储与计算 |
| --- | --- |
| raw | 全局坐标转 float，逐边求叉积，顺序累加 |
| compensated | 同一批已舍入叉积项，Neumaier 补偿求和 |
| translated | 已存的 float 坐标减去第一个顶点，再计算顺序鞋带面积 |
| translated_fsum | 同一批平移后的叉积项，用 math.fsum 累加 |
| neighbor | 以首点为 x 原点，以相邻顶点的 y 差设项，逐项累加 |
| local_input | 在精确输入中先减首点，再转 float，以 math.fsum 累加叉积项 |

最后一种方法改变输入存储时机，只适用于仍持有原始精确数据的管线。其 B 对应局部坐标的 binary64 存储。本实验用独立形式计算 A 与 B，跟踪零面积、反号以及每种误差；双精度对照在每个样本上使用相同原始环和顶点顺序。

## 研究结果

每个种子生成矩形、带缺口地块、细长斜平行四边形，考察正反绕向和 11 个平移尺度。共 528 个环条件、3168 条测量。每种绕向只是同一几何样本的配对检查。每个尺度每类有 8 个固定种子值、16 个方向观测。没有做总体概率推断。[预先指定的协议](protocol.md) · [原始数据](evidence/main/raw.csv)

| 预设问题 | 基线失败 | 处理后失败 | 在声明范围内的结果 |
| --- | ---: | ---: | --- |
| H1，2²⁸ 到 2⁴⁰ 的四个样点，逐边平移能否使算术失败减半 | 192/192 | 0/192 | 获得支持 |
| H2，2⁵² 与 2⁵⁶，精确平移加 fsum 能否使总失败减半 | 94/96 | 0/96 | 获得支持 |

H2 原协议同时改变平移时机和求和器。事后对照保留 fsum，仅改变平移时机，仍得到 94/96 → 0/96。94 对只有晚平移失败，2 对均通过。逐对比较两种晚平移算法的成败，96 对内没有判定变化。两种求和器的数值结果仍可能不同。

薄斜地块的世界坐标输入误差在 2⁴⁰ 首次让至少一半观测失败，矩形则到 2⁵² 才越过这一门槛。有时更大的偏移让顶点先坍缩，算术误差反而变小。应同时读输入漂移与总漂移。临界表列出所有越界的已测样点；相邻的采样尺度之间仍有未测位置。[分组计数](evidence/main/by_offset.csv) · [越界位置](evidence/main/frontiers.csv) · [判定表](evidence/main/comparisons.csv)

这些结论限于指定的三类合成简单多边形、同向等量平移、高度和宽度范围、固定起点及阈值。输入转浮点之后，不能从已丢失的坐标位重建原始几何。双精度乘法产生的误差也可能超出任一种补偿求和的修复能力。

## 参照与差距

* 阅读了 LocationTech JTS 的 `Area.java` 两种重载源码。它们使用首点 x 平移和相邻 y 差，公开注释采用顺时针为正。本实验独立实现相邻差法并统一符号，保持所有方法可在同一数据上比较。这里没有运行 JTS，也没有覆盖其几何模型和其他运算。[JTS Area.java](https://raw.githubusercontent.com/locationtech/jts/master/modules/core/src/main/java/org/locationtech/jts/algorithm/Area.java)
* 阅读了 CGAL 的 `polygon_area_2` 参考和精确构造内核说明。其三点面积 traits 提供了独立于全局鞋带写法的参考，逆时针面积为正。这里的有理数三角扇核对精确存储面积。没有对 C++ 内核做吞吐或全面功能比较。[CGAL polygon_area_2](https://doc.cgal.org/latest/Polygon/group__PkgPolygon2Functions.html) · [CGAL exact constructions](https://doc.cgal.org/latest/Kernel_23/classCGAL_1_1Exact__predicates__exact__constructions__kernel.html)
* 阅读了 Shewchuk 的鲁棒谓词技术介绍。近零行列式的符号错误会改变几何判断，因此除面积偏差外，本项目显式计数错误符号及归零。这里未调用其谓词，也未对自适应精度的速度作比较。其方法面向浮点坐标的精确符号，世界坐标读入时的损失需要另一套参考。[Shewchuk, Adaptive Precision Floating-Point Arithmetic and Fast Robust Predicates](https://www.cs.cmu.edu/~quake/robust.html)
* 阅读并使用 Python 官方浮点教程展示的存储值精确有理数表示、十六进制交换与 fsum。输入读入、乘积、累加是不同的误差来源，本研究对前者和后两者之和给出可核对的逐行测量。[Python floating-point tutorial](https://docs.python.org/3/tutorial/floatingpoint.html)

负责人为本批次 P02，研究输出、版本散列和审查状态见 [项目记录](project.json) 与 [阶段记录](history.md)。主程序 `surveyor.py` 读取输入，`area.py` 执行数值方法，`experiment.py` 生成样本并汇总，`plot.py` 可重画上图。成品验收包括手算环、已知输入坍缩、百分比未定义、溢出、重开导出和逐行误差恒等式，另核对重复运行的四个 CSV 字节一致。

## 环起点为什么重要

CGAL 的精确有向面积和 JTS 的首点平移做法引出了一个后续问题。同一条边界选择哪个顶点作为局部原点，是否影响信息保留？`anchors` 对每个起点完整重算局部读入、精确存储面积及 fsum 求和。附带的候选原点是到所有顶点曼哈顿距离之和最小的顶点，等距时按精确坐标字典序选择。候选选取为 O(n log n)，逐起点的完整诊断是 O(n²)。换起点既改变局部存储又改变项的求和顺序，表中两种漂移可分别查看。

```bash
python surveyor.py anchors examples/needle.csv
python anchor_study.py --out anchor-results
```

例中含原点和两个几乎重合的远顶点。以原点开始会把远顶点的高度差 1 舍掉，结果为零。以任一远顶点开始，面积恢复为精确的 2⁵³。[逐起点输出](evidence/needle.json)

| 压力几何 | 有向环数 | 默认首点失败 | 距离和最小的顶点失败 | 所有起点均失败 |
| --- | ---: | ---: | ---: | ---: |
| 含一对相邻近点的三角形 | 36 | 18 | 0 | 0 |
| 三点互相远离的三角形 | 36 | 24 | 18 | 18 |

原研究 528 个有向环在所有 2464 个起点下均通过 1% 阈值。72 个压力条件贡献另 216 个起点。距离规则在这批几何中挽回部分面积，但沿对角线分散的三角形仍有 18 个在哪个起点都会失败。对后一类可直接使用精确原始坐标的有理数面积。此处的压力构造刻意靠近浮点间距，未测量经验分布或运行性能。[试验设计](anchor-protocol.md) · [逐起点原始数据](evidence/anchors/origins.csv) · [汇总](evidence/anchors/summary.csv)
