# Logan River 资料出处

USGS 站号 **10109000**，LOGAN RIVER ABOVE STATE DAM, NEAR LOGAN, UT。以下原件在项目取证时（2026-12-02 UTC）通过 HTTPS 下载，应用运行不联网。

| 本地文件 | 出处与状态 |
|---|---|
| USGS.10109000.base.rdb | [USGS base](https://api.waterdata.usgs.gov/stac-files/ratings/USGS.10109000.base.rdb)，率定 15.1、对数单偏置 1.2、4 个固定点 |
| USGS.10109000.exsa.rdb | [USGS exsa](https://api.waterdata.usgs.gov/stac-files/ratings/USGS.10109000.exsa.rdb)，406 行已移位水位–流量对 |
| USGS.10109000.corr.rdb | [USGS corr](https://api.waterdata.usgs.gov/stac-files/ratings/USGS.10109000.corr.rdb)，406 行水位记录校正 |
| field-measurements.geojson | [USGS Field Measurements 原查询](https://api.waterdata.usgs.gov/ogcapi/v0/collections/field-measurements/items?f=json&monitoring_location_id=USGS-10109000&datetime=2026-08-12%2F2026-10-16&limit=100)，保留原响应中的 feature id、visit id、水位、流量、单位、评级及更新时间 |
| visits.csv | 由 extract_visits.py 从上述 GeoJSON 原件生成。00065 / MeanGageHeight / ft 与同站同次同刻的 00060 / Discharge / ft³/s 配对。来源列保留两个 feature id。[USGS 接口迁移说明](https://api.waterdata.usgs.gov/docs/ogcapi/migration/) |
| simulated-sensor.csv | 本项目人为构造的原始仪器水位 2.62 ft 和公开流量 97 ft³/s；检验仪器修正与水力偏移依次作用。 |
| 三份 JSON 时间清单 | 本项目手工编制的回放假设，以原件头部的时间和控制点为依据；仅供复核，未取得历史逐时率定档案。 |

RDB 头部的 RETRIEVED 是 USGS 文件所载的 2026-10-14 23:55:02。线上 current 资源可能替换，重现时使用随附原件及账本中的哈希。USGS 为数据来源，作品由美国联邦机构发布，通常属美国公有领域，本包保留原文件的 provisional 警示。未使用站标或受托第三方图像。[USGS 使用与版权](https://www.usgs.gov/information-policies-and-instructions/copyrights-and-credits)
