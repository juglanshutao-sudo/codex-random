# 语层对照 · Tier Relay

在 ELAN 的词义层看到一行 “tide”，它的时间从哪条注释继承？输入一份 EAF，语层对照为每条注释列出 ID 路径、来源层、首个时标祖先、起止槽与时间单位。整理者可以导出 TSV 逐行核对，也可以读取 JSON 做下游分析。

## 跑一次

需要 Python 3.9+ 标准库，实测 Linux / Python 3.12.14。复制本目录，在目录中运行以下命令。

~~~sh
python -B tier_relay.py examples/harbor.eaf --tier 词义 --format json
python -B tier_relay.py examples/harbor.eaf --sort time -o harbor-export.tsv
python -B tier_relay.py examples/interrupted.eaf --strict --format json -o interrupted-export.json
~~~

第三条命令会写出四条记录，退出码为 1。打开报告可见，两条词注释缺少先后依据，父注释仅有起点，另一条父引用已丢失。各行仍带有原文和可追索的 ID。

[原创输入](examples/harbor.eaf) · [按时间导出的 TSV](examples/harbor.tsv) · [只选词义层的 JSON](examples/gloss.json) · [异常样例输出](examples/interrupted.json)

| 例中注释 | 追索路径 | 根时段（毫秒） | 同父位置 |
|---|---|---|---|
| w2「退了」 | w2 → u1 | 1250–3120 | 2 / 2 |
| g2「recede + PFV」 | g2 → w2 → u1 | 1250–3120 | 1 / 1 |

g2 的时段属于整句 u1。这份文件还能确定 w2 排在同一父项的 w1 之后。

## 导出语义

- `--tier NAME` 精确选层，可重复。追索仍读取完整文档。默认列出全部注释，source_row 是从 1 开始的文档注释序号。
- 逐步跟随 ANNOTATION_REF，在第一条 ALIGNABLE_ANNOTATION 停止。有独立时标的子层也可成为此次追索的根。chain 含起点和终点，断链保留缺失的目标 ID，循环保留首次重复的 ID。
- direct、inherited 和 unresolved 分别表示本行自身具备完整有效时段、从祖先获得完整时段、或时段仍有缺口或冲突。begin/end 保留能读取的原值，包括异常区间的两个端点。使用时同时检查 timing 和 issues。毫秒与 PAL/NTSC 帧保留原单位。工具使用 EAF 文档时钟。
- 同一层且指向同一直接父项的引用组成一组。只有全部成员形成唯一连续的 PREVIOUS_ANNOTATION 链才能分配组内序号。断链、分叉、多头、循环时 sibling_rank 留空，previous_id 保留。在合法单成员组中序号为 1。
- `--sort source` 维持输入顺序。`--sort time` 先列完整时段，按开始、结束排序。同段的组按首次出现位置排列，组内按已证明的先后关系排列。无法解出完整时段的行置于末尾。
- JSON 的缺值为 null。TSV 使用标准 tab 分隔和双引号转义。内嵌制表符和换行可通过 Python 的 csv.DictReader 配合 excel-tab 方言读回。路径和诊断列是 JSON 数组。
- 退出码 0 表示导出成功。开启 `--strict` 后，如果选中行有诊断，仍保存结果并返回 1。无法读取或写入、核心结构无法识别、选层拼写出错、重复注释 ID 等返回 2。指定 -o 时通过同目录临时文件替换已有报告，输入错误时保留旧报告。摘要写入 stderr。

工具面向单份 EAF 的注释时间审计。XML 树与选中行在内存中构建，完整路径的输出成本随实际链长增加。未赋时的时槽保持未知。媒体时钟偏移、波形、受控词表和外部链接均不参与时间推断。读取器检查导出依赖的结构，完整的 EAF 合规性可另用 XSD 检查。

## 需求与参照

2026-12-01 阅读资料。2024 年一位语言学用户在 ELAN 论坛描述，按层成块导出的注释无法直接用于按时间对相邻行分析。维护者给出按层展开多列的解决路径。这个具体流程是按时间排序的依据。保留一行一注释、来源链和缺失诊断，是本项目对同类分析如何核查时标的设计推断。[原讨论](https://archive.mpi.nl/forums/t/batch-exporting-tab-delimited-text-files/4134)

| 已检查的参照 | 可核查的行为 | 本工具的取舍与差距 |
|---|---|---|
| ELAN 原生导出与 EAF 3.0 XSD | 原生工具能按层选择、重复跨度值、处理媒体偏移。规范将父引用、前项引用、原始时间单位及可选时间值分开表示。 | 跟踪文件内时槽和引用，按层选行，保留未赋值状态。缺少原生工具的媒体时钟与多格式导出。[手册](https://www.mpi.nl/corpus/html/elan/ch04s03s02.html) · [格式](https://www.mpi.nl/tools/elan/EAFv3.0.xsd) |
| pympi-ling 1.71 源码 | get_ref_annotation_data_for_tier 调用 get_parent_aligned_annotation，取祖先时槽和文本。源码提供读写 EAF 的库接口。 | 输出完整 ID 链、前项次序和失败证据，文件保持只读。使用其公共 3.0 测试档复核。[源码](https://github.com/dopefishh/pympi/blob/master/pympi/Elan.py) |
| Aligned Corpus Toolkit 的 import_eaf | 官方文档说明导入可能取上级时间或插值，导入的 transcript 对象未反映 tier 依赖。 | 审计输出区分直接与继承时间，允许部分端点和无解时段。通用语料检索、音视频切片和转录编辑属于 act 的更广泛功能。[act 文档](https://search.r-project.org/CRAN/refmans/act/html/import_eaf.html) |

实现、示范语料及自测由本项目编写。上述文档与源码用于行为对照。外部语料只用于本地复核，其 EAF 带有 MPI 使用条款，交付目录仅含汇总计数、标识符和复现脚本。Python 标准库随解释器提供。

## 验证与交付记录

~~~sh
python -B evidence/v0.py
python -B -m unittest -v
~~~

公开的 pympi EAF 3.0 测试档包含 8,778 条注释。复核列出 2,823 条直接定时、3,990 条继承定时和 1,965 条未取得完整时段的注释。样例、公开档校验、阶段记录与验收边界见 [迭代记录](ITERATIONS.md) 和 [公共样例统计](evidence/public-sample.json)。负责人为本批次 P07。独立审查状态见 [项目登记](project.json)。

使用 `--format quality` 可按层列出受影响的注释数、各问题的次数与第一条可核对的源行、标注 ID、时间槽及父引用链。过滤层及严格退出规则与原始导出相同。公开示例的 8,778 行中有 1,965 行带诊断。[公开样本分层核查](evidence/public-quality.json) · [原创断链样例](examples/quality.json)

[独立审查、受审版本与复现记录](REVIEW.md)
