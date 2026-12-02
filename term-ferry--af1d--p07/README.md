# Term Ferry

将旧版注释中的本体编号迁至指定的 OBO 快照。工具保留原始文件，输出一份迁移副本。策展人可从复核表回到具体注释，再沿带 OBO 行号的证据链核对决定。

## 快速开始

需要 Python 3.9 或更新版本，只用标准库。以下命令在本项目目录运行，输出目录应为新路径。

```sh
python3 -B term_ferry.py --help
python3 -B term_ferry.py migrate examples/curation.obo examples/bench.tsv --out my-report
python3 -B term_ferry.py inspect examples/curation.obo GO:9000101
python3 -B term_ferry.py inspect examples/curation.obo GO:9000004
python3 -B term_ferry.py migrate examples/curation.obo examples/bench.gaf --out my-gaf-report
python3 -B -m unittest discover -s tests -v
```

示例中 8 条注释得到 1 条当前、1 条迁移、6 条待审。第一条 slide-17/A 原来使用 GO:9000101。这个别名指向 GO:9000001，随后通过两个 replaced_by 到达 nucleus（GO:0005634）。第 2、3 条使用相同旧 ID，但是两条实验观察不同，分别排队复核。可直接浏览[示例复核表](examples/sample-report/review.tsv)及[示例证据](examples/sample-report/traces.jsonl)。

## 处理规则

| 输入路径 | 结果 |
| --- | --- |
| 当前主 ID | 原样保留，标记 current |
| 唯一 alt_id / replaced_by 路径到当前主 ID | 改写为终点，标记 migrated |
| 只有 consider 或旧写法 use_term | 保留原 ID，列出供人工考虑的建议 |
| 同时包含一个 replaced_by 与 consider | 遵循正式替换，同时在证据中列出建议 |
| 多个不同的 replaced_by | 展开可达的正式替换边，列出全部有效终点。即使终点汇合也需人工确认 |
| 环、缺失目标、没有继任者、未知或空 ID | 保留原 ID，列出全部遇到的原因 |
| 一个编号被不同词条占用 | 停止，指出有冲突的本体行 |

## 导入与导出

`migrate --help` 列出全部参数。TSV 默认编号列名为 `term_id`，可用 `--column go_term` 指定；列名须唯一。支持引号、制表符和带换行的单元格。GAF 2.2 按扩展名识别，也可指定 `--format gaf`。每条数据必须有 17 列，只处理第 5 列。候选终点必须为 GO 主 ID 且 namespace 与第 9 列 aspect 一致。关系、扩展、证据、注释行及各行换行符照原样写出。输入 OBO、TSV、GAF 均可按后缀使用 gzip。文本编码为 UTF-8，可带 BOM。

| 报告文件 | 用途 |
| --- | --- |
| annotations.tsv 或 annotations.gaf | 按原顺序写出的注释；待审行继续使用原 ID |
| mapping.tsv | 每条注释一行，包括输入、输出、状态、原因、候选、上下文。record 从 1 开始，source_line 是原始文件中的起始物理行 |
| review.tsv | mapping 中的所有待审记录，供策展人结合原始证据核查 |
| traces.jsonl | 每个不同输入 ID 一条图证据，含名称、状态、证据边、OBO 行号、有效终点、建议和检测到的回路 |
| manifest.json | OBO 快照标识、输入文件名与 SHA-256、格式、列名和各类计数。对于 .gz 文件计算压缩文件的哈希 |

一般混合批次成功退出码为 0。加 `--fail-on-review` 后，有待审记录时仍发布完整报告并返回 3。输入或输出错误返回 2。哈希在读取时计算，绑定实际解析的字节。输出以独立目录发布。需要再次运行时使用新目录。

## 真实工作流与设计依据

- **实际观察**。GO 的一次 RNA 过程术语废弃工单报告了 108 条 EXP 注释，区分可整体转移的正式替换与逐条重注释建议，并且链接了独立注释审查工单。**本项目推断**。复核应按注释行保留对象及证据，同一个旧词的多个出现也应各自列出。Term Ferry 提供本地可重复运行的明细表，工单仍是策展人处理语义问题的地方。[GO ontology #25259](https://github.com/geneontology/go-ontology/issues/25259)
- **格式依据**。OBO 指南允许多个 replaced_by，也允许与 consider 并存；consider 明确需要专家判断。这里为一个输出列采用保守策略，将多个不同正式替换全部呈现供选。工具只解析迁移所需的 Term 标签并保留源行。[OBO 1.4 Flat File Format Guide](https://owlcollab.github.io/oboformat/doc/GO.format.obo-1_4.html)
- **合并依据**。GO 说明相同意义的术语合并后，可保留旧号作为 secondary ID。所以别名索引的方向为旧号到主号，允许再继续追踪主号的历史状态。[Gene Ontology overview](https://geneontology.org/docs/ontology-documentation/)
- **注释依据**。GAF 2.2 第 5 列为 GO ID，第 9 列表示类别，第 16 列支持扩展。这里逐条检查候选类别，把数据行中其他位置的 GO 型文本保留给各自字段的专门工作流。[GAF 2.2 field definitions](https://geneontology.org/docs/go-annotation-file-gaf-format-2.2/)

## 边界与复现

本工具处理单份本地 OBO 的 Term 迁移标签。导入关系、OWL、同义词推断和完整 GAF 语义验证超出支持范围。跨文件的悬空引用会进入复核。TSV 输出统一为 LF 并根据需要对单元格加引号。GAF 字段和行结束符保留，文件开头的 UTF-8 BOM 会被解码。示例的历史边、观察和实验引用均为教学构造，不能用于真实 GO 注释；nucleus 和 cytosol 名称及编号用于说明。项目源码及自制教学样例使用 [MIT 许可证](LICENSE)。[冻结的验收约定](ACCEPTANCE.md)记录了 V0 的关键假设和 V1 的工作流。

## 历史发布版复验与工具对照

离线运行 `python3 -B examples/archive/replay.py`，会用 GO 的真实数据核对八个案例。也可传入原版 31 MB OBO 进行同样验证。两个在犬 isoform 发布报告中出现过的对象均保留了来源，四个真实废弃词条保留待审。对于含三个 consider 的 GO:0000067，可直接从复核表的 candidate_details_json 阅读 DNA replication、chromosome segregation、chromosome organization、主号及状态。详情见[来源、许可与完整命令](examples/archive/PROVENANCE.md)。

- GO 的 GORULE:0000020 会修复或过滤含旧号的注释，并覆盖 with/from 与 extension 字段。这里保留待审行供回溯，GAF 的迁移范围限于主术语字段。[GO annotation repair rule](https://github.com/geneontology/go-site/blob/master/metadata/rules/gorule-0000020.md)
- ROBOT 能更新引用废弃类的本体公理，并将结果写到新文件。这里同样使用单独的输出，但交付物是注释、逐行映射和复核队列。[ROBOT repair](https://robot.obolibrary.org/repair)
- OAK 的 obsoletes 命令可以展示 replaced_by 和 consider。这里将两种关系、当前候选名称及原始出处带到具体注释行，供策展人直接判断。[OAK obsoletes](https://incatools.github.io/ontology-access-kit/cli.html#obsoletes)

[独立复验](../_lab/batches/20261201-af1d1e5384/reviews/P07-workflow.md) · [本批运行验证](../_lab/batches/20261201-af1d1e5384/verification.md) · [批次交付报告](../_lab/batches/20261201-af1d1e5384/report.md)
