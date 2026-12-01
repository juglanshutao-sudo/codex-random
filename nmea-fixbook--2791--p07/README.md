# 航迹对钟簿

把同一台接收机输出的 NMEA 日志交给对钟簿，得到可以在 QGIS 打开的定位点与可回查原句的异常清单。一个跨年样例中，GGA 在第一行报出 00:00:00.100，第二行的 RMC 却带着 12 月 31 日的 23:59:59.900。程序找到带符号的 200 毫秒差，将定位点正确归到 1 月 1 日，同时留下两行原句。

## 运行

在本目录执行。使用 Python 3.10 或更新版本的标准库，在 Linux x86_64、Python 3.12.14 上实测。无需安装包、地图服务或网络。输出目录须为新名称，其父目录已存在。

```bash
python fixbook.py fixtures/midnight.nmea --out my-fixes
python fixbook.py fixtures/pynmeagps-nmea4sm.nmea --out public-fixes
python fixbook.py --help
```

标准输入示例为 `cat receiver.nmea | python fixbook.py - --out trip-02`。正常审计（含数据异常）返回 0，参数、读写错误返回 2。检查 summary.json 的 issue_count 和 mapped 可区分有异常与无可绘点。现有目录受保护；Linux 上三份输出以同一次目录替换发布。

## 如何查看结果

- [成品样例的定位点](demo/midnight/fixes.geojson) 可直接拖入 QGIS。每条 Feature 对应一组观测，按最早源行排列。id 为这组的第一行号。properties.utc 是 GGA 经 RMC 定日后的 UTC 时刻；仅有 RMC 时来自其自身。只有可靠观测有 Point 几何。几何采用 WGS 84 经、纬度；海拔保存在 alt_msl_m，未作为椭球高写入。
- [逐行异常](demo/midnight/issues.jsonl) 为 UTF-8 JSON Lines，按行号排列。raw 是去掉换行后的原句；message 给出中文说明。多个异常可发生在同一行。candidate_lines 指向时空规则中的候选源行。坏校验的句子只在清单出现，不能为其他点提供日期。
- [处理摘要](demo/midnight/summary.json) 给出输入字节 SHA-256、总行数、各类状态数量、参数和略过的语句类型。完整样例的 17 行输入得到 10 组观测、3 个可绘点和 12 条异常。同一状态可从 sources 继续查看质量码、卫星数、HDOP、RMC 状态、定位模式和原坐标。
- [公开接收机协议样例的结果](demo/public/fixes.geojson) 将第 2、5 行配成同点。原始数据、许可证与哈希见 [样本清单](fixtures/SOURCES.md)。

| 状态 | 解释 | 地图 |
| --- | --- | --- |
| paired | 两句有效，定位差在阈值内，采用 GGA 坐标。 | 点 |
| rmc_only | 有日期的独立有效 RMC，缺 GGA 质量确认。 | 点 |
| gga_only | 只有时分秒，无法定日。 | 空 |
| invalid | 含无效状态、模式、坐标或关键字段。 | 空 |
| conflict | 两组坐标球面距离超过阈值。 | 空 |
| ambiguous | 候选日期不同、同距、或双方争抢另一句。 | 空 |

## 选择匹配参数

默认仅把同一 talker、物理行距不超过 64、UTC 环形时差不超过 350 毫秒的两句作为候选。按绝对微秒差排序，双方须互为唯一最近候选。等距无默认胜者；改变报文到达顺序不会成为等距决胜规则。同一 GGA 的候选若导出多个日期也留作歧义。先后两日记入 RMC，GGA 依据最近的前一日、当日或次日定日。质量判断在配对后进行，因此 A/V 与质量冲突可在同一组看见。

```bash
python fixbook.py receiver.nmea --out survey --tolerance-ms 75 --line-window 40 --conflict-m 12
```

tolerance-ms 包含端点，取 0 可要求时刻完全相同。高采样率日志宜按实际报文延时缩窄它。line-window 按所有物理行计数。conflict-m 使用平均地球半径计算两坐标间的大圆距离，默认 25 米。GGA 质量 1–5 配合有效坐标可绘图；0、推算、人工、模拟及其他未知码保留证据。RMC 只接受状态 A 和空模式或 A/D/F/R/P。nav_status 另行保留，其语义区别于定位有效位。闰秒、超过六位小数的时间都列入 bad_time。两位年份采用固定窗口 1980–2079。

## 核查与边界

```bash
PYTHONDONTWRITEBYTECODE=1 python -m unittest -v
python research/midnight_probe.py
sha256sum -c evidence/fixtures.sha256
ogrinfo -ro -al -so demo/midnight/fixes.geojson
```

OGR 是独立可选读回工具，实测 GDAL 3.10.3，读取 10 个 Point 类型要素，包括空几何。代码与示例按单台设备、单段连续采集设计。缺 GPS 日期、孤立 GGA 或已知中断请查原日志；同 talker 的多台设备混接、系统性的错误日期和接收机本身报告的错误位置无法由一对语句排除。程序在内存中保留来源与结果，适合分段文件。未接硬件，测试样本不代表硬件精度。[需求与参照](research/brief.md) · [迭代记录](research/iterations.md)

## 复核一个有歧义的定位

运行 `python fixbook.py fixtures/ambiguity.nmea --out audit-dates`。[完整异常清单](demo/ambiguity/issues.jsonl) 包含以下三个可独立追溯的判断。

| 行号 | reason | 查看 candidates |
| --- | --- | --- |
| 2 | multiple_dates | 第 1 行 RMC 导出 1 月 1 日（+150 ms），第 3 行 RMC 导出 1 月 2 日（−50 ms）。程序保留两个可能日期。 |
| 4 | equal_nearest | 两个候选来自同一天，对应 −100、+100 ms，等距。 |
| 7 | not_reciprocal | 第 8 行 RMC 优先与时刻完全相同的第 9 行 GGA 配对，peer_best_line 为 9。 |

gga_minus_rmc_ms 始终按 GGA 减 RMC 给出符号。peer_decision 指对方的独立判定，peer_best_line 为对方的唯一首选；如果对方也处于等距或异日歧义，此字段为空。精确十进制时差 0.0006 ms 会排除相差 1 微秒的句对。零米容差将 +180° 与 −180° 经线的同一点和同一极点识别为重合。

[独立审查、冻结源码与最终复验](reviews/README.md)
