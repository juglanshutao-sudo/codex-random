# 后缀书架 · BWT Shelf

把一份静态文件建成可单独携带的 FM 索引。检索者可以删除原文件、重新打开索引，统计重叠子串、取回出现位置，或者逐步查看倒向搜索如何缩小后缀区间。面向想看清 FM 索引空间与查询代价的算法学习者。项目负责人为 P14。

## 三分钟上手

在本目录运行。使用 Python 3.10+ 标准库，实测 CPython 3.12.14、Linux x86-64。仓库已经附带 CC0 法律文本及建好的索引。

```sh
python3 shelf.py count examples/cc0.bws Commons
# {"count":4}
python3 shelf.py locate examples/cc0.bws Commons
# {"count":4,"offset_unit":"byte","offsets":[9,1000,1311,6925]}
python3 shelf.py trace examples/cc0.bws CC0
python3 shelf.py inspect examples/cc0.bws

python3 shelf.py build examples/cc0-1.0.txt /tmp/legal.bws --rank-stride 64 --sample-stride 16
python3 shelf.py count /tmp/legal.bws --hex 0a0a
python3 demo.py
```

`build SOURCE INDEX` 读取文件的原始字节，写完临时文件后原子替换目标。输入和目标必须指向不同文件。`inspect` 重新打开文件并完成一致性检查。每次成功调用输出 JSON，错误信息写到标准错误并返回状态 2。Python 中反复查询可用 `index = FMIndex.load(path)` 后调用 `index.count(pattern_bytes)` 和 `index.locate(pattern_bytes)`。

### 位置和边界

- 计数包含重叠匹配。在 `banana` 中 `ana` 的位置是 `[1,3]`。定位结果按来源文件的偏移升序输出。
- 文本参数编码为 UTF-8，按字节精确匹配。偏移从 0 开始。`书架📚书架` 中第二个“书架”从字节 10 开始，按 Unicode 码点计数则是 3。组合字符、大小写及换行字节均保持原样。
- `--hex` 能表达 NUL、无效 UTF-8 或任意二进制串。`0a0a` 匹配两个相邻的 LF；Windows 的 CRLF 对应 `0d0a`。
- `''` 或 `--hex ''` 匹配全部 `N+1` 个字节边界，含文件结尾和 UTF-8 多字节字符内部。在空文件里它仅匹配偏移 0。过长或缺失的非空模式计数为 0，位置为 `[]`。

## 索引如何工作

构建时将一个比任何字节都小的独立终止符放在末尾，用前缀倍增法对整数秩对排序。每轮只保留后缀起点和秩，不创建整段后缀副本。若输入长为 N，每轮排序的最坏耗时为 O(N log N)，最多 O(log N) 轮，工作空间 O(N)。从后缀顺序得到 BWT 最后一列后即可丢弃完整后缀数组。磁盘中终止符槽位以 0 填充，`primary` 标出该槽，字节 00 仍可正常检索。

倒向搜索从所有行组成的半开区间 [0,N+1) 出发。每读一个逆序查询字节 c，用 C[c] + rank(c,lo) 和 C[c] + rank(c,hi) 更新两个端点。C[c] 是排序后严格小于 c 的符号个数（含终止符），rank 只计算端点左侧。每 K 行存一次各字节累计数，再扫描余下不到 K 个字节。区间宽度就是计数。可以对照 `trace` 的十六进制字节与区间，例如 `CC0` 的最后一步从 [1516,1523) 进入 [1523,1530)。

定位时仅保存原文偏移可被 S 整除的后缀行。沿 LF 每走一步，后缀向原文左侧移动一个字节，最多 S−1 步遇到样本；从样本偏移加回步数，就得到命中的位置。m 字节查询的计数最坏为 O(mK)。定位 t 个命中再花 O(tSK + t log t)，末项对应输出排序。`locate` 将所有命中装入内存，高频串会产生较大输出。

### 可重开格式

`BWTSHF1` 文件依次存放固定小端头（长度、K、S、终止行、字母表宽度）、zlib 压缩的数据、覆盖头与压缩内容的 SHA-256。数据依次为 BWT、32 位小端计数表、按原文偏移排列的抽样行号。字母表与累计频数可从 BWT 恢复。打开时核对尺寸上限、校验和、解压边界、全部秩检查点、完整 LF 循环及每个样本位置。该校验可检出误写和结构不一致；来源身份需要独立可信的摘要或签名。解压数据的格式上限为 128 MiB，Python 构建或验证时还需要额外内存。该实现为内存构建，适合本地学习与受控规模的静态文件。

## 实验和复现

```sh
python3 probe.py
python3 -m unittest discover -s tests -v
python3 demo.py
python3 benchmark.py
```

