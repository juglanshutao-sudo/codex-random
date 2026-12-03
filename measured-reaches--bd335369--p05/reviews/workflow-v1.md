# P05 · V1 独立工作流评审

评审人 `/root/workflow_audit`，未参与实现。2026-12-03 从 `e4393d45ccf0041974a847a1bb7a905ce2e54905` 以 `git archive 提交:项目目录` 导出独立副本，使用 Python 3.12.14 和 GDAL 3.10.3。结论为常规定位、断段和 GIS 打开通过，两项错误处理及交付入口待修。

## 实际运行与读回

```sh
python locate.py samples/routes.csv samples/events.csv demo-out
python tests/check.py
python tests/probe.py
ogrinfo -al -so demo-out/events.geojson
python locate.py independent-r.csv independent-e.csv independent-out
ogrinfo -al -so independent-out/events.geojson
```

- 实拍对应的 USGS/NWIS 事件与原始发布点相距约 0.00204 m。包内四条事件导出三个要素，两条需要复核。GDAL 重开报 EPSG:4326 和三个要素。13 条自带事件检验通过。
- 新建路线 `023`。第一部件按 M 排序的 `(lon,lat,M)` 为 `(1,1,-1),(1,2,3),(4,2,11)`，第二部件为 `(7,2,12),(7,4,16)`。事件 1→10 手算及导出均为 `[(1,1.5),(1,2),(3.625,2)]`。逆向 14→5 读回两段 `[(7,3),(7,2)]` 与 `[(4,2),(1.75,2)]`，记录缺口 11–12。M=11 的点恰在原顶点，另一部件的 M=18 平台进入异常 CSV。
- 取 PostGIS 文档示例中单调的一段 `(1,2,3),(5,4,5)` 作独立手算，M=3 落在 (1,2)，3.5→5 的结果为 (2,2.5)→(5,4)。外部文档按闭区间保留匹配位置。对折返、多点歧义，本产品另有明确的人工复核流程。[ST_LocateAlong](https://postgis.net/docs/ST_LocateAlong.html) · [ST_LocateBetween](https://postgis.net/docs/ST_LocateBetween.html)

## 可复现问题与复验标准

1. **同一位置误判为多候选。** 路线 `cross` 的部件 A 有 `(0,0,0),(0.3,0,3)`，B 有 `(0.1,0,1),(0.1,1,5)`。点 M=1 的两个计算位置均为 (0.1,0)。`locate.py` 使用浮点坐标严格相等判断，CLI 报 `ambiguous_parts`，GeoJSON 漏掉该事件。应导出一个点，列出 A、B 两个来源；把 B 的第一个经度改成 0.1001 后仍应判为歧义。
2. **异常量距使整张事件表失去结果。** 用上面的单调 PostGIS 路线，按顺序填三个点事件，M 为 `4`、`1e1000000`、`5`。运行返回 2、标准错误只有 `decimal.Overflow`、目标目录不存在。`measure` 在范围判断期间触发十进制溢出。复验应导出前后两个要素，中间一行记为 `invalid_event`，整次正常发布。
3. 冻结版 `project.json` 的 `review` 指向缺失的 `reviews/v1.md`。最终索引应能从项目元数据打开独立评审。

评审范围覆盖 CSV→GeoJSON、异常表、GDAL 和同一数据源对照。数据的田野绝对精度、超大路网性能未测。
