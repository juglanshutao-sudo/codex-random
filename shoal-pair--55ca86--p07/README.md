# 浅滩双栅

海洋测绘数据交接时，审阅者需要知道一块异常水深在哪个原生网格、误差值是否实际存在，以及缺失是否连续成片。浅滩双栅直接读取 BAG 的 HDF5 数组和 XML，在命令行导出每个父层、细层的计数与分辨率、逐异常节点、按边相连的区域和定位图层。输入只读。

## 安装与试用

需要 Python 3.11+、h5py、NumPy、pyproj。独立核验另用 GDAL 的 BAG 驱动及命令行工具（Debian 的 `gdal-bin`）。从本目录执行：

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python shoal.py samples/D00158_MB_VR_MLLW_7of11.bag --threshold 25 --out run-vr
python shoal.py samples/derived-one-gap.bag --layer fine-2-3 --out run-gap
python shoal.py samples/derived-one-gap.bag --bbox 598550 2798440 598565 2798460 --out run-window
```

输出目录必须是新路径。省略阈值即可只查配对与错误值。阈值单位为米，严格大于才命中；25 米是演示者指定的筛选条件。通过 `--layer parent` 或 `--layer fine` 选择父或全部细层，`fine-2-3` 表示父层第 2 行第 3 列内的细层。`--block 17` 指每次读 17 个原生行。选择框使用源 CRS 的西、南、东、北坐标，包含西南边界上的中心，排除东北边界。

## 批量异常与紧凑输出

```sh
python shoal.py samples/D00158_MB_4m_MLLW_1of11.bag --threshold 0 --detail regions --out fixed-regions
python shoal.py samples/D00158_MB_4m_MLLW_1of11.bag --threshold 0 --detail runs --out fixed-runs
```

首次检查可用 `regions` 查看每片的节点数、源 CRS 外包框、锚点和原生行列范围。`runs` 额外生成 `runs.csv`，每行的 `row, col_start, col_stop` 精确编码同一区域的一段连续节点列，终点列排除。两种模式都保留原始 XML、文件哈希、分层及有效覆盖面积。默认 `full` 提供逐节点原值与 WGS84 GeoJSON。区段模式可通过源 BAG、层、行列恢复任一节点的值。[紧凑区域演示](demo/v3/fixed-regions/regions.csv) · [原生行段](demo/v3/fixed-runs/runs.csv)

真实固定瓦片在 0 米筛选条件下有 175,668 个节点、9 个区域，区段导出为 1,183 行。相同 16 行分块、每次启动新的 Python 进程，在此 Linux 机器上的峰值 RSS 和总成品字节如下。完整模式的六个 V2/V3 成品逐字节一致。

| 版本与导出方式 | 峰值 RSS（KiB） | 总输出（字节） |
|---|---:|---:|
| V2 完整 | 177,872 | 84,248,913 |
| V3 完整 | 60,320 | 84,248,913 |
| V3 行段 | 60,184 | 120,568 |
| V3 区域 | 60,312 | 17,677 |

程序只在内存中保留当前读取块、相邻两行活动区域，以及有限的 SQLite 缓存。水平跨度在相邻行有列重叠才合并；跨块才出现的连接也会归入最早的源节点。碎片化输入会增加临时 SQLite 的磁盘用量和最终区域行数。两个 1,024 列的合成密集块分别含 262,144 和 4,194,304 个异常节点，区域模式各得到一片，峰值 RSS 分别为 59,592 和 59,888 KiB。合成控制数据由 `python scripts/verify_stream.py` 现场生成；另有 348 片带跨行合并、孔洞与对角相邻的独立逐节点 BFS 对照。测量包含解释器和库，仅代表实测主机、输入及分块设置。[资源原始记录](evidence/v3-density.json) · [实样导出重开结果](evidence/v3-demo-readback.json)

## 实际交付结果

| 样本 / 层 | 有效高程 | 配对 | 关键结果 |
|---|---:|---:|---|
| 固定网格，995 行 × 591 列 | 175,668 | 175,668 | 高程 −135.671 至 −89.489 米，配对面积 2,810,688 平方米 |
| VR 的 16 × 16 父层 | 39 | 39 | 超过 25 米有 1 个。39 个位置均被细层接管，父层对面积汇总的贡献为零 |
| VR 的 39 个细层 | 16,544 | 16,544 | 原生细层共 46,437 个位置，178 个超过演示阈值，步长约 16.039 至 28.376 米 |
| 单缺值派生件，`fine-2-3` | 对应节点高程 −349.5903 米 | 该节点缺失 | 原生 `row=8, col=22`，投影中心约 (598554.198, 2798452.331)，影响 340.198 平方米 |

真实结果在 [固定网格导出](demo/fixed/)、[VR 导出](demo/vr/) 和 [单缺值导出](demo/one-gap/)；阈值运行逐层输出共 179 个节点描述，158 个连通片，父、细层的类别与网格身份都保留。检查故障可打开 [单缺值节点 CSV](demo/one-gap/nodes.csv) 或把 [同一位置的 GeoJSON](demo/one-gap/nodes.geojson) 拖入 GIS。两块 NOAA 原样本处于不同海域和水平参考系，应分别审阅。[来源、原始下载及许可](samples/SOURCES.md)

## 从导出回到原记录

- `layers.csv` 给出每层原生形状、首节点中心、步长、两个实际填充值、有效性分类、极值和可计入汇总的面积。所有地理行列都是从零开始，向北加行、向东加列；GDAL 的栅格行号等于 `rows - 1 - row`。
- `nodes.csv` 按源文件、网格、异常类别记录行列、原始数值及中心。高程保留 BAG 的符号，参考面以上为正。独立判定两个字段的 HDF5 填充值、常用 1,000,000 哨兵以及 NaN/Inf。BAG 规范将零不确定度列为未知，计入 `missing_uncertainty`，并在 `zero_uncertainty` 单列；零高程有效。负不确定度单列，排除配对。没有高程的有效数值误差归 `orphan_uncertainty`，同时伴负数时两项命中。两个字段都缺计入 `both_absent`。配对数包含超阈且仍为有限正值的误差。
- `regions.csv` 的片区限于同一层、同一类别，规则为四邻接，角相接仍分片。边界是这些节点半栅距支撑区的最小外包矩形，可能含片内空洞。每个节点携带所属片区 ID。`nodes.geojson` 转换至经纬顺序的 WGS84，且仅在明确识别水平 CRS 时创建；不转换垂直参考面。
- `report.json` 附 SHA-256、参考系原文、用途限制、垂直单位、原始不确定度类型、区域和阈值，以及面积汇总；`metadata.xml` 保留原始 XML。固定瓦片东北节点与 XML 西南节点、尺寸及间距推算结果在两个轴上各差 4 米。报告保留偏差，位置以西南节点和间距计算，与 GDAL 报警及坐标一致。

覆盖面积是节点代表面积估算，BAG 只在节点上提供高程。整块细层替换对应父格，细层缺测不回填。各有效节点按半栅距矩形累计并在父格边界裁切。选择框先选节点中心，再计入这些节点的完整支撑面积。面积单位是坐标轴单位的平方，投影米制网格为平方米，地理坐标为平方度。跨层原始节点数量保留在各层；面积分母只取有效高程的代表面积，分子只取配对代表面积。空分母的比例输出为 null。

## 重放与验收

```sh
sha256sum -c samples/SHA256SUMS
python versions/v0_parent.py samples/D00158_MB_4m_MLLW_1of11.bag samples/D00158_MB_VR_MLLW_7of11.bag
python scripts/make_variant.py samples/D00158_MB_VR_MLLW_7of11.bag local-test.bag
python scripts/verify.py
python scripts/verify_threshold.py
python scripts/verify_stream.py
```

独立 GDAL 检查固定与 VR 父层、39 个细层的名称、形状、中心及步长；用 `gdallocationinfo` 抽查父、细位置的真实双波段值。重建派生件后对所有细层字段逐项比较，唯一变化位于 packed index 6690。跨分块结果、演示文件、边界、零值、负值、四邻接区域均由脚本断言。[先验实验](evidence/design.md) · [V0 原始输出](evidence/v0-parent.jsonl) · [V1 真实核验](evidence/v1-verification.json) · [迭代记录](evidence/iterations.md)

## 需求依据、参照与边界

1. NOAA NOS 的产品目录把测深 BAG 连同调查元数据交付公众，D00158 提供同调查下的固定与可变分辨率文件。这里保留两个原始文件、SHA-256 和 XML 的用途限制，重点检查地方机构交接所需的异常位置。发布平台的检索与整区下载仍由 NOAA 提供。[NOAA 产品](https://www.ncei.noaa.gov/products/nos-hydrographic-survey) · [D00158 调查页](https://www.ngdc.noaa.gov/nos/D00001-D02000/D00158.html)
2. GDAL BAG 驱动提供 LOW_RES_GRID、LIST_SUPERGRIDS 和 RESAMPLED_GRID 三种用途不同的读取模式，supergrid 标识的 y 从南侧算起。本项目用 GDAL 的子数据集清单、仿射变换和像元取值作为独立参照，补充配对、阈值和原生连通片导出。GDAL 支持的插值显示与多种旧格式元数据更广。[驱动文档](https://gdal.org/en/stable/drivers/raster/bag.html)
3. Open Navigation Surface 规范记录了西南起点、中心定位、米制高程、未知不确定度的零值以及 VR 打包顺序。细层只要求节点中心归属父单元，边缘支撑面积须裁切。本项目面向 BAG 1.x 常见的 HDF5、ISO 19115、GML 坐标对和 WKT；要求两个主数据层都有显式 HDF5 填充值。BAG 2 的替代元数据体系、签名验证、跟踪表验证和测绘合规认证超出此工具范围。[基本网格](https://bag.readthedocs.io/en/master/fsd/FSD-BAGStructure.html) · [变分辨率扩展](https://bag.readthedocs.io/en/master/fsd/FSD-Extension-VRGrid.html)

V3 逐行合并异常区段，SQLite 临时文件保存在本次输出目录所在磁盘，完成时自动清理。全量逐点导出仍需要与异常节点数成正比的成品磁盘空间。面积结论随选层和上述节点支撑口径变化。源码与文档采用 [MIT](LICENSE)，NOAA 输入与测试派生另见样本许可。运行栈为 Python、HDF5/h5py、NumPy、PROJ/pyproj；交叉核验使用 GDAL CLI。

### 实数阈值核查

阈值按输入的十进制数比较。真实细层 `fine-2-3` 中原生行 8、列 22 的不确定度为 25.67462158203125 米；输入 `--threshold 25.6746215` 命中，输入其精确值或稍高值均不命中。需要时，report.json 的 `options.threshold_decimal` 保留输入字符串，`options.threshold` 是计算使用的最大不超过输入值的 binary64 边界。`python scripts/verify_threshold.py` 在两种分块尺寸测试五种边界。[V2 回归](evidence/v2-threshold-replay.json)
