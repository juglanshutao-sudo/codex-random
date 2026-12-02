# 地类流转账 · Cover Ledger

两幅地图看起来差不多，究竟哪些标签互换了，哪些位置只有一期能看见？给出两份同格单波段整型栅格，生成可在电子表格中复核的面积账，并为每个实际出现的类别对保留一个见证像元。项目 P05，负责人 `/root/p05`。

## 复现真实样本

在项目目录执行。Debian 系统使用 `python3-gdal` 与 `python3-numpy` 软件包的 Python。已在系统 Python、GDAL 3.10.3、NumPy 2.2.4 上运行，无联网步骤。

```sh
/usr/bin/python3 cover.py sample/2020.tif sample/2021.tif my-report
cat my-report/transitions.csv
cat my-report/balance.csv
/usr/bin/python3 -m unittest -v
```

样本含 12,288 个共同有效像元，2,537 个位置的地图标签发生变化，得到 17 种有观测的转移。表格中的类别码对应 ESA 两期产品的同一套图例。两个年份采用不同分类算法，真实土地变化需要独立调查。见[输入来源与下载办法](sample/SOURCE.md)及[已生成的原始账表](evidence/worldcover/)。

## 读账

- `transitions.csv` 给出前期类、后期类、像元数、平方米、首个见证行列。行列从 0 起算。稀疏表只含非零项。按 before 和 after 筛选可独立检查某一条转移。
- `balance.csv` 在共同有效范围内分别计算某类的保留、流出、流入、净增与前后期总量。净增等于流入减流出，所有类的净增之和应为零（浮点误差除外）。
- `unpaired.csv` 单列只在一期有效的类别、数量、面积和首个见证行列。把各类别按期合计，可以对回该期独有面积；这里出现的类别绝不计入共同有效区的净增减。
- `audit.json` 将像元及面积分入四个互斥账户：两期均有效、只有前期有效、只有后期有效、均无效。包含空间参考、数据轴映射、格网参数、GDAL 版本和面积算法。

## 输入约定

输入接受 GDAL 可读的单波段整数分类地图，两期须使用可比的分类字典。尺寸、空间参考和全图四角需在每方向 1e−7 像元容差内重合。误差超限会退出；先自行核查投影、对齐及最近邻重采样依据。读取 GDAL 掩膜并排除显式 NoData。类别 0 在有效掩膜中的地位与其他类相同。

东西、南北轴对齐的经纬网使用 CRS 椭球的纬带面积积分，经线和纬线是像元边界。由 CRS 轴方向及 GDAL 数据轴映射辨认纬度，可按行或按列积分。投影坐标使用仿射行列式与坐标线性单位换算为图面平方米，因此旋转或剪切也可处理。非等面积投影的图面面积会受投影变形影响；需要地表面积时应准备等面积投影数据或直角经纬度格网。边界斜交经纬线的格网、连续浮点值和无 CRS 数据会产生明确错误。

按块读写，默认边长 512，可传 `--tile 256`。内存还依赖行数与观测到的类别对数量，适于有限分类字典。输出目录须为新路径，父目录须已存在；处理失败不会留下半套账表。

## 用账表检验边界

V2 修正了纬度位于第一数据轴时的面积误算。北纬 60–61° 的一度方格按两种经纬轴序计算，均约为 61.23 亿平方米。V3 增加单期可见地类的见证和面积。附带的真实样本两期均有效，所以 `unpaired.csv` 只有表头。要检验这一分账，可运行下列独立用例。该用例构造两期有效区域完全不重叠且包含类别 0 的输入，核对四条单期记录、见证位置和审计总额。[轴序修正记录](evidence/design.md) · [V3 测试](evidence/v3-tests.txt)

```sh
/usr/bin/python3 -m unittest -v test_cover.CoverTest.test_only_one_year_is_observed
```

## 需求、参照与取舍

用于核查土地覆盖分类产品的分析员常要比较两期地图。GRASS 的公开操作例直接演示从多图统计类组合、面积和数量。Esri 工具说明有自动处理未对齐栅格的路径。terra 的文档演示球面坐标及非等面积投影的面积差异。本工具从这些公开流程推断出可检验的需求：让操作者在读表时区分缺测与地类流失，重找到任意转移的见证格，并看见所用的面积语义。未进行用户访谈。

| 2026-12-01 实读文档 | 本项目实践与差距 |
|---|---|
| [GRASS r.stats](https://grass.osgeo.org/grass-stable/manuals/r.stats.html) | 双期组合与空值统计，增加四类覆盖分账和像元见证；范围限两期单波段 |
| [ArcGIS Tabulate Area](https://doc.esri.com/en/arcgis-pro/latest/tool-reference/spatial-analyst/tabulate-area.html) | 输出长表，调用者可在独立 GIS 中查核；强制调用者显式处理错位，不支持矢量区域输入 |
| [terra cellSize](https://rspatial.github.io/terra/reference/cellSize.html) | 纬带积分，投影图面面积单独标识；terra 能对一般投影做变形校正 |
| [ESA WorldCover](https://esa-worldcover.org/en/data-access) | 使用官方两期实数分类，不将标签差异自动归因于地表变化 |

代码独立实现，依赖 GDAL（MIT 风格）、NumPy（BSD-3-Clause）。数据的署名和许可单列于 sample/SOURCE.md。核心验证、假设和处理边界见 [设计及阶段证据](evidence/design.md)。

[独立评审记录](reviews/) · [版本与交付状态](project.json)
