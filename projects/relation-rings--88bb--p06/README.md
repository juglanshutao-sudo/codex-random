# Relation Rings · 面边界排查

将本地 OpenStreetMap XML 中的多边形关系转成 GeoJSON，并指出每个被拒绝关系的成员 way、问题节点和已拼好的环。适用于在 JOSM 或 GIS 中定位缺口、检查内外环角色，以及审查一批关系的导出结果。

![实测的摩纳哥行政边界、相邻内环中留下的岛和角色错配的两个端点](evidence/relation-rings.png)

## 运行

需要带 GEOS 的 GDAL Python 绑定。验证环境为 Linux、系统 Python 3.13、GDAL 3.10.3、GEOS 3.13。Debian/Ubuntu 的软件包为 `python3-gdal`。在其他环境中，可用 conda-forge 的 `gdal` 包，并将下面的 `/usr/bin/python3` 换成该环境的 Python。绘图脚本另需 Matplotlib，命令行工具本身不依赖它。

在本目录运行，输出目录名应尚未使用，父目录需存在。

```sh
/usr/bin/python3 rings.py examples/monaco.osm monaco-audit
/usr/bin/python3 rings.py examples/adjacent-holes.osm holes-audit
/usr/bin/python3 rings.py examples/fieldwork.osm field-audit
```

前两条分别导出摩纳哥边界，以及含孔洞和岛的两个多边形。第三条导出一个合格关系并驳回两个示例关系，退出码为 1。可用重复的 `--relation ID` 限定处理对象。输入为单个 OSM 0.6 XML 快照，包含所选关系的成员 way 和节点，数据顺序任意。识别标签 `type=multipolygon` 和 `type=boundary`。行政中心、标签节点与子区关系作为辅助成员记录。

| 产物 | 打开方式与内容 |
| --- | --- |
| `areas.geojson` | 在 QGIS 等 GIS 中加载。每个完整关系对应一个 WGS84 MultiPolygon，保留关系号和标签。外环逆时针，孔洞顺时针。 |
| `issues.geojson` | 将此点层叠加在地图上，在属性表查看坐标可定位的端点、分叉和未共用节点的接触点。 |
| `report.json` | 查询输入关系数、已导出数、被拒数、所有问题、缺失对象编号以及组装路径中的 way 列表。已通过组装的独立环在同一关系其他部分断开时仍可追查。 |

退出码 0 表示所有所选关系已导出，1 表示已写入审查结果且至少一个关系被拒绝，2 表示输入、选择或输出路径有误。结果先在同一文件系统内写好再发布。在一次输出的图层中出现空要素集时，查看 `report.json` 可区分“确实无错误点”与“缺少坐标，只能报告引用编号”。

## 从错误到修复

打开 [现场示例报告](evidence/fieldwork/report.json)。关系 92 的节点 1 和 3 均有两个角色各自留下的端点。`other_role_way_ids` 列出节点另一角色的成员，供回到原图核实。在这个教学例子里，把关系 92 中 way 13 的角色从 `inner` 改为 `outer` 就能闭合。关系 93 的节点 1 与 21 坐标一致且编号不同。`coincident_node_ids` 保留了这一差别。检查数据来源后，在教学副本中把 way 26 的第一个引用改为 1，再导出两个关系即可复验；真实地图中应由制图者判断节点含义。

```sh
/usr/bin/python3 rings.py examples/fieldwork-repaired.osm repaired-audit --relation 92 --relation 93
/usr/bin/python3 -m unittest -v
```

示例修复副本只改上述两处，复验输出为 `2/2 exported`。源 XML 文件始终只读。数据来源及再分发要求见 [样本说明](examples/DATA.md)。

## 几何判定与边界

- 先按角色建立无向端点图。每个闭合分量须能按节点编号唯一行走。缺失成员、角色为空、端点有分叉或成员重复会记录到关系上。可独立判定的闭合分量仍会留下装配证据。
- 对单环先检查坐标重复、跨越 180° 经差和 GEOS 简单多边形有效性。每个内环归入能容纳整环的最小外环，因此支持湖中岛上的池塘。相邻内环具有共用的 OSM 边且内部不重叠时，可以合并孔洞边界，结果保留所围出的岛。最终再核对 MultiPolygon 有效性，以及点、线接触处的节点身份。
- 所有成员使用显式角色。需要推断角色、自触环拆分、外环共边重建、跨日期变更线切割的对象会留给人工复核。按平面经纬度拓扑计算。本工具面向完整关系或区域摘录，内存随快照中节点和引用数增长。一个关系拥有很多彼此邻近的环时，环间复核最多需要二次方数量的比较。

上游 75 条面关系对照中，33 条导出几何与参考一致，28 条参考无效的关系全部拒绝，14 条参考可解析的关系被本工具送去复核。逐例差异与适用范围见 [方法、需求与对照](docs/research.md)。复验记录见 [开发与独立审查](docs/review.md)。
