# 图幅落界

收到带有 TFW、PGW 或 JGW 的图像时，先核对第一格中心，再看实际外缘。图幅落界读取地图定位文件的六行数值，输出一个图幅的四角、外包框和 GDAL 变换，支持从像元查地图位置，也能从地图点找到归属格。所有命令都在本目录运行。

![旋转图幅的实际足迹、栅格线和外包框](evidence/footprint.png)

## 用一份真栅格走完检收

Python 3.10+ 可运行手输尺寸的全部计算。通过图像读取尺寸需要 PATH 中的 GDAL 3.x 命令行工具。本项目实测 Python 3.12.14、GDAL 3.10.3。

```sh
python3 footfall.py --image examples/egm96.tif --crs OGC:CRS84 inspect
python3 footfall.py --image examples/egm96.tif --crs OGC:CRS84 pixel 0 0
python3 footfall.py --image examples/egm96.tif --crs OGC:CRS84 locate 109 31.25
python3 footfall.py --image examples/egm96.tif --crs OGC:CRS84 geojson > sheet.geojson
```

这张 EGM96 窗口宽 12、高 8，首格中心是东经 108°、北纬 32°。左上外缘在 (107.875, 32.125)。第三条命令返回列 4、行 3。可直接在 GIS 中打开已导出的[图幅外缘](evidence/egm96.geojson)。真实数据来源和截取命令见[样本说明](examples/README.md)。

下例仅用 Python 标准库。旋转图幅中的点 (400005, 3800020) 位于外包框内，反算得到图幅外的行号，输出 `inside: false` 和 `cell_col_row: null`。返回的连续坐标保留给接收员排查偏移。

```sh
python3 footfall.py --size 24 16 --world examples/tilted.pgw inspect
python3 footfall.py --size 24 16 --world examples/tilted.pgw locate 400005 3800020
```

## 输入与读数

- 输入顺序为 A、D、B、E、C、F，每行一个有限十进制数，支持科学计数和 UTF-8 BOM。给出 `--image` 时可发现同名的缩写、全扩展名加 w 或 .wld。候选有多个时用 `--world` 消除歧义。输入文件按只读方式打开。
- 六参只给出平面定位。请从交接材料取得坐标系，用 `--crs` 声明。地图参数固定为 GIS 的 x、y，地理坐标采用经度、纬度。没有 CRS 仍可检查本地坐标并正反算。WGS84 局部图幅支持 RFC 7946 导出，要求 `OGC:CRS84` 或 `EPSG:4326`。超出经纬度范围、经度跨度超过 180° 与投影坐标的导出会说明原因并退出。
- 图像列、行从零起，整数指像元中心。相邻两格的中线上归入列号或行号较大的一格；左、上外缘计入，右、下外缘排除。四角名称 UL、UR、LR、LL 均按图像方向排列。因此图像左上角可以和外包框的西北角位于不同位置。
- 每步一列，地图增加 (A,D)；每步一行，地图增加 (B,E)。首格左上外缘为 (C − (A+B)/2, F − (D+E)/2)。原生面积单位为地图单位的平方。度数坐标的平方不能直接用作地面面积。
- `condition_inf` 是线性部分的无穷范数条件数，≥10⁸ 发出预警，>10¹² 拒绝计算。该工程阈值用于发现扁长、近共线和尺度极端失衡的像元。内部按输入十进制进行有理数运算，同时检查输出坐标以双精度保存时会否丢失单格分辨率。
- `--image … inspect` 还会把所选 world file 的角点与 GDAL 实际采用的变换比较。字段 `gdal_effective_max_corner_delta_native` 是四角的最大平面距离，单位同原坐标。PNG 可能正由 GDAL 读取同一定位文件，此时零差不能证明图幅实地位置正确。
- 结果通过标准输出返回 JSON。格式错误、奇异矩阵或不支持的地理输出返回退出码 2，并将原因写入标准错误。`*.tfwx` 等近似仿射只能显式传入，其误差需要用控制点另行评估。

## 立项目标与证据

