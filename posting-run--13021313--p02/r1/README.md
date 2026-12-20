# Posting Run R1 · 搜法语 emoji 时，少读几个字节会更快吗？

在 CLDR 法语注释中搜 `visage`，三种倒排索引都返回相同的 146 个符号。游程位图（fill）解码时只读 53 个负载字节，差分整数表（gap）读 148 个。在同一机器的热文件页上，fill 的查询中位时延却是 **39.4 µs**，gap 为 **31.7 µs**。把目标文件页逐次驱逐后，两者的配对差异达不到预先登记的方向门槛。这个例子把编码空间、解码工作量和实际经过时间放到了同一条可复跑查询上。[逐查询观测](evidence/primary/observations.csv)

## 语料与搜索

CLDR 47 的 `common/annotations/fr.xml` 是公开的 UTF-8 编辑文本，内容为符号的法语短名和检索关键词。保留了原文、Unicode-3.0 许可和精确来源版本。仅选择该文件的本地注释，符号按首次出现顺序分配 0–1947 的 docID。把短名和关键词放入同一检索字段，保留重音和连字。3,992 个词中有 2,258 个只出现在一个文档里。[语料、分词与许可](inputs/README.md) · [逐文件 SHA-256](inputs/manifest.json)

在读取命中结果前，先选定 16 个目标符号和意图，再从官方短名冻结实际发送的 8 个单词查询与 8 个双词 AND 查询。例如 `étoile` 命中 13 个符号，`pomme AND verte` 命中 1 个，`camion AND pompier` 命中 4 个。短名保证目标至少能被找回；查询不代表用户日志的流量或未命中比例。每次测量都按 docID 顺序与直接扫描原始 XML 的独立朴素答案逐项相等。1,440 次查询全部通过。[起始意图](inputs/query-plan.json) · [实际查询和出处](inputs/queries.json) · [朴素扫描器](oracle.py) · [全部正确 ID](evidence/answers.json)

## 编码空间与逻辑读量

| 原 PR01 编码 | 3,992 个词的文件总长（B） | 其中解码负载（B） | 文件头及目录（B） |
|---|---:|---:|---:|
| gap，页内 ULEB128 差分 | 129,603 | 17,827 | 111,776 |
| fill，字节填充和字面段 | 141,528 | 29,752 | 111,776 |
| raw，未压缩位图 | 1,085,824 | 974,048 | 111,776 |

按单词文件比较，gap 较小的有 3,825 个，fill 较小的有 127 个，另有 40 个相同。统计包含每个文件的头、两页的偏移以及终止偏移。每个文件均小于本机一个 4,096 字节页。此布局把每个词单独存放；本次创建的三套文件分别都占用 16,351,232 个已分配字节（逐文件 `st_blocks × 512`，不含目录）。把词数据打包成文件会改变该开销。[逐词文件长度、文档频次与内容摘要](evidence/primary/files.csv.gz) · [原始文件分配块与采集命令](evidence/primary/allocation.txt)

“逻辑负载字节”由未改动的原解码器计数。它排除文件头、偏移表、文件页调入、Python 物化和 AND 求交的工作。一元查询解码整个词的 postings，二元查询在冻结的操作数顺序上各解码一遍，再用双指针求交。两次词典查找等索引路径解析在计时前完成。

## 实测时延

下表是各 15 次观测的耗时中位数，单位 µs。每个三元组依次为 **gap / fill / raw**。配对比先将同轮的 fill 时延除以 gap 时延，再取中位；它与直接相除两列中位数可能不同。

| 查询 | 命中 | 逻辑负载（B） | 热文件页（µs） | 冷文件页（µs） |
|---|---:|---:|---:|---:|
| visage | 146 | 148 / 53 / 244 | 31.7 / 39.4 / 43.4 | 179.6 / 188.3 / 214.0 |
| chat | 12 | 14 / 8 / 244 | 15.8 / 17.9 / 25.9 | 150.1 / 165.9 / 158.7 |
| train | 9 | 10 / 12 / 244 | 15.3 / 21.0 / 23.4 | 174.5 / 157.5 / 156.8 |
| cœur AND battant | 2 | 42 / 37 / 488 | 33.5 / 39.3 / 49.5 | 312.7 / 323.3 / 336.4 |

按预登记的描述性判据，主测量中热态有 **15/16** 条查询的时延方向倾向 gap，冷态为 **1/16**（`chat`），其余方向未定。`train` 的冷态中位数排序反转，但只有 10/15 对是 fill 更快。`visage` 冷态的配对比为 1.097，未达到 10% 的差异门槛。小差距、离散页数和逐文件开销限制了可分辨性。全量表同时给出 p50、p95 和有效重复数；每条件 15 个样本的尾部分位数容易受单个观测影响。[全部查询与三个编码](evidence/analysis/report.md) · [协议与方向判据](PROTOCOL.md)

