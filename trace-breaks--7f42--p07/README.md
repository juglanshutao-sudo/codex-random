# 断迹簿 · Trace Breaks

实地测绘采集时，长时间停机、时钟回拨或大幅位移会让 GPX 在两次采样间画出可疑的直线。断迹簿列出相邻点的位置、原始时间、球面距离和命中原因。逐条决定哪些边保留，哪些边需要在第二个点前开启新段，再导出 GPX 1.1。原始采样可以随文件摘要和 JSON 决策记录回查。

## 从记录到可重开的 GPX

需要 Python 3.10+、lxml 5–6 和支持同目录硬链接的文件系统。已在 Linux、Python 3.12.14、lxml 6.1.1 上运行。依赖已安装时可全程离线。首次安装运行 `python -m pip install -r requirements.txt`。在本项目目录执行以下命令，每轮使用新的输出目录。

```bash
run_dir=$(mktemp -d)
python trace_breaks.py scan samples/field-log.gpx --seconds 300 --meters 500 -o "$run_dir/scan.json"
python trace_breaks.py review "$run_dir/scan.json" --cut T1.S1.P4 T1.S1.P6 --keep-rest -o "$run_dir/decisions.json"
python trace_breaks.py apply samples/field-log.gpx "$run_dir/decisions.json" -o "$run_dir/split.gpx"
python trace_breaks.py scan "$run_dir/split.gpx" -o "$run_dir/check.json"
```

样例有两条轨迹、四段、九个轨迹点；导出后六段长度为 3、2、1、2、1、0。重新扫描还能看到两条决定保留的边。可直接打开[导出的 GPX](evidence/split.gpx) 和[逐点决策](evidence/decisions.json)。

`T1.S1.P4` 指第一条轨迹第一段的第四个点。切断指第三点到第四点之间断开。去掉 `review` 的决策参数即可在终端逐条看两个坐标和时间，输入 `c` 切断、`k` 保留或 `s` 保存进度。继续时把已保存的文件作为 `review` 输入并指定新输出文件名。也可以用 `--keep ID`、`--cut ID ...` 作局部更新。`--keep-rest` 将剩余待定项标为保留。未决定完不能导出。JSON 中的原因、距离、时间和点号会在导出时按源文件重算校验，文件字节摘要不同须重新扫描。

## 判读边界

- 默认时差超过 300 秒或距离超过 500 米，即列为候选。严格大于阈值才命中。时间倒退单列原因，无论倒退多少。等价时区表示、零时差、缺时间分别处理。合法的本地日末时间（如 `24:00:00.000+08:00`）按次日零点比较，审计保留原文。缺失、无时区或无法解析的时间记入 `warnings`，默认模式仍可按距离判断。
- `--seconds` 接受非负有限十进制数，包括科学计数法。审计格式 `trace-breaks/2` 将秒阈值写为十进制字符串；读回后按同一数值严格比较。时间戳中的小数位参与时差计算，夹在文字间的 XML 注释、处理指令不改变时间值。距离仍是球面浮点估计。
- 原有 `trace-breaks/1` 数字政策继续按文件已保存的值重放。例如旧文件记录 `49.0`，它只保留了 49 秒这个政策。要恢复更精细的意图，应使用原命令行阈值重新扫描。若新测量与旧决策文件的候选边或数值不一致，导出会拒绝并保留原文件。
- 对于移动速度较快的记录，可在 `scan` 加上 `--match both`，仅列出距离与正向时差双双超限的边。缺时间无法满足双阈值。时钟回拨在两种模式下都需要复核。
- 比较限于同一 `trkseg` 的相邻轨迹点。使用平均地球半径 6,371,008.8 米的球面距离，跨越 180° 时取短弧。这是采样点之间的地表近似距离，不包含高差，不能用于测定实际绕行长度。
- 原有航点、路线、轨迹顺序、点坐标、点扩展及其他对象随原 XML 子树保存。段上有属性、扩展或其他子元素时，可能无法判断数据应归属哪个新段，命中的边都会标为必须保留。点级扩展不会造成此限制。分段时复制原段的 XML 开始标签，以保留扩展中 QName 值依赖的命名空间及重名覆盖。
- 导出新建文件，已有路径会报错。没有切断时逐字节复制源文件；实际切断后由 XML 库重新编码为 UTF-8，序列化的引号、空元素或声明可能变化。
- 识别 GPX 1.1 命名空间和标准轨迹对象，验证所用的坐标字段；不执行完整 XSD 验证。整个 XML 树驻留内存。时间解析以有明确时区的公历四位年份格式为范围，超出范围只用距离。DOCTYPE 声明会被拒绝。

