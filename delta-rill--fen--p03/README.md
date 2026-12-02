# Delta Rill · 时间戳间隔编码实验

对一个长时间连续采样、偶尔断连的设备，同一套压缩参数可能帮忙，也可能增加存储量。Delta Rill 提供 Rice、LEB128 与块内择优的混合编码，测量重复时间戳、局部尺度改变和稀有极端间隔如何影响总字节数。读者可以换上自己的时间序列，检查结果是否仍成立。

**在声明范围内获得支持。** 对预定 16 个配对种子、每块 32 个差分，几何小间隔使 Rice 平均少用 4.352 位/差分，每个对齐的 32 值块恰有一次长断连时，它多用 14.125 位/差分。分布每 101 个值切换时，32 值块比单一大块平均少用 3.164 位/差分。16 个种子的方向分别一致。[实验协议](PROTOCOL.md) · [原始逐次结果](evidence/runs.csv) · [所有设置与范围](evidence/summary.csv)

## 使用与复现

需要 Python 3.10 或更新版本和本地磁盘。下述命令在本目录执行。自定义输入每行一个十进制时间戳，可加空行与井号注释。允许相同值，采样单位自行选定。输出文本统一为每行一个十进制值。

~~~sh
python3 rill.py encode example.txt /tmp/example-rice.drl --codec rice --block 32
python3 rill.py encode example.txt /tmp/example-leb.drl --codec leb
wc -c /tmp/example-{rice,leb}.drl
python3 rill.py decode /tmp/example-rice.drl /tmp/example-restored.txt
cmp example.txt /tmp/example-restored.txt
python3 rill.py encode example.txt /tmp/example-hybrid.drl --codec hybrid --block 32
python3 -m unittest -v
python3 evidence/v0_oracle.py
python3 experiment.py --out /tmp/rill-results
diff evidence/runs.csv /tmp/rill-results/runs.csv
diff evidence/summary.csv /tmp/rill-results/summary.csv
python3 followup.py --out /tmp/rill-results
diff evidence/followup.csv /tmp/rill-results/followup.csv
~~~

空文件、单值、零差分、跨块尾段和最大 u64 均可往返。解码会核查截断、越界、尾部垃圾和非零补位。合法输出通过同目录临时文件替换目标。输入输出必须指向不同路径。[二进制格式与手算向量](FORMAT.md)

## 方法与结果

每次先记录绝对首值，随后编码相邻时间戳之差。LEB 按七位分组，以一个或多个整字节存储每个差分。Rice 将块内每个值分成一元商和定长余数，逐块选择最短码长参数。公共头、块长、参数标签、块末补位都计入实测文件长度。测试脚本生成真实码流并解码逐项核对，记录两端摘要。原始 CSV 的输入摘要基于大端 u64 连接，便于独立重写。[公式与推导](DERIVATION.md)

| 场景 | 预定比较 | 平均差（位/差分） | 种子差范围 |
| --- | --- | ---: | ---: |
| 几何小间隔 | Rice32 减 LEB | −4.352 | −4.477 到 −4.258 |
| 每 32 值一次断连 | Rice32 减 LEB | +14.125 | +13.992 到 +14.242 |
| 101 值周期换挡 | Rice32 减 Rice1024 | −3.164 | −3.234 到 −3.078 |
| 长全零 / 短全零 | Rice32 减 LEB | −6.734 / +8.000 | 确定性对照 |
| 127/128 等边界循环 | Rice32 减 LEB | +1.375 | 确定性对照 |

16 个种子是对合成生成器的次序和取值采样。每块必有一个断连的构造让异常值的影响显现。时间戳单位、分布、离群值密度和块长都可能改变排序。本研究只测单调整数时间的无损存储体积，不推算 CPU 耗时、耗电或设备实际写放大。每块 Rice 参数由该块本身选取，单块大参数方案需要看到更多未来样本，具有更高的缓存与输出延迟。

## 保持断连次数与间隔完全相同，结果还会一样吗？

