# 需求、参照及适用范围

## 谁需要这个工具

一名制图者描述了 105 个成员的面关系在校验时提示不闭合。他先寻找坐标缺口，最后发现有一段边的成员角色填错。另一个 JOSM 工单记录了先下载局部对象时，不完整关系的校验和后续修改之间的落差。两者给出的是具体编辑过程，并未测量需求人口或故障发生率。从中提出的产品判断是：对于本地 XML，返回按关系、角色、way 和节点索引的证据，能帮助编辑者在原图里检验修复假设。合成 fixture 92 用同一对端点上的内外角色重现这一判断。[制图者的原始问题](https://help.openstreetmap.org/questions/41425/how-to-locate-and-diagnose-errors-using-the-josm-relation-editor/) · [JOSM 工单 24425](https://josm.openstreetmap.de/ticket/24425)

| 参照 | 查到的具体能力 | 在本项目中采用的做法和仍有的差距 |
| --- | --- | --- |
| JOSM | 关系编辑器可查看邻接、整理成员，创建多边形时会检查所选 way 能否组成环。 | 端点图按角色评估接续，报告源对象号；用户在编辑器中确认、修改。 [关系编辑器](https://josm.openstreetmap.de/wiki/Help/Dialog/RelationEditor) · [多边形动作](https://josm.openstreetmap.de/wiki/Help/Action/CreateMultipolygon) |
| Geofabrik OSM Inspector | Areas 视图将未闭合、错误角色、重复节点、自交等问题定位到地图。 | 本地快照导出可叠加的坐标证据，把缺成员等无可用坐标的问题留在 JSON；覆盖单次提交的摘录。 [Areas 视图](https://wiki.openstreetmap.org/wiki/OSM_Inspector/Views/Areas) |
| Osmium Tool | export 将 OSM 对象转换为 GIS 要素，支持面关系，默认省略无效几何，可启用错误输出。 | 成功面和逐关系机器可读失败报告同时生成。面向小型 XML 审查，分布式数据、PBF 与磁盘节点索引交给专业工具处理。 [osmium-export 手册](https://docs.osmcode.org/osmium/latest/osmium-export.html) |
| OpenStreetMap Test Data | 每个网格案例给出对象类型、ID 和预期 WKT，部分同时提供默认、位置推断及修复解释。 | 按关系与上游默认结果做拓扑比较，记录主动驳回的合法 OSM 案例。 [测试约定](https://github.com/osmcode/osm-testdata/blob/c6e4383b798f0506e2c801afb297cce3961d83bb/grid/README.md) |

## 独立测试网格

读取上游网格类别 7 每个 `areas.default` 中的所有 `from_type=relation` 条目，共 75 条。每条案例单独从原 XML 组装。对有效目标，用 OGR/GEOS 计算两片面的对称差并要求为空，因此允许环起点及要素顺序不同。对 INVALID 目标，要求工具驳回整条关系。本比较限于几何，未核对上游标签继承规则。样本针对边界条件挑选，不能外推生产地图成功率。

| 比较结果 | V2 | V3 |
| --- | ---: | ---: |
| 导出且面集合等价 | 28 | 33 |
| 参考无效且本工具拒绝 | 25 | 28 |
| 参考无效但本工具放行 | 3 | 0 |
| 参考可解析但本工具拒绝 | 19 | 14 |

V2 漏掉三个只有坐标接触、缺少共用节点的案例（754、771、773）。V3 检查了源节点和源边身份，并支持共享边的多个内环组合。新增匹配来自网格 750、751、783、784、785。剩余 14 条保守差异包括未支持的辅助节点或空角色（728、774–779），连续重复节点（732），外环自折或自触需重新分解（759、760、765、766），多个外环共边（762）及孔洞接触外壳导致拆面（769）。[V2 逐例结果](../evidence/upstream-v2.csv) · [V3 逐例结果](../evidence/upstream-grid.csv)

```sh
git clone https://github.com/osmcode/osm-testdata.git /tmp/rr-grid
git -C /tmp/rr-grid checkout c6e4383b798f0506e2c801afb297cce3961d83bb
/usr/bin/python3 compare_grid.py /tmp/rr-grid /tmp/grid-result.csv
diff evidence/upstream-grid.csv /tmp/grid-result.csv
```

关系结构与 GeoJSON 环的约定另见 [OSM 多多边形说明](https://wiki.openstreetmap.org/wiki/Relation:multipolygon) 和 [RFC 7946 §3.1.6](https://www.rfc-editor.org/rfc/rfc7946#section-3.1.6)。