- **V0 核心验证。** 对长度 0–8 的所有 511 份二元串，以完整后缀排序独立校验 4,097 行的后缀位置和 LF 前驱；S=4 时实测最长 3 步。判定标准是所有行一致，且任一行步数均小于 S。[原始结果](evidence/v0.json)
- **V1 使用流程。** 对随附的 7,048 字节 CC0 法律文本建索引，验证 `Commons` 四个原始字节位置，再检查只凭索引查询 UTF-8 与二进制混合文本。测试还覆盖所有字节值、连续换行、重复串、空源、错误参数、损坏文件、重签校验和后的错误样本/检查点，以及固定随机种子下 150 个写盘重开实例、3,600 对查询结果。[完整演示](evidence/demo.txt) · [测试](tests/test_shelf.py)
- **空间和代价。** 固定 32 个查询、248 个命中，每配置执行 7 轮。查询耗时取每轮平均单次延迟的中位数，索引已在内存中。用 tracemalloc 单独测量载入后常驻 Python 分配、构建与重新打开峰值，单位为字节，不含解释器基础占用和原生分配。磁盘大小取实际文件长度；原始 JSON 含机器、版本、语料 SHA-256 及分开的建库、打开、搜索耗时。[基准程序](benchmark.py) · [原始测量](evidence/benchmark.json)

| K | S | 磁盘 B | 常驻 B | 计数 µs | 定位 µs |
|---:|---:|---:|---:|---:|---:|
| 16 | 4 | 16,464 | 321,137 | 4.51 | 10.00 |
| 64 | 4 | 11,990 | 228,529 | 4.66 | 10.42 |
| 64 | 16 | 8,624 | 91,253 | 4.66 | 27.22 |
| 64 | 64 | 7,733 | 56,849 | 4.63 | 95.42 |
| 256 | 64 | 5,285 | 33,545 | 5.46 | 113.82 |

本语料只有 7 KiB，直接 `bytes.find` 的重叠定位基线见原始记录。稀疏配置能够让磁盘索引小于原文，代价是更多 LF 步数。默认配置在这个小文件上比原文大。机器、查询分布及语料变化都会改变时间结果。

## 使用依据与三个技术参照

1. Ferragina 与 Manzini 的 *Opportunistic Data Structures with Applications* 说明如何在压缩文本索引上搜索。这里将倒向区间更新直接暴露给学习者，以精确的来源字节偏移作为验收输出。[FOCS 2000 论文](https://doi.org/10.1109/SFCS.2000.892127)
2. Manber 与 Myers 的 *Suffix Arrays* 提供用整数位置表示后缀的出发点。构建器用秩倍增；验收时对短文本独立枚举完整后缀，检查排序与 LF 结果。[SIAM 论文](https://doi.org/10.1137/0222058)
3. SDSL-lite 面向压缩数据结构的实际开发，给出抽样压缩后缀数组等实现。此处用可调整的 K/S 和同一组查询，把空间与定位时间的取舍变成可重复实验。[SDSL-lite](https://github.com/simongog/sdsl-lite)

真实样本 `examples/cc0-1.0.txt` 保留 Debian base-files 随系统发布的 CC0 1.0 Universal 英文法律文本原字节，来源于 `/usr/share/common-licenses/CC0-1.0`。该法律文本供示例检索使用。[Creative Commons 法律文本](https://creativecommons.org/publicdomain/zero/1.0/legalcode.en) · [Debian base-files](https://packages.debian.org/base-files)

核心实现见 [fmindex.py](fmindex.py)，命令入口见 [shelf.py](shelf.py)。[probe.py](probe.py) 为穷举验证，[demo.py](demo.py) 为真实 CLI 重开演示。[examples](examples/) 保存语料与可直接查询的索引，[evidence](evidence/) 保存实测结果。

## 多次查询的实际启动成本

V2 实测将 18 次查询分别作为独立 CLI 进程运行，包含每次打开、校验索引及解释器启动。三轮中位耗时 0.654 秒。原表测量复用内存索引时的算法时间，两组数据回答不同问题。[逐进程测量](evidence/per-query-process.json)

V3 增加单次打开的批处理。UTF-8 输入每行一个 JSON 对象，op 可取 count、locate 或 trace，查询通过 text 或 hex 传入。输出保留对应行号；单行请求出错时输出该行错误，继续处理后续行，整个批次以状态 2 退出。若索引本身无效，程序在输出结果前退出。例子在源码删除后仍可使用。

```sh
python3 shelf.py batch examples/cc0.bws < examples/queries.jsonl
python3 batch_benchmark.py single
python3 batch_benchmark.py batch
```

同一语料、同一组 18 次查询分三轮测量，批处理的中位耗时为 0.033 秒，每个计数均经独立字节扫描核对。结果包含本机启动成本；不同设备与记录大小会改变时间。[批处理原始测量](evidence/batch-process.json)

[独立评审、反例与复验记录](../_lab/batches/20261202-8fd9f3ac07/reviews/P14/)

本目录的程序由本批次编写。当前仓库未为本项目的原创代码指定单独的开源许可证。项目所用资料与第三方工具的出处见上文的参照说明。