将每条断连轨迹中的 32 个大间隔稳定移至末尾，观察到 16 个配对种子全部反转。Rice 相对 LEB128 由平均多用 14.125 位/差分，转成平均少用 4.362 位/差分（范围 −4.453 至 −4.242）。种子 0 的 LEB 文件在两种排列下均为 1,137 字节，Rice 则从 2,948 变为 580 字节。排序保持所有间隔、总历时和样本量，仅改变块内混合程度。这项审查后对照说明断连与块边界的相对位置是 H2 的必要限定。[配对与外部样本的原始记录](evidence/followup.csv)

## 块内择优能挽回多少空间？

混合模式允许每块在 Rice 与 LEB128 之间选择，255 标签标记后者。选用 LEB 的块仍付一个标签字节。给定相同块长，混合流不会比纯 Rice 大；相对纯 LEB 的膨胀最多为 2 个配置字节加非空块数。这由逐块取较小字节数直接推出。种子 0 的分散断连使用了 32 个 LEB 块，文件为 1,171 字节，比纯 LEB 多 34 字节。聚集断连使用 32 个 Rice 块，文件为 580 字节。

外部案例取自 USGS 2024 年 1 月 1 日全球 M≥1 目录中的 332 次地震。它记录事件发生时间，与设备固定采样的触发机制有别。锁定此查询和数据后才运行编码对比。比较使用了同一事件的 331 个相邻间隔，输出为**完整文件字节数**。[数据快照及提取说明](data/README.md)

| 时间表示 | LEB128 | Rice32 | 混合32 | 混合选择 LEB 的块数 |
| --- | ---: | ---: | ---: | ---: |
| 毫秒（原精度） | 996 | 835 | 835 | 0 / 11 |
| 微秒（毫秒精确乘 1000） | 1,448 | 1,249 | 1,249 | 0 / 11 |
| 秒（截去小数） | 548 | 423 | 423 | 0 / 11 |

秒级行是有损的时间预处理，各编码器对处理后的输入均无损。毫秒改用微秒仅改变整数单位。此案例给出一个独立采集源上的实际大小；三行共享事件，不能充当三次独立采样。

## 参照与差距

| 实际查看的资料 | 从中采用的机制 | 本项目的范围和已知差距 |
| --- | --- | --- |
| [RFC 9639，§9.2.7.1–2](https://www.rfc-editor.org/rfc/rfc9639.html#section-9.2.7.2) 的分区与 Rice 示例 | 使用 38、k=3 的码字独立校对位序，统计参数与填充 | FLAC 针对音频含预测器和逃逸分区，本实验直接处理无符号间隔 |
| [WebAssembly Core，binary integers](https://webassembly.github.io/spec/core/binary/values.html#integers) 的无符号整数语法 | 基线每字节七位有效载荷，检查 u64 上限 | 此格式规定最短写法；WebAssembly 还允许界限内的延长编码 |
| [Apache Parquet，delta encoding](https://parquet.apache.org/docs/file-format/data-pages/encodings/#delta-encoding-delta_binary_packed--5) 的帧与微块说明 | 独立保存首值与总数，对局部分组元数据收费 | Parquet 还可减去块最小差并打包定宽数值，本项目没有实现 Parquet 文件兼容 |

项目号 20261201-fen-781d-P03，负责人 /root/p03，目录 delta-rill--fen--p03。研究对象为计时序列与可逆码流；同期相邻课题登记的 PNG 滤波研究处理像素行和 DEFLATE。验收包括逐值恢复、位预算与文件长度相符、三条可反驳假设得到明确结果，以及对负结果与输入边界的可重复核查。[阶段记录](STAGES.md)

## 交付核对

已复验版本 `7c74a649cfc0`。可在本目录运行 `python3 experiment.py --out results`。[最终独立复验](../_lab/batches/20261201-fen-781d/reviews/P03-final.md) · [批次记录](../_lab/batches/20261201-fen-781d/report.md)
