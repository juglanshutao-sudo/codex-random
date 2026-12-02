# 样本来源与授权

**摩纳哥快照。** `monaco.osm` 摘自 OpenStreetMap API 对 relation 1124039 的完整关系读取。关系版本为 77，OSM 记录时间为 2026-11-12T22:09:18Z。保留 14 个外环 way、519 个所引用节点、17 条关系成员引用和 4 个关系标签。导出时移除了编辑者、变更集、对象历史及不参与几何的元数据。API 的完整关系响应也包含辅助对象；样本保留其引用，省略其负载。原始接口会随编辑变化，仓库中的冻结快照可离线复现。[原始接口](https://api.openstreetmap.org/api/0.6/relation/1124039/full) · [关系及历史](https://www.openstreetmap.org/relation/1124039/history)

`monaco.osm` 及其派生边界几何 © OpenStreetMap contributors，按 Open Database License 1.0 提供。公开展示、复制该图层或图版时请保留来源标识。[OpenStreetMap 版权说明](https://www.openstreetmap.org/copyright) · [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/)

**相邻孔洞。** `adjacent-holes.osm` 是 Jochen Topf 维护的 osmcode/osm-testdata 测试网格 785 的原始 XML。作者将仓库文件置于公有领域。它是几何测试数据。冻结提交及同版本的预期 WKT 可供核对。[样本与预期值](https://github.com/osmcode/osm-testdata/tree/c6e4383b798f0506e2c801afb297cce3961d83bb/grid/data/7/785) · [授权说明](https://github.com/osmcode/osm-testdata/blob/c6e4383b798f0506e2c801afb297cce3961d83bb/README.md#license)

**教学样本。** `fieldwork.osm` 与 `fieldwork-repaired.osm` 的经纬度、节点编号、关系及故障均由本项目构造，用于演示两种端点故障。不要上传至 OpenStreetMap。
