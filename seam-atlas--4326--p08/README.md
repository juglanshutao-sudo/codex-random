# 跨日界线 · Seam Atlas

把 GPS 轨迹、风暴中心或航线中的短经差折线切在 ±180°，让接收方可以按 GeoJSON 的直线语义绘制每一段。结果目录包含可独立打开的 GeoJSON 与可回溯到输入边的切点报告。

## 运行

使用 Python 3.10+ 标准库，实测 CPython 3.12.14。进入本目录运行以下命令。每次选择尚未存在的结果目录；父目录应已存在。

```sh
python3 seam_atlas.py fixtures/kilo.geojson /tmp/kilo-cut
cat /tmp/kilo-cut/cuts.json
python3 -B -m unittest discover -s tests -v
```

也可以把管道输入交给 `python3 seam_atlas.py - /tmp/another-cut`。程序先验证完整文档，再在目标同一文件系统准备两个产物，最后发布目录。无效数据或已存在的结果路径使进程以状态 2 结束。

## 用一场风暴核对结果

NASA 在 2015 年 8 月 31 日、9 月 1 日和 9 月 2 日公布了 Kilo 的中心经纬度。此处只取这三次报位，使用相邻观测间的经纬度线性模型连接。由西经 179.6° 到东经 179.1° 的边向西跨越 1.3°。其中 0.4° 在切点之前，比例为 4/13，两侧切点纬度同为约 23.330769°N。此位置是插值结果，日期标签指原始观测。[NASA 风暴报道](https://www.nasa.gov/missions/aqua/kilo-central-pacific/) · [输入](fixtures/kilo.geojson) · [结果](evidence/kilo/geometry.geojson) · [切点](evidence/kilo/cuts.json)

报告的 `path` 是输入折线坐标数组的 JSON Pointer，`edge` 是边的起点下标（从 0 起），`fraction` 是沿原边的比例。`depart` 和 `arrive` 分别是前一输出段的终点与下一段起点。在原顶点切开时，报告后续边、比例 0。已有 `bbox` 在 V1 会移除，并在 `removed_bbox` 给出位置。示例中 `properties.reported_centers_utc` 仍索引三次原始报位，程序不会给插值位置冒充观测时间。

## 输入约定

- 接受 LineString、MultiLineString、纯线 GeometryCollection，以及装载这些几何的 Feature 或 FeatureCollection。容许空集合与要素的 null 几何。现有多段线的独立部件分别切割。每条输出线以 MultiLineString 表示，原要素分组、顺序、id、properties 和外部扩展成员继续随行。
- 经度范围为 [−180,180]，纬度范围为 [−90,90]。同一条线的每个位置必须均为二维或均为三维；第三维按同一参数插值。重复采样保留。每线至少两个位置，拒绝非线几何、混合维数、非有限数、旧式 crs 声明及重复 JSON 键。
- 经差绝对值大于 180° 时选择较短的经度方向，恰为 180° 时采用原始经差符号。希望经过长弧的航线应事先补入途经点。采用经纬度平面直线，适用于 180° 经线；政治日期变更线的局部弯折和球面大圆另有模型。[RFC 7946 §3.1.1、§3.1.9](https://www.rfc-editor.org/rfc/rfc7946#section-3.1.9)
- 一段连续的边界顶点归于进入一侧，离开时如需换侧就在最后一个边界顶点切开；以边界起始的线归于离开一侧。折返和仅触边不会生成单点碎段。分数以有理数求解，新增非整坐标和报告比例最多保留 34 位有效数字。输入 JSON 属性保留数值的十进制精度。几何坐标最多 1,000 位有效数字，非零值调整后十进制指数绝对值最多 1,000。整个文档在内存中处理。

## 需求与三个参照

1. RFC 7946 §3.1.9 给出跨越日界线须切分以提高交换性的建议，并给出 45°N 上的标准例子。MapLibre GL JS 开发者的示例专门比较跨整张世界图的假横线和跨日界线的目标路径。实际读了其 `createGeometry` 代码，以经度加减 360° 控制渲染；这里输出可供其他消费者独立导入的多段线。没有运行浏览器渲染。[MapLibre 实例](https://maplibre.org/maplibre-gl-js/docs/examples/display-line-that-crosses-180th-meridian/)
2. 实际读了 GDAL 的 `-wrapdateline`、`-datelineoffset` 说明，并用 GDAL 3.10.3 对三次 Kilo 报位执行切割。两套结果的逐点差小于 1e-12 度，ogrinfo 读回一项 Multi Line String 要素。GDAL 还支持多个矢量格式和投影转换，本工具限定 WGS84 GeoJSON。[ogr2ogr](https://gdal.org/en/stable/programs/ogr2ogr.html#cmdoption-ogr2ogr-wrapdateline)
3. 实际阅读 antimeridian 项目的 `fix_line_string`、`fix_multi_line_string` 及 `great_circle` 分支说明。它集成 Shapely 并可处理多边形、球面切点和跨界包围框。这里用线性插值和可追溯的输入边索引，并限定在线几何。未执行该包。[API](https://www.gadom.ski/antimeridian/latest/api/) · [实现](https://github.com/gadomski/antimeridian/blob/main/src/antimeridian/_implementation.py)

## 验证与来源

V0 首先检验最容易产生横贯地图伪线的情形。4 个测试覆盖标准线正反方向、边界折返、沿边界连续行走与三维插值。[V0 记录](evidence/v0.txt)

V1 加入容器与属性保真、切点报告、命令行及原子目录交付。在 500 条固定种子折线中重新连接各片段，对照原始点、方向、插值参数与高度，同时检查每段经差 ≤180°。9 个测试通过。[V1 记录](evidence/v1-tests.txt) · [RFC 例子](evidence/rfc/geometry.geojson)

可选 GDAL 对照命令如下。结果路径应未被占用。

```sh
ogr2ogr -f GeoJSON -wrapdateline -datelineoffset 30 /tmp/kilo-gdal.geojson fixtures/kilo.geojson
ogrinfo -al -so evidence/kilo/geometry.geojson
```

源码、项目文档、测试及独立编排的数据文件采用 [MIT 许可](LICENSE)。NASA 示例只收录报道中的坐标和时间事实，不包含原文及图像。RFC 样例只取标准中的数值并由本程序生成结果。其余测试数据由本项目生成。

## 交换包围框

加 `--bbox` 后，程序从完整几何重算每个非空容器和几何的范围。例如 `python3 seam_atlas.py --bbox fixtures/kilo.geojson kilo-box`。跨界区域可得到西界大于东界的 RFC 7946 边界框；输入含二维、三维混合部件时，外层只报告两者都有的经纬范围。空要素与空集合省略边界框。[Kilo 带边界框的结果](evidence/kilo/with-bbox.geojson)

V2 统一管道及路径的 BOM 处理。V3 在经度圆周上合并每个已切分部件覆盖的**整个区间**，去除最大的无覆盖空隙。这使得经过 −170°、0°、170° 的折线保留 340° 的完整包围范围。仅比较三个顶点间隙会截掉这条线的中部。平手优先保留非跨界解，其余平手按经度顺序解决。
