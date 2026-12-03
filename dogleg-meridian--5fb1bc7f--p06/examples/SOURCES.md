# 输入与授权

**实际测井。** Equinor、ExxonMobil Exploration & Production Norway AS 和 Bayerngas Norge AS（Volve 许可合作伙伴）发布 Volve 数据。此处由 Equinor geodetic-engine 文档的 “7. A real well: Volve F-1” 末五行（索引 95–99），摘取 MD、inclination、azimuth_grid 三列数值并重命名表头。保留原始米和度。公布的首站 TVD 用作首站垂深。水平原点平移到本段首站，两个轴按原报告的 grid north 定向。原文的 ED50 / UTM 31N 用于描述输入方位，本程序不计算投影坐标。例子的海床为垂深零点，五站占整井的一段。访问日期 2026-12-02 UTC。[Equinor 数值表](https://equinor.github.io/geodetic-engine/dev/examples/notebooks/welltrajectory_examples.html#a-real-well-volve-f-1) · [Equinor 发布说明](https://www.equinor.com/energy/volve-data-sharing) · [Equinor Open Data Licence](https://www.equinor.com/content/dam/statoil/documents/what-we-do/Equinor-HRS-Terms-and-conditions-for-licence-to-data-Volve.pdf)

上述数据和衍生数据受该许可约束。转载须注明 Equinor 和 Volve 合作伙伴并携带条款链接，原数据不得出售。应用源码为本项目独立实现。

**公开计算题。** DrillingFormulas.Com 的 “Minimum Curvature Method” 给出两站和答数。仅抄录两组事实数值用于几何校验，未复制文章、图片或工作簿。该页未给北向基准和垂深基面，因此本例自定义局部水平轴与首站相对零点。[原始算例](https://www.drillingformulas.com/minimum-curvature-method/)

**独立对照值。** 下表摘自 Equinor 同一张末五行表，DLS 系网页公布的取整值。第一行 DLS 需要上游站，不用于断面首站。

| MD (m) | TVD (m) | DLS (°/30 m) |
|---:|---:|---:|
| 3499.9 | 3061.134053 | — |
| 3540.5 | 3099.027254 | 0.053921 |
| 3580.5 | 3136.382977 | 0.150103 |
| 3620.3 | 3173.568060 | 0.134568 |
| 3632.0 | 3184.498981 | 0 |

## V3 控制点

`controls/published.csv` 来自同一 Equinor 表索引 95–99 的 md、east、north、tvd 列。east/north 为真实北向的位移分量。供轨迹输入使用的是该表的格网方位。为在同一局部水平坐标系比较，`controls/prepare.py` 首先减去第 95 行水平坐标，再按起点方位差 α = 301.73° − 300.781928° = 0.948072° 旋转。公式为 Ng = cos(α)·ΔNt − sin(α)·ΔEt，Eg = sin(α)·ΔNt + cos(α)·ΔEt。TVD 沿用公布值。该变换只用于这五站的资料复现。输出 `volve-grid.csv` 为公开坐标的变换结果，另一个 `volve-east-shift.csv` 仅在 F1-97 东坐标人为添加了 0.05 m。两者沿用本页开头列出的 Equinor 署名及许可。[公开井轨五站](https://equinor.github.io/geodetic-engine/dev/examples/notebooks/welltrajectory_examples.html#a-real-well-volve-f-1) · [许可](https://www.equinor.com/content/dam/statoil/documents/what-we-do/Equinor-HRS-Terms-and-conditions-for-licence-to-data-Volve.pdf)
