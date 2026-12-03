# 台站接缝 · Seamseed

收到一批地震台站波形文件时，文件先后顺序与测量时间可能不同。Seamseed 从本地 miniSEED 3 文件按源标识重建可信记录头的时间覆盖，指出应回查哪个文件、哪条记录、哪个字节位置。日常运行只需 Python 3.9 或以上的标准库。

## 运行

从本目录执行。可用多个输入文件，程序保留参数中的文件顺序和各文件内的原始顺序。

```sh
python3 seamseed.py data/ge-wlf.ms3
python3 seamseed.py --tolerance-ns 0 data/ge-wlf.ms3
python3 seamseed.py --format json demo/scenarios/removed.ms3 > removed-report.json
python3 seamseed.py demo/scenarios/bad-crc.ms3
sh demo/replay.sh
```

第四条演示命令返回 1，同时输出其余可用记录的结果。输入完整时返回 0，包括可解释的间隙和重复。输入无法读取、结构截断或存在被排除的损坏记录时返回 1。参数错误返回 2。JSON 含逐记录索引、各源汇总、事件列表和文件级问题，事件中的 left/right 对应 records 数组的索引。文件偏移从 0 开始。完整的正常输入结果见 [demo/observed.json](demo/observed.json)。

## 按观察窗口交接日档

给定预期取数起点和独占终点，程序按 UTC 午夜分割窗口，并为每个源输出应有时长、实际覆盖并集、未覆盖时长和精确覆盖比例。日期写作 YYYY-MM-DD 表示当日零点，时间写作 YYYY-MM-DDThh:mm:ss[.纳秒]Z。下面的四分钟窗口跨过 5 月 1 日零点，前后两段的分母分别为 30 秒、210 秒。

```sh
python3 seamseed.py --window 2024-04-30T23:59:30Z 2024-05-01T00:03:30Z --format daily-csv data/ge-wlf.ms3
python3 seamseed.py --window 2024-05-01 2024-05-02 --format gap-csv demo/scenarios/bad-crc.ms3
python3 seamseed.py --window 2024-05-01 2024-05-02 --expect-source FDSN:XX_EXPECTED__H_H_Z --format json data/ge-wlf.ms3
python3 demo/day_handoff.py /tmp/seamseed-handoff
```

真实观测中，垂直通道在两个日期切片分别覆盖 19.65 秒、188.95 秒。第二个切片的未覆盖合计 21.05 秒，包括凌晨两个记录间 1 微秒及最后一条记录之后的 21.049999 秒。交接演示会重开 JSON 与两份 CSV，按参考库实际解码的 12,201 个样本独立核对六行日表，再重新打开原波形按 12 个边界引用查回记录头。[逐日摘要](demo/v3/daily.csv) · [未覆盖区段与偏移](demo/v3/gaps.csv) · [完整索引](demo/v3/handoff.json) · [重开验证](evidence/v3/reopened.txt)

- **daily-csv** 每个源每天一行，首末日按观察窗口裁剪。coverage_fraction 是 covered_ns / duration_ns 的有理数。intersecting_records 计入每一条相交的可信记录，重复和重叠的覆盖时长只计一次。
- **gap-csv** 列出日内所有正未覆盖时段，包括容差内的 1 微秒。leading、interior、trailing、whole_slice 分别指切片首部、内部、尾部和全片。左右文件及偏移指向同一切片内相邻的可信记录。边缘侧没有对应记录时为空值。CSV 的损坏记录和文件级诊断输出到标准错误。
- **json** 保留整批记录索引和未裁切的事件。window.days 专门保存窗口内的日表、覆盖并集及未覆盖区间。区间端点有精确的 start_offset_ns、end_offset_ns，均从该行切片起点开始计算。UTC 字符串四舍六入、恰半取偶至纳秒。
- 默认列出输入中有有效 CRC 及可读标识的源。每个 `--expect-source` 额外登记一个应到通道，整天无可信数据也会得到 whole_slice。仅靠输入文件无法知道一个完全未出现的台网清单。日表只描述交付文件的覆盖，台站停机需要另查运行记录。

