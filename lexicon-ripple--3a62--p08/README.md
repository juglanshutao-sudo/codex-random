# 词表映射变更清单 · Lexicon Ripple

发布 CLDF Wordlist 前，把上次发布和候选版的元数据交给整理者核对。报告把 Concepticon 与 Glottolog 映射的变动追到具体词形、原表行号和外部语言 × 概念格。在白语词表的两个历史版本中，18 条词形的归属发生变化，两版词形数都为 4,546。

## 立即运行

在本目录执行，使用 Python 3.10+ 标准库。演示和测试都可离线运行。

```sh
python -B ripple.py demo/before/wordlist.json demo/after/wordlist.json -o /tmp/ripple-audit.json
python -B -m unittest -v
```

演示输出 7 项映射变更、11 个受影响词形、10 个变更格和 8 条待核记录。将例子路径替换为实际项目中两个元数据 JSON 的路径即可。去掉 `-o` 可将完整 JSON 写入标准输出。归档的演示结果见 [demo/audit.json](demo/audit.json)。

## 怎样读一次审核

1. 在 `mappings` 选一项。演示里提示项 P 从 Concepticon 1 改为 2，`before/after` 带资源名、物理起始行和全部候选标识。按稳定的 CLDF 实体 ID 对齐两版。映射建立、消失、重指、候选集变化，以及实体增删分别编码。
2. 在 `forms` 查 `F1`。两个版本都保留词形 li，报告列出两级证据：词形对局部资料行的引用，以及资料行对外部标识的映射。F2 同样写作 li，但使用另外的提示项；整理者仅需核对 F1。F8 虽换了局部引用，外部格仍相同。词形单独修改拼写不会算作映射影响。
3. 在 `cells` 查概念 9。demo1234 × 9 两侧各有一个成员，F12 移出、F11 移入。每个格子的增减按词形 ID 集合计算，已明确的多个地方变体可以共用一个外部语言键。
4. 在 `review` 查 F5。新版本给出两个外部概念候选，保存两值、局部提示项和原始行。未决侧不计入确定归属；旧侧可有确定格。F6 两侧一直未映射，仍在待核表。待核条目分实体和词形计数，同一问题可产生两级条目。
5. 如报 `tokens.tsv:行号: dangling foreign key ...`，按行修正源词表外键，再运行命令。失败退出 2，验证先于写入，已存在的报告保留。成功退出 0，包括存在待核项的情况。

## 核查真实数据

[Allen Bai 审核摘录](evidence/allenbai.json) 含输入摘要、校验和、2 项变更、18 个词形 ID、36 个外部格。首版 hair 对应 1040，后版对应 2648；wall 为 933 → 3830。各涉及 9 个词形。Glottocode 未改变。FormTable 共有列的值相同，新版新增 Graphemes 和 Profile。快照引述的 Concepticon 与 Glottolog 版本也已记录。这些证据能定位影响，选择哪个概念恰当仍需语言学判断。

```sh
python -B replay_allenbai.py /tmp/ripple-bai --fetch
python -B replay_allenbai.py /tmp/ripple-bai
python -B evidence/v0.py /tmp/ripple-bai/17c0e3d64995713a702d65041663fa498f806a89 /tmp/ripple-bai/7fa023362c5d561b134ecfdb1ca90d2ad91024a2
```

首次下载需要网络，两版共验证 8 份文件。下载目录保留后可离线重放。历史词表为 CC BY-NC 4.0，仓库内演示数据是新编的小样。数据归属及调研记录见 [REFERENCES.md](REFERENCES.md)。

## 输入和边界

- 需要本地 CLDF 1.0 Wordlist 表组，含一张 FormTable、LanguageTable、ParameterTable。由 `dc:conformsTo`、完整 CLDF `propertyUrl`、`primaryKey` 和 FormTable 的两个显式外键定位。外键目标可以是声明的其他唯一列，支持标量复合键。
- 支持有单行列头的本地 CSV/TSV、编码、分隔符、引号、声明的 null/default 和列表分隔符。路径相对于元数据目录。列名可变，行顺序无关。报告中的物理行号与 SHA-256 对应，版本须共享稳定的 CLDF 局部 ID。改 ID 会显示增删。
- 缺少外部映射列或值会生成待核记录。多目标局部引用和多值外部映射保留为待核，仅具有唯一局部引用及唯一外部标识的两轴进入确定格。声明的外键悬空、键重复或输入结构不符合本工具的数据配置会报错。
- 实现只审查这三张表之间的归属。目录标识真实性、概念间历史合并关系、方言学同义性和其余 CLDF 表的合法性属于另外的整理步骤。复杂 CSVW 变换、虚拟列、远端表、无表头输入超出该读取配置。

[检查设计](PROTOCOL.md) · [迭代记录](ITERATIONS.md)

## 逐词形追溯与归并单元

在完整 JSON 中，每个受影响的稳定词形 ID 占 `forms` 一条。先看 `disposition` 识别外部归属，再用 `causes` 定位变更发生在哪一轴。表内同时改变语言和概念的 F3 仍只计一次。

| disposition | 示例 | 审核意义 |
|---|---|---|
| form_added / form_removed | F10 / F0 | 词形 ID 只出现于一侧 |
| moved_external_cell | F1 | 两侧均能唯一归属，外部语言或概念改变 |
| same_external_cell | F8 | 局部引用发生变化，外部归属相同 |
| became_resolved / became_unresolved | F3 / F4、F5 | 一侧的归属待核，另一侧确定 |
| unresolved_both | 测试中的 F5 | 两侧仍待核，局部引用或候选集合已改变 |

例如 F8 在旧版读取 records.tsv 第 9 行的 link=10，经 prompts.tsv 第 2 行的 code=10 指到 P。新版从 tokens.tsv 第 6 行读出 elicit=20，经 prompts.tsv 第 3 行的 code=20 指到 Q。两侧外部格都为 demo1234 × 1。每侧的 `foreign_keys` 保留词形行里的实际列名和值，`parent_rows` 含两轴的局部 ID、匹配键、父表文件、行号、映射列和候选值。候选或父项有多个时，报告保留完整列表。

`merged_cells` 列出至少一侧汇集多个局部「语言 ID × 提示项 ID」组合的外部格。demo1234 × 1 在旧版汇集 4 个局部组合，新版汇集 2 个；可按组合查到词形数。在 `cells` 查新增和移出的具体词形 ID。外部格成员完全相同、局部来源改变时，来源仍可在 `merged_cells` 和词形记录中核实。

准备导出时，两个元数据文件和各自声明的本地表、书目、模式及外键资源都保留为输入。若目标是其中任何文件或其符号链接、硬链接别名，命令退出 2 并指出路径。另选报告路径即可重试。普通现有报告支持原子替换。[输出保护的 CLI 实测](evidence/output-guard.json)

真实资料的 18 个词形均为 `moved_external_cell`。表格每行记录一个快照的三张源表行号、局部 ID 及外部 ID；共 36 行，可逐条回查。重放程序同时比对这份记录与早期的映射和单元摘录。[白语原表行号](evidence/allenbai-traces.csv) · [评审与回应](REVIEW.md)

[发布版本的独立验收与复验命令](ACCEPTANCE.md)
