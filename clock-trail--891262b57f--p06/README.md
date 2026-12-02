# 相机时钟校准 · ClockTrail

把外业照片抄录表、相机校时记录和 GPX 轨迹交给归档人员。程序生成一张逐照片复核表，标明每个坐标采用的时钟修正和支撑轨段。可在 GIS 中打开 GeoJSON 检查已定位点。程序完全离线，只需要 Python 3.10 或更新版本的标准库。

## 先跑一次巡查样例

在本目录执行。输出目录须为新路径，第二次运行请更换名称。

```bash
python3 -B clocktrail.py --photos samples/photos.csv --anchors samples/anchors.csv --gpx samples/transect.gpx --out run-01
python3 -B -m unittest -v
python3 -B experiments/v0.py
```

样例有 9 条抄录记录。3 条进入位置图层，另 6 条保留在复核表。打开 [复核表](evidence/v1-demo/review.csv)、[质量报告](evidence/v1-demo/quality.json) 或 [地图点图层](evidence/v1-demo/positions.geojson)。巡查方案、坐标、时间和照片名均为原创合成数据，完整来源和手算真值见 [现场设定](samples/ORIGIN.md)。

拿 `DC_0042_float.jpg` 来核算。日期变更线附近的小艇在 40.008 秒内移动约 213 米。相机显示 12:00:21，名义时区 +12:00，修正 −0.996 秒后得到 00:00:20.004 UTC，两端轨迹点的中点在 −180°、−16.4°。相机时间界限为 ±0.206667 秒。在 `DC_0046_sounding.jpg` 的复核行能找到两条候选轨段。查收工记录确认持机人员乘哪条船，再选择相应 GPX 重跑，并保存两次输出用于比对。

## 输入约定

CSV 采用 UTF-8、逗号分隔、有表头，可带 BOM。照片表额外列按原始字符串透传到 review.csv 及定位成功项的 GeoJSON properties；如列名与结果字段重名，依次添加 photo. 前缀直至唯一。quality.json 的 photo_metadata_columns 保存原名到输出名的映射。锚点额外列保存在对应锚点的 metadata。

| 文件 | 必填列 | 填写方法 |
|---|---|---|
| 照片表 | camera, session, file, local | 每行一张。file 是展示用文件名，可含用双引号包住的逗号。同一相机和会话中的文件名唯一。local 例如 2025-07-10T12:00:21.025，必须是无时区的相机原始读数。 |
| 锚点表 | camera, session, local, zone, utc, bound_s | 一行一次看表校时。zone 使用 Z 或 ±HH:MM，utc 例如 2025-07-10T00:00:00.120Z，也可带偏移。bound_s 是人工读数误差上界秒数，有限且非负。 |
| GPX | trk / trkseg / trkpt | 支持常见 GPX 默认命名空间。经纬度用度，时间带偏移。每个连续轨段的时间必须递增。多个文件重复给出 `--gpx`。waypoint、route 和海拔不参与本算法。 |

相机回拨、重新设时、夏令时或更改时区后，为新时基另填 session。相机 ID 和会话必须同时匹配。保存照片原始时间，在复核表读取 `corrected_utc`。只抄录 EXIF 中的拍摄时间，文件系统修改时间可能是复制照片的时刻。本程序入口接受抄录 CSV；可选的 EXIF 采集工具由使用者自行选择。

## 定位判据和误差

1. 使用会话固定偏移把相机读数换算成名义 UTC。多锚点时，在前后相邻锚点间按相机经过时间的比例插值参考 UTC；区间外送回人工复核。若区间内相机经过 600 秒而参考钟经过 600.12 秒，斜率偏差为 +200 ppm。复核表的 `offset_s` 是该张照片的修正秒数，`drift_ppm` 是所用区间的率差。正修正表示真实 UTC 较名义时刻晚。
2. 按相同比例加权两个锚点的误差界，向上取整至微秒。单锚点采用常量偏移，并把“距锚点秒数 × 漂移界 ppm / 10⁶”加到锚点误差。默认单锚点最多支持 21600 秒，漂移界取 100 ppm。用 `--single-max-age` 和 `--single-drift-ppm` 指定有现场依据的值。多锚点结论依赖区间内线性走时和填报的界限。快门分辨率、读表延迟、温度和中途调时需要归档者据实考虑。
3. 校正 UTC 的插值中心在内部按有理数计算。输出 corrected_utc 四舍六入五成双到整微秒，utc_remainder_us 保留与精确值的差（单位微秒，例如 1/2）。轨段覆盖判定使用精确中心。
4. 保留 GPX 的设备、轨和段。两个有效点相距超过 `--max-gap` 秒（默认 60）就新开一段；缺失时间或无定位信号的点也断开。单点只覆盖其自身时刻。从不在两个独立段间补线。
5. 以修正时间为中心检查整个时间界限。仅当它完整落入唯一一个连续段、也不接触其他段时才给出坐标。精确时刻命中原点直接采用该点。其他时刻按纬度和最短方向经度线性插值，正好差 180° 的两端经度无法确定短方向。两端位置间的弯道、停车、GPS 多径均会造成偏差。时间界限和采样间隔均不能换算为绝对定位精度。

## 交接和复核