**缓存和计时边界。** 所有文件创建后 fsync。每次查询前，热态先对每个操作数文件的每页 pread 一个字节；冷态对整个文件执行 POSIX_FADV_DONTNEED。两种状态都通过只读、未预触映射的 Linux mincore 核验，核验后关闭准备文件，再开始计时。720/720 次热态全驻留，720/720 次冷态全不驻留。单词文件涉及一个操作系统页，二元查询涉及两个页。本次 720 个热态样本的进程 major fault 增量均为零，冷态的 360 个单词样本为 1、360 个二元样本为 2。计数来自进程级快照。[原始观测](evidence/primary/observations.csv) · [Linux mincore](https://man7.org/linux/man-pages/man2/mincore.2.html) · [Linux posix_fadvise](https://man7.org/linux/man-pages/man2/posix_fadvise.2.html)

三个编码与两种缓存条件走同一查询路径。perf_counter_ns 涵盖打开文件、建立映射、读取头和校验目录、解码、物化命中、求交、关闭映射与文件。语料读取、分词、建索引、路径解析、缓存准备、答案校验和 CSV 写入在计时区间外。15 轮、单进程、种子 13021313；每轮改变查询顺序，并平衡六个条件的位置。Linux 6.18.64，AMD EPYC 9V74，CPython 3.12.14，绑定逻辑 CPU 2，overlay 文件系统。解释器和文件系统元数据可保持热态；mincore 给出计时开始前的文件页驻留快照，宿主、控制器与设备缓冲状态未知。本机小文件时延不足以估计合并索引、并发服务、其他语言或生产搜索的性能。[环境与计时边界](evidence/primary/environment.json) · [六个条件的验收计数](evidence/primary/summary.json)

## 独立重跑后，哪些方向还在？

复现评审从冻结提交 aa2cfeb1 的归档重新生成全部输入和索引，另写解码器核对了 11,976 个词文件中所有 docID。两次文件清单逐字节一致。该评审在同一台机器、同一 CPU 上另起进程完成 15 轮，1,440 次精确命中与 1,440 次冷热页状态核验全部通过。[独立原始观测](evidence/replica/observations.csv) · [独立环境](evidence/replica/environment.json)

| 按预登记判据的查询计数 | 主测量热态 | 独立重跑热态 | 主测量冷态 | 独立重跑冷态 |
|---|---:|---:|---:|---:|
| gap 耗时较低 | 15 | 10 | 1 | 2 |
| fill 耗时较低 | 0 | 0 | 0 | 0 |
| 方向未定 | 1 | 6 | 15 | 14 |

32 个查询与缓存组合中，8 个在“有方向”与“未定”之间变化。以 `chat` 冷态为例，fill/gap 中位配对比从 1.151 变成 0.925，独立重跑未达到方向门槛。热态 `visage`、`cœur` 和 `cœur AND battant` 在两次执行中均呈现同一个反例：fill 的逻辑读取更少，gap 的实测耗时方向更快。可复现的是这些具体反例和输入、答案、字节数；在这个规模，许多微秒级次序对运行时段敏感。[独立重跑全量汇总](evidence/replica-analysis/report.md)

## 留下原合成对照

原研究在 65,536 个编号中固定 1,024 个命中，控制 32 个连续编号组成的簇，并测逻辑区间查询。五个种子均在指定簇占比 5/8、6/8 两个采样点之间出现空间方向反转。在 5/8 时，差分文件更小，但锚定 32 个编号的区间查询中，fill 与 gap 的 p95 负载为 20 与 71 字节。本次复跑原 9 项测试、810 个主实验条件和 1,620 个敏感性条件，两份 CSV 均与基线逐字节一致。原实验没有时延列。CLDR 的 docID 顺序来自编辑数据，每词基数不同，实际查询取全词表项或交集；两组数据各自回答不同问题。[旧研究与复跑入口](../README.md) · [合成主结果](../evidence/cells.csv) · [敏感性对照](../evidence/sensitivity.csv)

## 离线复跑

从 P02 项目目录运行。输入已随仓库提供。测量需要能使用 mincore 和 posix_fadvise 的 Linux，以及支持它们的本地文件系统。下面的 shell 在当前 CPU 亲和集合中选择一个可用 CPU，主测量使用的是 CPU 2。输出使用新目录，原始观测保留每次状态核验及实际顺序。

~~~sh
python3 -B r1/inputs/rebuild.py --check
python3 -B r1/oracle.py --check r1/evidence/answers.json
R1_OUT=$(mktemp -d)
R1_CPU=$(python3 -c 'import os; print(min(os.sched_getaffinity(0)))')
taskset -c "$R1_CPU" python3 -B r1/bench.py --inputs r1/inputs \
  --answers r1/evidence/answers.json --out "$R1_OUT/run" --rounds 15 --seed 13021313
python3 -B r1/analyze.py --run "$R1_OUT/run" --out "$R1_OUT/analysis"
python3 -B r1/analyze.py --run r1/evidence/primary --out "$R1_OUT/published"
diff -r r1/evidence/analysis "$R1_OUT/published"
~~~

不同执行的时延允许变化。输入、朴素命中、索引文件长度与摘要、逻辑读量应可独立重现。原文为 Unicode License v3 授权的数据；[上游许可原件](inputs/upstream/LICENSE)。实现复用原项目 PR01 的受控布局，未基准测试 Lucene、Roaring 或商业搜索服务。
