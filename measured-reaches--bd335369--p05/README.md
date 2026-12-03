# 按巡检里程生成路线事件图层

把表中“这条河的 M=60.35”或“从 85 巡到 59”放回标定好的线路，得到 GIS 可直接打开的点与线。每段保留源顶点序号。现场记录的起讫顺序决定线的朝向。

## 运行

要求 Python 3.9+，仅用标准库。在本项目目录中运行以下命令，给输出选择尚未存在的目录。

```bash
python locate.py samples/routes.csv samples/events.csv my-layer
python tests/check.py
python tests/review_regressions.py
python tests/part_review.py
```

打开 [示例事件图层](demo/events.geojson) 或在 QGIS 中将它作为矢量图层载入。打开 [逐条异常表](demo/issues.csv) 查看需要复核的事件。示例的 NWIS-1 使用真实美国地质调查局的河段与水文点事件，定位在 **−80.82712118°, 41.24365594°**。第二条真实事件 NWIS-2 位于宾夕法尼亚州 Chartiers Creek，定位在 **−80.08066385°, 40.43970843°**。另有三个模拟巡检事件。逆向巡检跨三个真实源部件；另一项只覆盖 90–100，缺少的 100–110 列入异常表。所有源数据可离线复现。[数据与许可](samples/SOURCES.md)

## 换成自己的数据

|路线 CSV 列|填写方式|
|---|---|
|route、part|文本路线标识与部件标识，保留前导零。不同表的 route 须一致。|
|seq|部件内唯一整数点序；文件行顺序任意。|
|lon、lat|WGS84 十进制度，依次经纬度。|
|m|由测量系统给出的量距，与事件使用同一单位及零点。空白会断开前后几何。|

|事件 CSV 列|填写方式|
|---|---|
|id、route|唯一事件标识、匹配的路线标识。|
|type|point 或 line。|
|from_m、to_m|点只填前者。线填两个不同量距；可由大至小。|
|part_hint（可选）|现场台账有部件编号时填写，仅在该部件的标定范围内定位。留空使用该路线全部部件。|
|其他列|原样放入要素 properties.attributes。|

有限 M 的绝对值上限是 10¹⁵，越界的事件逐行记录。CSV 支持 UTF-8 / UTF-8 BOM 和标准引号。经纬坐标沿每条相邻顶点的直线内插；闭区间端点之间的每个原折点均保留。一个部件在空白 M 之间应单调，可递增或递减。折返的量距应按标定部件分开；经度跨日界线须先切开。经纬平面内插适用于局部、已充分加密的河道或道路；M 的轴与地理坐标独立。

## 在地图上复核歧义

1. 在 GIS 中一起打开 [路线部件](demo/route-parts.geojson) 和 [事件](demo/events.geojson)。路线图层每个要素对应一段连续标定，属性含 route、part、最小和最大 M、源点序与顶点数。
2. 打开 issues.csv，按该行 route 过滤底图，用 candidate_parts 查看量距相交的部件。若测量台账、原始巡检记录或独立定位能确认走的是某个部件，把其 part 文本填入该行的 part_hint。
3. 用新输出目录再次运行同一命令。检查新要素的 source_spans 和标定覆盖范围。拼错部件产生 unknown_part；只覆盖请求的一部分时仍报告 partial。缺少区分部件的依据时保留该行待复核。同一部件内部的平台或多个候选不能靠部件名消解。

## 读懂输出

- **located** 表示全程在标定范围中。共享 M 处两组插值坐标在经纬各轴相差最多 1e−12 度视为同一位置，以容纳二进制舍入；正宽度的重叠量距仍报歧义。每个输出部件各自保留为线，当两部件正好在同 M、同坐标相接时允许交接。点在同位置有多个源部件时会列出所有来源。
- **partial** 输出有长度的各段，附 `missing_m` 列出未覆盖的量距边界。覆盖段之间保持断开。跨部件不自动补线。
- **ambiguous_parts / ambiguous_plateau** 表示某个量距有多处候选或碰到等 M 平台；该事件进入异常表，请核对标定。**outside / no_line_coverage / unknown_route / invalid_event** 分别表示超出覆盖、只碰到孤立点、路线无可用标定、事件字段无效。
- GeoJSON 为 WGS84 二维坐标。M、源部件和两端的插值顶点序号存在 `properties.source_spans`。整数点序重复、M 折返等路线输入错误终止整次输出。异常表逐行保留事件错误与可用部分。
- 命令行成功退出表示输出包已生成。请查看汇总里的待复核行数。读入错误退出码为 2。结果先写临时目录再整体发布。

## 需求与依据

2026-12-02 核读 ArcGIS Make Route Event Layer 对表字段和位置错误的定义。点需一路一距，线需一路两距，巡检表可单独维护。PostGIS 的 ST_LocateAlong 会返回匹配的多个位置；ST_LocateBetween 返回与闭区间相交的部分。GDAL ogrlineref 提供标定位置、坐标和区段转换。这里的产品取舍是直接使用已有逐顶点 M，交付独立 GeoJSON、缺口表和来源定位，便于同事无需原 GIS 工程复核。可观察指标为完整、部分、歧义各有几项，以及断段间错误连线数量。[ArcGIS](https://doc.esri.com/en/arcgis-pro/latest/tool-reference/linear-referencing/make-route-event-layer.html) · [PostGIS 点](https://postgis.net/docs/ST_LocateAlong.html) · [PostGIS 区间](https://postgis.net/docs/ST_LocateBetween.html) · [GDAL](https://gdal.org/en/stable/programs/ogrlineref.html)

Python 3.12.14 和 GDAL 3.10.3 实测。GDAL 仅用于独立重开成品。源码和样本打包脚本由本项目编写。[阶段记录](HISTORY.md)