## 实测资料与验收

[克罗地亚 Višnjan 周边驾车记录](samples/upstream-around-visnjan-with-car.gpx) 为 gpxpy 测试集中的 Garmin GPX 1.1，含 104 个轨迹点。阈值 60 秒、200 米时检出 274.38 米和 207.91 米两条边。相同阈值改用 `--match both` 时，因两条边仅耗时 11 秒和 8 秒，候选变为零。[双阈值输出](evidence/v3.txt)。演示决策只在第 32 点前切断，生成 31 点与 73 点两段；这套参数用来演示人工判读，并不能证明车辆失去定位。[原始输出](evidence/v1.txt) · [驾车样本导出](evidence/drive-split.gpx)

```bash
python -B -m unittest discover -s tests -v
```

Garmin 第 73 点距前一点恰好 49 秒。以 `--meters 999999` 隔离时间条件，秒阈值为 `48.999999999999999` 时只命中这一边，设为 `49` 时没有候选。按该边切开后两段各有 72、32 点。[运行与复现](evidence/v4/README.md)

测试通过真实 CLI 新建并重开文件，覆盖正反时差、跨日期变更线、多个原段、按原因复核、保留 XML 对象、源文件变化、已存在路径、手工误改、空段及缺失时间。[迭代记录](ITERATIONS.md)

## 参照与取舍

- OSM 编辑指南中包括断开接收不良时的连线和整理不同交通方式的轨迹。这里将决定记录到精确的两点边界，没有底图或道路匹配，仍需要熟悉当日采集情况的人判读。[Edit GPS tracks](https://wiki.openstreetmap.org/wiki/Edit_GPS_tracks)
- GPX 1.1 用 `trkseg` 表示一段连续采集。本工具沿用现有 GPX 树并保留段级扩展归属，当前仅支持 1.1，不提供 1.0 转换。[Topografix GPX 1.1](https://www.topografix.com/gpx/1/1/#type_trksegType)
- GPSBabel 提供按时间或距离整体分段。这里对每条边留下测量值及取舍，便于审计。当前输入专注单个 GPX，GPSBabel 覆盖的多种设备格式仍需在外部转换。[GPSBabel track filter](https://www.gpsbabel.org/htmldoc-development/filter_track.html)

## 来源与归属

项目负责人为批次 20261201-7f42d6a9 的 P07。原创新代码、中文说明及 `field-log.gpx`、`midnight-scopes.gpx` 及 `fractional-crossing.gpx` 合成边界样本使用 MIT 许可。驾车原件及其派生输出按上游 Apache 2.0 使用。原件的 SHA-256 为 `7c624f58f0675d00f780e258f0004ae7868429c8c9e577f38afda2974b507fe6`。上游文件保持原样。[固定版本来源](https://github.com/tkrajina/gpxpy/blob/120b03988024816a789458383eb9e2fea3b4b3b1/test_files/around-visnjan-with-car.gpx) · [上游许可](samples/gpxpy-LICENSE.txt) · [上游 NOTICE](samples/gpxpy-NOTICE.txt) · [本项目许可](LICENSE)

[独立审查、发现的问题与复验](reviews/README.md)
