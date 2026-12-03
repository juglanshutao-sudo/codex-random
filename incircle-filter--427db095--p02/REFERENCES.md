# 三个参照与数据来源

查阅日为 2026-12-02。代码均为本项目 Python 实现。演示及测试可离线运行。

| 参照 | 实际查看的内容及其能力 | 在本项目中的取舍与差距 |
|---|---|---|
| Jonathan R. Shewchuk，1997 | 阅读作者介绍页及论文的谓词定义、ORIENT2D 表 1 和 INCIRCLE 表 5、6。论文依次增加算术精度，以误差界提前确定符号，区分普通与近共圆输入。[论文 PDF](https://people.eecs.berkeley.edu/~jrs/papers/robustr.pdf) · [研究与许可说明](https://www.cs.cmu.edu/~quake/robust.html) | 使用 A 级界和与之匹配的运算顺序。未认证时采用公共二进分母上的整数运算。没有实现扩展算术的中间层；论文的 C 实现与性能数据均未移植。 |
| CGAL Kernel 23 | 阅读 side_of_oriented_circle 函数文档的参数、点序影响以及共线时的线退化约定。[CGAL 官方手册](https://doc.cgal.org/latest/Kernel_23/group__side__of__oriented__circle__grp.html) | 同时显示朝向与原始四点符号，并输出易读的圆内外标签。本研究在前三点共线时返回 degenerate，避免为未定义的有限圆解释内外，与 CGAL 的线退化返回约定有差异。未调用或打包 CGAL。 |
| Triangle | 阅读 Exact arithmetic 工程说明，包括关闭精算的 -X 对照、坐标构造与符号判定的范围、下溢上溢限制。[Triangle 工程说明](https://www.cs.cmu.edu/~quake/triangle.exact.html) | 将安全指数、实测回退及输入量化分开。本实验测量单个翻边判定所需的几何谓词；未执行 Triangle 或重建完整网格。Triangle 软件有独立版权，未分发其源代码。 |

## 实测输入

samples/manhattan-beach.json 摘自 USGS GeoJSON 月度重要地震目录，快照生成时间戳 1796236595000 ms，查阅日同上。只截取四个事件编号与震中经纬度数值。事件来自南加州区域网络（事件编号 ci），可根据编号点开来源核对；目录后续可能修订。这里把经纬度数值视为平面输入，对比浮点判语，不计算地球表面圆或距离。项目未使用来源文章、地图、标志或媒体素材。数值事实及编号仅用于复现。[字段说明](https://earthquake.usgs.gov/earthquakes/feed/v1.0/geojson.php) · [目录](https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/significant_month.geojson) · [事件 1](https://earthquake.usgs.gov/earthquakes/eventpage/ci41582168) · [事件 2](https://earthquake.usgs.gov/earthquakes/eventpage/ci41581824) · [事件 3](https://earthquake.usgs.gov/earthquakes/eventpage/ci41581512) · [事件 4](https://earthquake.usgs.gov/earthquakes/eventpage/ci41581136)
