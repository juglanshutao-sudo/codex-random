# 爬升账本 · RidgeLedger

同一份 GPX 的累计爬升会随转折判定改变。爬升账本同时计算逐点高差和经过垂直迟滞过滤的高差，给出每一笔爬升或下降的轨迹点号。适合整理徒步轨迹、核对发布页数字和检查高程缺口。所有处理在本地完成。

## 从公开步道开始

需要 Python 3.10 或更新版本，仅用标准库。在本目录运行以下命令。

```sh
python -B ridgeledger.py samples/puhoi-track.gpx
python -B ridgeledger.py samples/puhoi-track.gpx --threshold 5 --format csv > puhoi-turns.csv
python -B ridgeledger.py samples/broken-ridge.gpx --endpoints include --format json > broken-ridge.json
```

2026 年 12 月 1 日，我们从 Te Araroa Trust 的当季分段 GPX 包提取了第 19 段 Puhoi Track。步道页列出 271 m 爬升。这份 GPX 有 495 个带高程的点，相邻点相加为 238.43 m 上升、239.43 m 下降。阈值设为 5 m 时，有 13 笔合格高差，共上升 215.30 m、下降 220.97 m。发布页没有说明其高程数据源及算法，两者差值无法据此归因。[步道发布页](https://www.teararoa.org.nz/sections/puhoi-track/) · [GPX 包说明](https://www.teararoa.org.nz/notes-and-maps/) · [样本授权及出处](SOURCES.md)

打开 [导出的 CSV](evidence/puhoi.csv)，筛选 `row=turn`。第 2 笔的起点为第 56 点（20 m），终点为第 146 点（131.1178 m），上升约 111.12 m。到第 151 点出现至少 5 m 的回落，第 146 点才被确认为局部高点。这样可以直接在原始 GPX 的同一轨段找到对应位置。[可重放 JSON](evidence/puhoi.json)

## 计量规则

- 只读取 GPX 1.1 标准命名空间里的 `trk/trkseg/trkpt/ele`。轨、轨段、轨段内的点和连续可读区间（run）都从 1 编号。经纬度、时间、设备扩展、路线和独立航点不参与计算。不会用时间间隔或地理距离猜测断段。
- 一个 `trkseg` 只连接本段相邻的两个可读高程。缺少 `ele` 的点记为 `missing`。重复、空白、非十进制或超过 64 字符的值记为 `invalid`。两者都会切开区间。零和负数均是有效海拔。
- 逐点法累加每一个正差和每一个负差的绝对值。迟滞法先记录局部最高、最低值，直到振幅达到阈值，确定首笔方向。持续更新该方向的极值，等反向位移达到阈值才确认转折。高程相等时保留最早的极值点。阈值可为零，此时结果等于逐点法。所有轨段各自重新开始。
- 默认的 `--endpoints qualified` 保留达到阈值的完整摆幅，未确认的首尾短差舍去。区间结束时，最后一个合格的极值直接结账，标记为 `run-close`。全程振幅不足阈值时累计为零。
- `--endpoints include` 还计入首点到首个合格极值的短差（`opening-residual`）及最终极值到末点的短差（`closing-residual`）。全程不足阈值时计首末净差（`unqualified-net`）。故每个区间的上升减下降恰等于末点高程减首点高程。
- 合计只覆盖可比较的相邻点。没有任何相邻对时，JSON 返回 `null`，CSV 对应数字为空，终端显示 `unavailable`。分项的点数、缺口、相邻对数量用于核查覆盖度。
- 终端保留两位小数。CSV 和 JSON 保留十进制输入精度，JSON 中的米数写成字符串。每笔记录有起止点、起止海拔、有符号高差、决定该笔的点和原因，输入文件的 SHA-256 用于核对版本。CSV 含 `total/segment/run/gap/turn` 行，按行种类读取，跨层相加会重复计数。

## 复核

```sh
python -B verify_v0.py
python -B -m unittest discover -s tests -v
python -B ridgeledger.py samples/broken-ridge.gpx
```

[阶段实验与验收](DEVELOPMENT.md) · [对照资料与数据来源](SOURCES.md) · [含缺口的示例结果](evidence/broken-ridge.json)
