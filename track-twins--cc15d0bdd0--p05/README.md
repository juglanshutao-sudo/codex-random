# 同行时标 · Track Twins

**交付 V3** · [已审源码 d5bd66fd](https://github.com/juglanshutao-sudo/codex-random/tree/d5bd66fde8cf65cb06e49bcd783440cbc2ced124/track-twins--cc15d0bdd0--p05) · [p01 复验](../_lab/batches/20261202-cc15d0bdd0/reviews/P05/p01-final.md) · [批次展册](../_lab/batches/20261202-cc15d0bdd0/README.md)

把 Google Earth 的带时刻 KML 轨迹交给 GPX 阅读器，同时留下能追溯到 XML 原文行号的逐点审计。适合整理旧骑行、徒步记录时查清哪些点被保留，以及为什么在某处断开。

## 跑一次

在本目录使用 Python 3.10 或以上版本，运行时只用标准库。第二个参数是将要新建的目录，其父目录应已存在。

```sh
python track_twins.py fixtures/edge705-excerpt.kml ride-result
python track_twins.py fixtures/rest-stop.kml stop-result
python -B -m unittest -v
```

第一条导出 7 点和 1 段，第二条刻意包含残缺输入，导出 4 点和 3 段，退出码为 2。打开新目录里的 `track.gpx` 回看轨迹，打开 `audit.json` 按标记、子轨、槽号、输入行号追溯。`output` 的三个数依次为 GPX 中从 1 起算的轨迹、段和点，值为 `null` 的槽没有导出。

| 同一个源文件中的情形 | 输出与查证方式 |
|---|---|
| 3 个时间与 3 个坐标标签，第 2 个坐标标签为空 | 第 1、3 点分别保留自己的时刻，写在两段中。空位记录为 `coord-empty`。 |
| 3 个时间与 2 个坐标标签 | 缺失位置可能有三种。整条子轨标记 `counts-differ` 并隔离；第 3 个序位只有时间，`coord-absent-at-ordinal` 记录数组长度事实，无法据此定位原始缺口。 |
| 另一个子轨含 2 个正常点 | 独立导出这 2 点。源 MultiTrack 的各子轨始终保留分段边界。`gx:interpolate` 的播放效果不会增加归档点数。 |
| 坐标合法但采用相对地形、海底或默认贴地模式 | 原值和 `elevation_omitted` 原因留在审计中。只有标明 `absolute` 的源高程才写入 `ele`。 |

[公开实测样本的 GPX](evidence/edge705/track.gpx) · [缺槽示例的 GPX](evidence/rest-stop/track.gpx) · [对应的逐槽审计](evidence/rest-stop/audit.json)

## 输入契约与诊断

- 支持 KML 2.2 命名空间中的 Document、Folder、Placemark、MultiGeometry，以及 Google 扩展的 Track / MultiTrack。前缀可变。每一个 MultiTrack 汇成一个 GPX trk，每一个独立的 Track 成为自己的 trk。只读取子轨的直接 when、coord 元素，允许先写完时间或交错写入。
- 坐标按空白分隔的经、纬、可选高程读取。使用十进制定点文本写 GPX，接受有限科学计数法；经度 +180 按等价的 -180 写出。数量、数值、范围和空标签分别报告。单个数字文本上限 128 字符，非零 Decimal 的十进制指数绝对值上限 300。
- 时间接受原日期与换算后 UTC 年份均在 0001–9999 的公历完整时刻。按 XML Schema 1.0 解释时区，Z、+00:00、-00:00 都表示 UTC，最大偏移 ±14:00。24:00:00（包括全零小数）表示次日零时。输出保留小数秒位数。缺日期或时刻、未写时区、闰秒或 UTC 年份越界列为 `when-invalid`。原词法保存在审计。重复或逆序时间保留源的先后顺序。
- `when-empty` / `coord-empty` 表示标签存在而没有数据。`*-nested` 表示标量节点含子元素。`coord-arity`、`coord-number`、`coord-range` 分别指分量数、数字或经纬范围错误。坏槽的后继点从新段开始。
- 成功退出 0。可读文件有丢点、空轨、数量冲突或无 GX 轨迹时退出 2，发布审计及有可用点时的 GPX。解析错误、目标已存在、写入失败时退出 1。工具先在同文件系统暂存结果再发布，重复使用输出路径不会覆盖现有结果。
- 适用未压缩 KML。普通 LineString、图标、样式、姿态与传感器数组不转换。运行内存随输入 XML 和逐槽审计增长。V3 在 GPX 构建后释放源树，并把审计 JSON 逐块写盘。50,000 点、5 段的本机实测中，三次峰值内存中位数由约 233 MiB 降至 119 MiB。七点公开样本两版均约 16 MiB。[复验方法与原始数据](evidence/iterations.md#v3--五万点档案与普通样本对照)

## 需求证据与参照

访问于 2026-12-02。公开报告给出用户操作和结果；以下转换策略与验收口径是本项目据此所作的判断。

| 实读来源 | 观察到的机制或需求 | 项目选择与范围差异 |
|---|---|---|
| GPSLogger 用户问题与作者回应；Google Tracks 旧归档报告 | 记录者对照了同一组点在交错和分块写入后的显示；维护者确认过交错写入问题。早期 GPSBabel 用户还遇到生成 GPX 却没有点。 | 支持旧写入顺序，实际重开 GPX 数点，对无点输出明确返回 2。那份历史缺陷与现行 GPSBabel 分开看待。[GPSLogger #1335](https://github.com/mendhak/gpslogger/issues/1335) · [2013 用户操作报告](https://gist.github.com/anttivs/5227123) |
| Google Earth KML Reference 的 Track、MultiTrack 和实测骑行示例 | 相同序位的数组描述同一采样，空坐标保留位置，MultiTrack 可在停顿处采用播放插值。 | 以记录值归档，在空槽断线并显示原始行号。时刻和位置可回查，Earth 的动画、姿态及传感器仍在原 KML 内。[KML 参考](https://developers.google.com/kml/documentation/kmlreference#gxtrack) |
| GPSBabel 的 `KmlFormat::gx_trk_e` 与 `gx_trk_coord` | 实现逐队列配对，兼容交错排列，读取二维坐标；两表数量有异时终止。 | 保留其成对消费机制，进一步记录每一点的去向，并隔离数量不一致的子轨，使同文件其余有效段仍可移交。格式覆盖集中于 GX→GPX。[GPSBabel 源码](https://github.com/GPSBabel/gpsbabel/blob/master/kml.cc#L304-L365) |
| Mapbox toGeoJSON 的 `gxCoords` 与 `getGeometry` | 分开收集坐标和时刻，并识别 MultiTrack。 | 用命名空间 URI 与直接子节点定位数组，再按位置验证；导出 GPX 段和行级证据。该工具的多格式 GeoJSON 适配未纳入本作。[toGeoJSON 源码](https://github.com/mapbox/togeojson/blob/master/togeojson.js#L143-L192) |
| Topografix GPX 1.1 模式 | trkseg 表达一段连续接收，trkpt 要求合规经纬度；经度正上界为开区间。 | 使用官方 XSD 核过本项目两份实际导出，并保留输出与模式的指纹。[GPX 模式说明](https://www.topografix.com/GPX/1/1/) · [核验记录](evidence/xsd-validation.json) |

## 验收与材料

负责人是 20261202-cc15d0bdd0 / P05 项目作者。承诺是有效位置与其原时刻一一对应、子轨及缺槽边界可回放、读者能解释未输出点。批次主智能体负责独立评审和版本归档。

| 位置 | 内容 |
|---|---|
| [track_twins.py](track_twins.py) | 可直接运行的解析与导出器 |
| [fixtures](fixtures/) | Garmin 实测七点与含空位、交错写入、数量冲突的自制复核输入 |
| [test_track_twins.py](test_track_twins.py) | 从命令行入口实测，包括公开数据逐点比对、缺槽、跨时区、纳秒、数值边界及失败处理 |
| [evidence](evidence/) | V0 反例、实际 GPX、行级结果、XSD 复验和开发记录 |
| [来源与许可](fixtures/SOURCES.md) | 公开样本出处、提取范围、署名和指纹 |
| [版本实录](evidence/iterations.md) | V0 / V1 的目标、实际改变、结果和遗留问题 |
