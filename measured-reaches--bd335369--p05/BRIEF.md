# 按巡检里程生成路线事件图层

批次 20261202-bd335369 · P05 · C · 负责人 /root/p05

## 目标与价值

让河道或道路巡检人员从已有线路编号及起讫里程生成地图上可打开的事件线段和点。

## 操作

导入带显式 M 值的标定路线部件及事件 CSV，以路线编号加起讫量距定位闭合端点，打开 GeoJSON 并逐行复核未定位项。

## 核心机制

在每个单调量距的连通部件内按 M 分段线性插值，裁出经过的中间折点。缺测跳段保持多线，对重复量值与多候选保留歧义；输入起讫顺序决定输出方向。M 与 XY 距离相互独立。

## 输入与输出

路线表（经纬度、部件、点序、M）和 point/line 事件 CSV → WGS84 GeoJSON、未定位明细和源顶点范围。可用标准库，在 QGIS 或 GeoJSON 阅读器离线打开。

## 与相近工作的差别

trail-stations--1cb6--p16 从 GPX 球面弧长按固定间距生成桩点。此题已有独立标定量距，按业务事件起讫位置切出折线，能处理几何长度与里程比例不符及多部件空档。 同期 f76466f912/P05 转换前后桩号的多解符号坐标。本项将点和区间事件放入真实二维路线，生成地理要素及分段覆盖报告。

## 难点与不确定性

- 路线折返和 M 下降时，按 XY 欧距会选错位置；断开的同号路线可出现相同 M 的多个候选。
- 落在两个部件共同量距端点或量距平台上时唯一位置不确定；超界或跨空档时要显式报告覆盖范围。

## 验收判据

用 M 不等距折线手算端点与中间折点，覆盖逆向区间、恰落顶点、点事件、多部件无连接、平台与重复定位；独立和 PostGIS ST_LocateBetween/Along 的文档例核对常规范围。

## 立项参照

- https://doc.esri.com/en/arcgis-pro/latest/tool-reference/linear-referencing/make-route-event-layer.html
- https://postgis.net/docs/ST_LocateBetween.html
- https://postgis.net/docs/ST_LocateAlong.html
- https://gdal.org/en/stable/programs/ogrlineref.html

## 需求依据

2026-12-02 查阅 ArcGIS 路线事件图层文档，路线及事件表通过动态分段生成可显示的要素；PostGIS 关于量距区间和单点位置的两种几何函数分别给出输出行为。推断为把离线巡检表直接导出 GIS 几何可省逐点制作，检验可定位事件数及跨空档错误连线数。
