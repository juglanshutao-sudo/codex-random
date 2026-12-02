# 需求与参照

检索、打开并阅读日期为 2026-12-01 UTC。

**需求观察**。GIS Stack Exchange 有地图制作者报告，他要从一个多层级、约 40 GB 的 MBTiles 中提取约 1 平方公里，现有 QGIS 流程崩溃。回答者建议同时按层级、地理范围提取。这为按区域直接筛选现有瓦片的任务提供了具体实例。该实例未要求缺瓦证明；精确覆盖清单和字节溯源是本项目针对交付前检查作出的产品推断。实测规模详见迭代记录，未测试 40 GB 数据。[问题与答复](https://gis.stackexchange.com/questions/409080/clipping-mbtiles-dataset-using-qgis)

| 实际阅读的参照 | 具体比较、借鉴与差距 |
| --- | --- |
| [MBTiles 1.3 规范](https://github.com/mapbox/mbtiles-spec/blob/master/1.3/spec.md) | 阅读 Database、Metadata、Tiles。规范例子中 XYZ 11/327/791 对应 TMS 行 1256。依照其视图接口与行号方向导出，同时保留旧库可用字段。范围核查只覆盖请求，未实现完整的元数据或 MVT 结构验证。 |
| [Mapbox MBUtil README](https://github.com/mapbox/mbutil#usage) | Usage 支持 XYZ/TMS 等目录方案，元数据使用 JSON，导出要求新目录。瓦片验界固定 XYZ，清单同时给源 TMS 行号、地理边界与字节指纹；暂不提供其回写、其他目录布局或 UTFGrid 能力。 |
| [GDAL MBTiles 驱动](https://gdal.org/en/stable/drivers/raster/mbtiles.html) | 阅读 bounds、USE_BOUNDS、ZOOM_LEVEL、透明瓦片、栅格读写段落。GDAL 可用包内 bounds 裁图且允许省略完全透明瓦片。此工具让用户指定期望区域，逐地址计算可供提取的整瓦覆盖。GDAL 支持解码和重采样，本工具保留现有字节。实际与 GDAL 的世界样本做了五张 JPEG 的逐字节复核与解码。 |

以上文档用于接口、语义和交付对照；未将第三方实现或底图纳入源码包。