## 首次复核

随附观测来自 GEOFON 的 GE.WLF 东、北、垂直三分量，实际覆盖跨过 UTC 午夜。三分钟请求返回 29 条完整记录，共 12,201 个整型样本。参考库确认版本转换保留了每个样本值、起点、源和采样率。东分量起点为 2024-04-30 23:59:53.750000000 UTC。每个通道有一处 1,000 ns 的正接缝，默认容差将其记为 within_tolerance。严格零容差会列出三个 gap。原始数值及出处见 [观测授权和转换记录](data/ATTRIBUTION.md)。

| 工作演练 | 复核动作与应看到的证据 |
| --- | --- |
| removed.ms3 | 垂直通道少一条 411 样本记录，前后头部界定 20.55 秒缺口 |
| duplicate.ms3 | 北通道同一条 419 样本记录出现两次，列出两端偏移，覆盖并集时长不变 |
| shuffled.ms3 | 垂直通道的三条记录调换位置，报告一次文件顺序回退，各通道覆盖不变 |
| rate.ms3 | 单条垂直通道记录改为 10 Hz，出现两次速率变化和 20.8、0.2 秒两处重叠 |
| bad-crc.ms3 | 偏移 1078 处的存储 CRC 为 9c8df5e4，重算得 57db8e41，可信覆盖中留下 20.55 秒间隙 |

表中五项均为对真实记录的**人为修改**。结合 bad-crc 样例中的 gap 和 excluded 记录，可以把复查集中到读取失败的记录。仅凭时间索引无法判断仪器是否停机。[修改脚本](tools/scenarios.py) · [坏 CRC 完整结果](demo/bad-crc.txt)

## 时间与可信度

正采样率 r 表示每秒样本数，负值的绝对值表示每样本秒数。每条记录提供半开区间 [首采样时刻, 首时刻 + n × 采样周期)。模型对 IEEE 754 头部值做有理数运算，报告中的 duration_ns、period_ns 和总量都是整数或分数字符串。UTC 显示取最近纳秒，正闰秒使用已知的 1972–2016 插入日期。当前可显示公历 0001 至 9999 年，未来新公布的闰秒需要更新表。对于重叠，负偏差是两条区间实际交集的相反数，完全包含时等于被包含记录的负时长。gap、overlap、within_tolerance 都提供 signed_delta_ns，绝对值等于 duration_ns。等于阈值归入 within_tolerance。默认容差 1,000 ns 针对这个样本，可在命令行更改。容差只改变事件分类，时长统计保留原始差值。

