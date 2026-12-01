# Delta Rill · 时间戳间隔编码实验

对一个长时间连续采样、偶尔断连的设备，同一套压缩参数可能帮忙，也可能增加存储量。Delta Rill 提供两种可实际读写的二进制编码，测量重复时间戳、局部尺度改变和稀有极端间隔如何影响总字节数。读者可以换上自己的时间序列，检查结果是否仍成立。

**在声明范围内获得支持。** 对预定 16 个配对种子、每块 32 个差分，几何小间隔使 Rice 平均少用 4.352 位/差分，稀有长断连使它多用 14.125 位/差分。分布每 101 个值切换时，32 值块比单一大块平均少用 3.164 位/差分。16 个种子的方向分别一致。[实验协议](PROTOCOL.md) · [原始逐次结果](evidence/runs.csv) · [所有设置与范围](evidence/summary.csv)

## 使用与复现

需要 Python 3.10 或更新版本和本地磁盘。下述命令在本目录执行。自定义输入每行一个十进制时间戳，可加空行与井号注释。允许相同值，采样单位自行选定。输出文本统一为每行一个十进制值。

~~~sh
python3 rill.py encode example.txt /tmp/example-rice.drl --codec rice --block 32
python3 rill.py encode example.txt /tmp/example-leb.drl --codec leb
wc -c /tmp/example-{rice,leb}.drl
python3 rill.py decode /tmp/example-rice.drl /tmp/example-restored.txt
cmp example.txt /tmp/example-restored.txt
python3 -m unittest -v
python3 evidence/v0_oracle.py
python3 experiment.py --out /tmp/rill-results
diff evidence/runs.csv /tmp/rill-results/runs.csv
diff evidence/summary.csv /tmp/rill-results/summary.csv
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

## 参照与差距

| 实际查看的资料 | 从中采用的机制 | 本项目的范围和已知差距 |
| --- | --- | --- |
| [RFC 9639，§9.2.7.1–2](https://www.rfc-editor.org/rfc/rfc9639.html#section-9.2.7.2) 的分区与 Rice 示例 | 使用 38、k=3 的码字独立校对位序，统计参数与填充 | FLAC 针对音频含预测器和逃逸分区，本实验直接处理无符号间隔 |
| [WebAssembly Core，binary integers](https://webassembly.github.io/spec/core/binary/values.html#integers) 的无符号整数语法 | 基线每字节七位有效载荷，检查 u64 上限 | 此格式规定最短写法；WebAssembly 还允许界限内的延长编码 |
| [Apache Parquet，delta encoding](https://parquet.apache.org/docs/file-format/data-pages/encodings/#delta-encoding-delta_binary_packed--5) 的帧与微块说明 | 独立保存首值与总数，对局部分组元数据收费 | Parquet 还可减去块最小差并打包定宽数值，本项目没有实现 Parquet 文件兼容 |

项目号 20261201-fen-781d-P03，负责人 /root/p03，目录 delta-rill--fen--p03。研究对象为计时序列与可逆码流；同期相邻课题登记的 PNG 滤波研究处理像素行和 DEFLATE。验收包括逐值恢复、位预算与文件长度相符、三条可反驳假设得到明确结果，以及对负结果与输入边界的可重复核查。[阶段记录](STAGES.md)
