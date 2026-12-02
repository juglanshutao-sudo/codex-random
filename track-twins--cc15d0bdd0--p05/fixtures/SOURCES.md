# 样本来源

`edge705-excerpt.kml` 的七组时刻、经纬度及第三分量来自 Sean Broeder 使用 Garmin Edge 705 骑行采集的数据。Google 在 KML Reference 的 “Example of Track with Extended Data” 公开了从整段骑行中节选的七点，访问日期为 2026-12-02。我们从官方 HTML 代码块提取两组数值并逐位核对，用简化的自写 KML 包装，改用说明性名称，略去样式、功率、踏频、心率等内容。源示例的 Track 未指定 absolute 高度模式。衍生文件 SHA-256 为 `07a86fdd216b2cb6d7c5613cba1afb14bcee40d0f874909b8b57b1fc619b48d3`。[Google KML Reference](https://developers.google.com/kml/documentation/kmlreference#gxtrack)

页面标示正文使用 CC BY 4.0，代码样例使用 Apache License 2.0。项目使用实测数据事实及自写精简包装；地名、外部源码和整页均未打包。[页面政策](https://developers.google.com/site-policies) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) · [Apache License 2.0](https://www.apache.org/licenses/LICENSE-2.0)

`rest-stop.kml` 是为检验数组缺项和分段行为而编写的虚构输入。其坐标不能用作实测依据。GPSBabel 与 toGeoJSON 作为研发参照，未引入源码依赖。GPX XSD 由 Topografix 提供，作为独立校验输入；项目内记录其散列与实际验证结果。