程序流式读二进制头和载荷，按整条记录首尾核验 Castagnoli CRC。可解析记录保留源、偏移、长度、发布版本、标志和可选 timing_quality。CRC 错误、无效时钟或无法解释的采样率会将该记录从覆盖中排除。零样本只建索引。对于 FDSN 定宽波形编码 1、3、4、5，另外按每样本 2、4、4、8 字节检查可容纳的最大数量，超出即排除。payload_check 指明所用检查，压缩数据由头部与 CRC 支持覆盖估算。[数据编码规范](https://docs.fdsn.org/projects/miniseed3/en/latest/data-encodings.html)无有效区间的源仍可在 records 中定位。单记录上限 64 MiB，记录头索引和事件保存在内存中。同一文件无法确定下一帧起点时，记录错误偏移并停止扫描该文件，继续其他文件。

对每个源按起点排序，累积区间并集，保存已覆盖的最晚终点与提供它的记录。这样，短记录完全嵌套于长记录时，后继记录仍以长记录的终点判定接缝。完整字节相同记为 duplicate。重复时间但字节不同按 overlap 处理并保留双方发布版本。rate_change 比较去除完全相同记录后的起点排序序列。同一起点先排覆盖更长的记录。sources 汇总的分母为该源最早到最晚记录的时间跨度。显式观察窗的统计另见 window.days。

主程序只核验载荷字节的 CRC 与记录头界定的覆盖。样本内容解码用于随包转换的独立核验。对自己的档案需要物理量分析、传感器响应或编码解压时，应另行使用波形处理库。

## 参照、需求与差距

- EarthScope MUSTANG 的 num_gaps 供资料管理员判断通道采集、传输和归档中的空段。其实现以 UTC 日界作为预期覆盖边缘，以采样间隔为计数条件。本工具面向片段和多文件重交付，以显式纳秒阈值呈现原始偏移，V3 增加了指定窗口和每日未覆盖清单，保留短于阈值的原始空段供换算。[MUSTANG 缺口定义与算法](https://service.earthscope.org/mustang/metrics/docs/1/desc/num_gaps/)
- FDSN miniSEED 3 定义给出 40 字节小端固定头、负采样周期和整记录 CRC 置零规则。使用官方 TQ-TC-ED 二进制与 JSON 实测对照 12 个字段，包括起点、计数、CRC 和时钟质量。这里只读取覆盖需要的扩展字段。[规范](https://docs.fdsn.org/projects/miniseed3/en/latest/definition.html) · [官方参考向量](https://docs.fdsn.org/projects/miniseed3/en/latest/appendix.html) · [核验结果](evidence/v1/fdsn-reference.txt)
- EarthScope libmseed 3.1.9 的 msr3_repack_mseed3 处理记录头、压缩载荷与 CRC。本项目用同一库独立解压往返两侧记录，主扫描器则使用 Python 实现。libmseed 还支持其他版本、编码和复杂的 trace 管理。[repack 实现](https://github.com/EarthScope/libmseed/blob/v3.1.9/pack.c) · [原始解码比对结果](evidence/v0/libmseed.txt)
- ObsPy Stream.get_gaps 返回通道、相邻时间、差值和样本差额。这里额外维护字节偏移及 CRC，并保存重叠并集。本工具未实现 ObsPy 的 trace 处理工作流。[ObsPy Stream.get_gaps](https://docs.obspy.org/packages/autogen/obspy.core.stream.Stream.get_gaps.html)

## 验收与重放

```sh
python3 evidence/v0/probe.py
python3 -m unittest discover -s tests -v
sh demo/replay.sh
python3 demo/day_handoff.py /tmp/seamseed-handoff
sha256sum -c evidence/v3/fingerprint.sha256
```

初次运行无需网络。若要逐样本重验从 v2 至 v3 的转换，可运行 `sh tools/rebuild.sh`，需要联网以及 curl、tar、cc、make、sha256sum、cmp。脚本按 SHA-256 验证参考库源码，在临时目录重建并与发行包字节比对。重新核对 FDSN 参考向量可按下列命令运行，两个官方文件仅下载至临时目录。

```sh
base=https://docs.fdsn.org/projects/miniseed3/en/latest/_downloads
curl -fsSL "$base/deb152626dc8f57aa56bd66bd8884051/reference-sinusoid-TQ-TC-ED.mseed3" -o /tmp/fdsn-reference.ms3
curl -fsSL "$base/fd7f391ddd87b5d84dad05dbb75bfb37/reference-sinusoid-TQ-TC-ED.json" -o /tmp/fdsn-reference.json
python3 tools/check_reference.py /tmp/fdsn-reference.ms3 /tmp/fdsn-reference.json
```

[evidence/v0/plan.md](evidence/v0/plan.md) 保留先验目标和风险，[迭代记录](ITERATIONS.md) 记录 V0 至 V3 的实测变化。原创建置代码与文档采用 [MIT 许可证](LICENSE)。数据与其变体遵守 [GEOFON 署名条款](data/ATTRIBUTION.md)。