| 复核状态 | 含义与下一步 |
|---|---|
| located | 对照 left_utc、right_utc、gap_s、segment 复核支撑点，GeoJSON 坐标顺序为经度、纬度。 |
| no_clock / outside_clock_support | 补对应会话的校时记录，或检查文件用错会话。 |
| no_track_support | 照片的时间窗与任何连续段都不相交。查看 quality.json 的各段起止时刻与 split_counts。 |
| multiple_tracks | 时间窗与多个段接触。用 candidates 找到记录器及轨段，核对交接记录。 |
| clock_window_crosses_edge | 时间窗只有部分落入唯一候选段，检查起停时刻和误差。 |
| clock_contradicted | 独立校时观测与该区间的时钟模型冲突。用 failed_checks 的 ID 查 quality.json；核对参考钟和会话后重新归档。 |
| ambiguous_longitude | 端点经度正好相差 180°，需要更多轨迹点才能选定方向。 |

`quality.json` 还保留输入文件名、SHA-256、阈值、校时点、每条轨段名称与起止。段号 gpx1/t1/s2/r1 分别表示第 1 个 GPX、第 1 条轨、第 2 个原始段、第 1 个有效连续段。所有编号从 1 开始。文件错误返回码 2，逐张复核状态仍属于正常运行。生成的三个文件在计算完成后一起发布，已有输出目录会得到拒绝。撤回一次导出只需移走该次输出目录。源文件只读。

## 需求证据与同类工具

公开手册记载的实际操作包括加载 GPX、设相机时区、设置插值时间间隔、拍同步参考照和处理轨迹失联。它们支持这个工作流存在。多设备交接时交付逐张证据能减少返工，是本项目的设计推断，尚无用户访谈或节省工时的现场试验。

| 核查的项目与章节 | 可借鉴做法 | 本项目的取舍 |
|---|---|---|
| [digiKam · GPS Correlator](https://docs.digikam.org/en/geolocation_editor/geoeditor_coordinates.html#gps-correlator) | 可加载多条轨迹，设置相机时区、偏移和插值距离时间限制，并预览关联结果。 | 归档入口使用 CSV 和固定偏移会话，整段采样间隔作为阈值，导出每张照片的两端时间。 |
| [ExifTool · Geosync](https://github.com/exiftool/exiftool/blob/master/html/geotag.html) | 多同步点按分段线性模型校正，文档明确包含外推。 | 借鉴相邻锚点校时。多个锚点之外保留待复核状态。 |
| [GPSBabel · track filter](https://www.gpsbabel.org/htmldoc-development/filter_track.html) | split 可按相邻点时间差分段，seg2trk 可保存原段边界，merge 可合并点。 | 把原段、新分段与文件序号一起保存，重叠进入复核单。 |

2026-12-01 核对上述三个上游项目手册。实现、实验、测试和巡查模拟样例由本项目独立编写，运行无地图服务或网络依赖。Ashland 轨迹点取自 TopoGrafix 公开观测，出处、筛选和许可边界见 [数据记录](samples/ashland/ORIGIN.md)。本项目代码和原创样例采用 [MIT 许可](LICENSE)。使用其他来源轨迹或照片时需要另核其授权。

## 验收记录

V0 中首锚点常量法在构造中点错 0.5 秒，直接平均经度错半圈。V1 端到端测试覆盖三份交付物、整数和亚秒、跨日期、断段、多设备冲突、无校准、固定偏移、不可插值时间、重复导出与源文件哈希。[阶段记录](STAGES.md) · [V0 原始值](evidence/v0.json) · [V1 实测日志](evidence/v1-tests.txt)


## 带独立校时观测的归档

可选参数 `--clock-checks` 接受 UTF-8 CSV，必填列为 check_id、camera、session、local、utc、bound_s。当地读数和参考钟 UTC 的写法与锚点一致。检验表独立于拟合表；ID 或同会话时间重复、或与拟合锚点复用同一时间会令整批返回 2。quality.json 的 clock_checks 逐条给出预测时刻、残差（预测减参考）、两项误差界之和以及判定。

当残差绝对值超过模型界与参考界之和，两锚点之间的对应开区间停止产出坐标。单锚点会话在发生矛盾后，除锚点自身的直接观测时刻外全部送回复核。边界相等算一致。无支持区间和未知相机会话在质量报告中列明。检验点稀疏时，其他区间仍可能有未经观测的异常。

在项目根执行以下命令，两次输出均使用新路径：

```bash
python3 -B clocktrail.py --photos samples/ashland/photos.csv --anchors samples/ashland/anchors.csv --gpx samples/ashland/support.gpx --clock-checks samples/ashland/checks.csv --out ashland-pass
python3 -B experiments/score_ashland.py ashland-pass
python3 -B clocktrail.py --photos samples/ashland/photos.csv --anchors samples/ashland/anchors.csv --gpx samples/ashland/support.gpx --clock-checks samples/ashland/checks-contradiction.csv --out ashland-flagged
```

实录活动轨迹来自 2002 年的一场山地自行车赛。9 个支撑点用于计算，另 8 个 GPS 点用于比较。相机抄录表及校时观测完全模拟。插值相对留出 GPS 点的中位偏差为 5.764 米，最大 16.962 米。模拟读钟对照下 8 张获得坐标，给第二个检验观测加 3 秒后，4 张获坐标、4 张因该区间矛盾待复核。[真实轨迹的来源和选点](samples/ashland/ORIGIN.md) · [正对照输出](evidence/v3-ashland/quality.json) · [局部矛盾复核表](evidence/v3-contradiction/review.csv) · [逐点误差](evidence/v3-distance.json) · [14 项测试](evidence/v3-tests.txt)