本项目 P07 的负责人为 `/root/p07`，目录为 `raster-footfall--8fd9--p07`。目标用户是接收扫描地图、截图图幅或外购栅格的 GIS 资料员。承诺交付可复现的中心与外缘检查、旋转错切坐标查询、归属判断、数值诊断和本地 WGS84 足迹文件。主要风险是旋转时漏掉半个行向量、在边界猜测格号以及把未知单位解释成经纬度。验收方法为手算风险点、独立 GIS 工具逐点对照、真实数据导出和错误输入测试。

**直接需求记录。** 2014-11-02，AnythingMapping 公开描述了 ArcPy 批量导出 JPEG 后，需将 JGW 换算为图像四角的实际流程。原帖示例含图像尺寸与六参，讨论者指出整幅外缘和格中心之间的半格差。该记录支持“批量接收时有人需要从定位文件得到四角”的判断。将反算、旋转和自动核对整合成一个命令是本项目的设计推断。检索于 2026-12-01 UTC。[原始问题](https://gis.stackexchange.com/questions/120659/converting-esri-world-file-jgw-into-xy-corner-coordinates)

| 实际查阅或运行的参照（2026-12-01 UTC） | 能力对照与本项目的边界 |
| --- | --- |
| Esri ArcGIS Pro，《World files for raster datasets》。阅读命名、六参顺序、首格中心、近似 world file 和元数据优先级。 | 实现同名发现、显式选择和真实四角。ArcGIS 可优先采用内嵌定位，本工具固定采用所选 world file 并显示与 GDAL 的角点差。[文档](https://doc.esri.com/en/arcgis-pro/latest/help/data/imagery/world-files-for-raster-datasets.html) |
| GDAL Geotransform Tutorial。阅读六个角点基准系数及半格定义，实际运行 gdalinfo、gdaltransform 和逆向模式。 | 像元坐标输入以中心为零，命令报告可直接传给 GDAL 的六参数。在真实图幅和旋转图幅逐角、逐点验证。[文档](https://gdal.org/en/stable/tutorials/geotransforms_tut.html) |
| Rasterio 1.4.4，《Transforms》。阅读 AffineTransformer 的 xy、rowcol、(0.5,0.5) 例子。未安装或运行 Rasterio。 | 命令统一用列、行，反算同时返回连续中心坐标和落格结果。范围为平面六参，GCP 与 RPC 超出范围。[文档](https://rasterio.readthedocs.io/en/stable/topics/transforms.html) |
| RFC 7946，第 3.1.6、3.1.9、4 节。阅读外环方向、跨日界线及 WGS84 经纬度约定。 | 导出保证闭环、逆时针与经度在前。V1 对需要裁切的图幅给出错误，原生坐标仍可查询。[规范](https://www.rfc-editor.org/rfc/rfc7946.html) |

[阶段记录和独立工具对照](STAGES.md) · [实际 GDAL 原始读数](evidence/v1-gdal.txt) · [测试输出](evidence/v1-tests.txt)


### 精确交接边界坐标

在命令之间传递坐标时，从 `inspect` 的 `outer_corners_xy_decimal` 或 `pixel` 的 `xy_decimal` 复制两个十进制字符串交给 `locate`。这些字段保留投影坐标的全部有效数字，即使像元边长带小数且原点坐标很大，恰落在分界线上的点也依旧归属正确。数值字段可用于一般 GIS 展示，通常会被读取为二进制双精度。

## 为裁切图像生成定位文件

接收只保留原图一块区域的扫描件时，用原始起始列、起始行、宽、高生成六行 world file。行列从零计，区域由整数像元组成。输出保留原旋转与切变，新的原点是裁切图左上像元的中心。

```sh
python footfall.py --image examples/tilted.png window 3 2 7 5 > tile.wld
python footfall.py --size 7 5 --world tile.wld inspect
```

测试将同一区域交给 GDAL `gdal_translate -of VRT -srcwin 3 2 7 5`，独立读回尺寸 7×5 与六个仿射系数均相同。[生成的定位文件](evidence/window.wld) · [回读结果](evidence/window.json)

[独立评审、反例与复验记录](../_lab/batches/20261202-8fd9f3ac07/reviews/P07/)

本目录的程序由本批次编写。当前仓库未为本项目的原创代码指定单独的开源许可证。项目所用资料与第三方工具的出处见上文的参照说明。
