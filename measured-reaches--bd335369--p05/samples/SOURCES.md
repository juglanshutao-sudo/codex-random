# 河段与事件的来历

2026-12-02 从 USGS National Map 的 NHD 服务读取高分辨率河流线图层 6 与点事件图层 1。河段编号为 `05030103000067`，名称为美国俄亥俄州 Mahoning River。三条源要素的 permanent_identifier 是 125563761、125572346 和 125572348，共 77 个带 M 顶点。NHD 的 M 是河段内部的百分量距，0 为下游端、100 为上游端。美国地质调查局的目录将 NHD 标为 public domain。衍生的三个 field-* 事件为本工程设计的练习记录。[源服务](https://hydro.nationalmap.gov/arcgis/rest/services/nhd/MapServer) · [许可](https://data.usgs.gov/datacatalog/data/USGS%3A630995a1-c554-4255-a4ed-4cc8e98369e1) · [NHD 量距说明](https://pubs.usgs.gov/fs/2012/3068/FS12-3068.pdf)

随附 source/flowlines.json 保留三条记录的全部响应几何、属性和参考系。source/nwis-event.json 保留点事件的几何与所查属性。原始查询如下，服务会更新，离线快照固定本次复现的输入。

```bash
base=https://hydro.nationalmap.gov/arcgis/rest/services/nhd/MapServer
curl -Gs "$base/6/query" --data-urlencode "where=reachcode='05030103000067'" \
  --data-urlencode 'outFields=OBJECTID,permanent_identifier,reachcode,gnis_name' \
  -d outSR=4326 -d returnM=true -d returnZ=false -d f=json
curl -Gs "$base/1/query" -d objectIds=1 \
  -d outFields=OBJECTID,EVENTTYPE,REACHCODE,MEASURE,SOURCE_ORIGINATOR,SOURCE_DATADESC,EVENTOFFSET \
  -d outSR=4326 -d f=json
```

`python samples/prepare.py` 从已收录的点、线快照重建两个 CSV。真实 NWIS 事件的原始 XY 只用于对照。定位时只读路线编号和 M。两组坐标来自同一机构的关联数据，吻合度描述算法复现程度，实地定位精度应查 NHD 的制图尺度和元数据。


## 第二条真实河段

2026-12-03 在同一 USGS 服务按 reachcode='05030101000073' 查询高分辨率线图层 6。记录 Chartiers Creek 八个源要素、132 个带 M 顶点，截取原始响应的 geometry、attributes、hasM 和 spatialReference 到 chartiers-flowlines.json。点事件图层 1 以 objectIds=2 查询，在上面的 outFields 中增加 SOURCE_FEATUREID。其水文站编号 03085550，点事件 M=78.34392，原始坐标及属性见 chartiers-event.json。使用同样的 outSR=4326、returnM=true 和 returnZ=false。两河的投影及数据授权相同。公开点坐标参与结果校验，CLI 输入仅含路线编号和点事件量距。[在线点记录](https://hydro.nationalmap.gov/arcgis/rest/services/nhd/MapServer/1/2) · [源线图层](https://hydro.nationalmap.gov/arcgis/rest/services/nhd/MapServer/6)
