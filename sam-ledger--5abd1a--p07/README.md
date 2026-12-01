# SamLedger · SAM 坐标核对器

SamLedger 读取已有的文本 SAM，逐条核对 CIGAR 的查询消耗量、参考坐标和序列长度，再把有效记录压缩成等深度的非零区段。适合工程师排查“这条记录长度为何对不上”和“参考区间里的空档从哪里来”。夹具中的 tileA、tileB 和所有序列都是虚构的。

## 运行

在本目录使用 Python 3.9 或以上；开发与验证使用 CPython 3.12.14。只依赖标准库。

```sh
python3 samledger.py examples/toy.sam > /tmp/samledger-report.json
python3 -m json.tool /tmp/samledger-report.json
python3 samledger.py --compact - < examples/toy.sam
python3 samledger.py examples/errors.sam
```

前三条命令演示完整报告的保存、重新打开和标准输入。最后一条的预期退出码为 1。报告指出第 2 至 5 行的错误，并从第 6 行得到 tileA 的区段 [11,12)，深度 1。退出码 0 表示已完成审计且诊断为空，1 表示报告内有诊断，2 表示命令参数、文件读写或文本解码失败。

## 从一条记录读懂报告

示例 outer 从 tileA 的 SAM 第 1 位开始，CIGAR 为 `1H1S2M3N1I1=1D1X1S2H`。两个软剪切与一个插入计入查询长度。三位跳过和一位删除推进参考坐标。最终查询消耗 7，参考消耗 8，有对齐列的 SAM 位置是 1、2、6、8。第二条记录覆盖 2 至 5 位。组合后得到以下四段。

| 起点，零基 | 终点，不含 | 深度 |
| ---: | ---: | ---: |
| 0 | 1 | 1 |
| 1 | 2 | 2 |
| 2 | 6 | 1 |
| 7 | 8 | 1 |

`coverage[参考名]` 的每行按表中顺序排列。tileA 的 `covered_bases` 为 7 个非零位置，`aligned_bases` 为累加深度后的 8 个观测，`max_depth` 为 2。两条输入记录使用同一个坐标时会各计一次。[完整示例报告](evidence/toy.json)

## 坐标与处置规则

| 操作 | 查询推进 | 参考推进 | 计入覆盖 |
| --- | --- | --- | --- |
| M、=、X | 是 | 是 | 是 |
| I、S | 是 | 否 | 否 |
| D、N | 否 | 是 | 否 |
| H、P | 否 | 否 | 否 |

- 输入 POS 为一基。输出采用零基半开区间。反向标志不会交换左右端点。纯插入可有空参考区间。SEQ 为星号时，CIGAR 仍可用于几何核对。
- 按记录审计可用字段。硬剪切只允许在两端，软剪切允许位于端点硬剪切之内。可核对的问题包括 CIGAR 语法、查询或质量长度不符、参考名缺失于字典、@SQ 长度越界、迟到的头部和行字段不足。每条坏行报告首个问题，后续记录继续处理。
- 0x4 表示未比对，无论是否携带参考坐标均不生成深度。默认另外排除 0x100、0x200、0x400；保留补充比对 0x800。传入 `--exclude-flags 0` 可让三类默认过滤的已比对记录计入覆盖。配对重叠按两条独立记录计数。
- `records.status` 与 `counts` 使用 included、filtered、unmapped、unavailable、invalid 五种状态。第一项贡献覆盖；filtered 的完整坐标仍会核对。unavailable 表示现有字段未证实错误，但 RNAME、POS 或 CIGAR 缺失，因而无法投影。坏头部可有单独诊断，不计作对齐记录。
- 有 @SQ 时按 SN、LN 检查，支持 `TP:circular`。环上每段先按整圈叠加，再拆开跨原点的余段；明细的 `end0_unrolled` 保留沿参考方向展开的右端。无 @SQ 时按线性坐标处理，参考总长未知。
- 支持乱序记录。每个有效对齐块只更新左右边界的深度差，并删除抵消的事件。若共有 U 个待排序的不同边界，最终扫描时间为 O(U log U)，无需按参考长度开数组。输入解析另需与字符数相应的时间。
- 默认保留每条明细与全部诊断。大文件可用 `--compact` 省去明细（records 为 null），保留全部计数、非零区段和每个诊断代码的次数，另列出最先出现的 50 条诊断。大量互不重合的边界及输出区段仍耗用相应内存。

## 复现

```sh
python3 -B probe.py
python3 -B -m unittest -v
python3 -B verify_columns.py
python3 -B measure_compact.py
sha256sum -c evidence/v3.sha256
```

逐列参照从查询格、参考格和空格生成玩具对齐，再编码成输入；它为每个位置显式计数，独立于生产代码的 CIGAR 解析和边界扫描。固定种子 20261201 生成 240 个报告、2,880 条记录和 10,016 个纳入的对齐列，验证每条可用记录的两类坐标、对齐长度和最终区段。[逐列实验](evidence/columns.json)

稀疏夹具含 12,001 条记录，最后一条位于第 20 亿个坐标，两种模式都产生两个区段。Python 分配跟踪的峰值在明细模式为 5,608,129 字节，紧凑模式为 36,078 字节。数字仅对应此夹具，在不同解释器可能变化；统计不包含 JSON 序列化或解释器的总进程开销。[测量原始值](evidence/compact.json)

## 范围与来源

输入为 UTF-8 明文 SAM。这里只审计对齐坐标所需的字段；BAM/CRAM、配对关联、排序声明、可选标签、碱基身份、每个质量字符是否合法，以及完整的 SAM 格式认证均不在范围内。单个 CIGAR 操作长度的实现范围为 0 至 2³¹−1，零长度按无推进处理。没有真实数据规模或临床用途的验证。

项目 20261201-5abd1a-P07 由 /root/p07 负责。源码、探针和夹具为本批原创；运行时无需外部软件，项目未单独附加许可条款。研发使用 Python、unittest、tracemalloc、官方规范和手册，并按照 verification-before-completion 核对执行结果。为何选择这个任务、参照工具的具体能力与差距、独立反馈和阶段版本可从下列记录核查。[需求与四项参照](docs/references.md) · [迭代记录](docs/stages.md) · [独立审查](../_lab/batches/20261201-5abd1a/reviews/p07-product.md)
