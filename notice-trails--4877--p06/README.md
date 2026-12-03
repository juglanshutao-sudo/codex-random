# Notice Trails · 引文通知核对

文献综述定稿时，一篇原文和指向它的撤稿通知有各自的 DOI。把它们都列为“已撤稿”会把通知本身也误判。Notice Trails 读取书目和已保存的 Crossref 元数据，逐条列出「哪份通知更新了哪项作品」。每条关系都能追溯到具体文件和 JSON 位置，适合把审阅结果连同输入一起交给编辑或合作者复核。

## 先试一份真实书目

进入本目录，用 Python 3.10 或更新版本执行下列命令。日常核对全程离线，只用标准库。

```sh
python3 notice_trails.py audit examples/bibliography.txt examples/snapshots/*.json
```

七行 DOI 合并为六个书目项，重复 DOI 的两个行号均保留。读者会看到这些情况。

| 案例 | 从快照能确认的事实 |
| --- | --- |
| 撤稿通知和原文一起列入书目 | L3 只有一条有向关系。通知记录与原文记录上各有 publisher 和 retraction-watch 的陈述，共四个原始位置。 |
| 关注声明 | L1 保留 expression_of_concern。相同关系出现 2026-02-13、2026-05-01 两种日期，需要阅读通知复核。 |
| 原文未出现在数据文件 | L2 仍能从勘误通知找到被更正的作品。受影响原文没有本地记录。 |
| 标准文件及一条 Crossref 示例 DOI | 前者有记录但没有已解析关系，后者在这批文件中完全缺失。两者的覆盖状态单独显示。 |

[示例文字报告](evidence/dossier.txt) · [可复验 JSON 档案](evidence/dossier.json) · [本次提取的六份快照](examples/snapshots/)

## 核对自己的文件

书目使用 UTF-8，每行一个裸 DOI、`doi:` 标识或 doi.org 网址；空行和以 `#` 开头的注释行可用。网址中的特殊字符应放在百分号编码的路径中。按照 DOI Handbook，只折叠 ASCII 英文字母大小写，保留 Unicode 字符、内部标点和末尾句点。工具不会从散文、参考文献字符串、BibTeX 或 PDF 中猜测 DOI。可以从 Crossref REST API 保存 `/works/{DOI}` 单条响应，或保存 `/works?…` 的一页或多页列表响应，每页一个 JSON 文件。若要检查缺少反向关系的引用，应一并提供相关通知快照。

```sh
python3 notice_trails.py audit examples/bibliography.txt examples/snapshots/*.json --format json -o my-review.json
python3 notice_trails.py verify my-review.json examples/bibliography.txt examples/snapshots/*.json
python3 -B -m unittest discover -s tests -v
```

`audit` 默认输出到终端。`-o` 只创建新文件，出错时保留已有档案。`verify` 从原始输入完整重算，逐字段核对档案，成功退出码为 0；档案内容不同为 1；格式、参数、文件错误为 2。报告记录输入文件名和 SHA-256，移动整组文件后仍可复验。摘要校验覆盖字节内容，不能证明下载者身份或文件来自指定服务器。

### 怎么读证据

- `update-to` 的主体是通知，字段里的 DOI 是被更新作品。`updated-by` 从原文指向通知，工具将它翻转为相同的「通知 → 作品」表示。按 DOI 对分组，同一出版社的反向记录与原始陈述均保留。陈述条数不能当作独立确认数。
- JSON 的 `as_notice` 与 `as_affected_work` 分别列出每条书目的两种角色。一份通知也可能被另一份通知更正；不沿链传递撤稿或更正状态。每条书目只关联直接相邻的通知关系。
- `L1` 等是本次导出的局部编号。持续识别一条关系使用 `notice` 和 `affected_work`。例如 `S2#/message/updated-by/0` 表示打开清单里 S2 的文件，在 `message.updated-by` 数组中查看第一项。可以用 `record_id` 对照 Retraction Watch 的数据记录。
- 同一对 DOI 的类型或日期有分歧、两端为同一 DOI、相反方向同时出现、对端记录缺失或来源字段不全都会标明。另设 `snapshot_issues`，记录不能解析的关系项及其文件位置。外层不是有效的 REST 成功响应，或作品自身没有可用 DOI，整次运行失败，避免输出看似完整的报告。
- 工具只读 Crossref 文献更新的这两种显式字段。它不读取正文、判断科学有效性、从标题推断撤稿，或查询后来发布的通知。快照可能省略字段或漏收更新。一条记录没有链接，不能得出文献可放心引用的结论。

## 为什么做这件事

2024-12-11 的 Zotero 公开讨论中，读者报告自己需要手工查找和标记部分文献。团队在讨论一条具体记录时澄清，该条属于关注声明，而且当时的提示范围未覆盖这种情况。这表明实际审阅中需要区分通知类型；本项目推测，编辑或综述团队还会受益于可以留档、复核的离线结果。尚未开展用户试验测量节省的工时。[需求讨论](https://forums.zotero.org/discussion/120432/zotero-7-doesnt-show-retractions-notice-of-certain-articles) · [NISO CREC 推荐实践摘要](https://www.niso.org/publications/rp-45-2024-crec)

| 实际查阅的参照 | 本项目采用的能力与差距 |
| --- | --- |
| [Crossref 更新登记实例](https://www.crossref.org/documentation/register-maintain-records/maintaining-your-metadata/registering-updates/)及[Retraction Watch 字段说明](https://www.crossref.org/documentation/retrieve-metadata/retraction-watch/) | 阅读独立通知、原位更正、一份通知指向多篇作品的实例，另实取生产 JSON。实现双向字段还原，保留 source 与日期；日常工具不承担 Crossref 的数据采集和维护。 |
| [Zotero 引文提示机制](https://www.zotero.org/blog/retracted-item-notifications/) | 阅读工作流介绍。按实际书目条目标明受影响对象，保留人工判断；没有测试 Zotero 客户端，也不提供写作插件或后台提醒。 |
| [PubMed 引文关联编辑说明](https://www.ncbi.nlm.nih.gov/pubmed/management/help/editing-single/) | 阅读 Comments, Errata, Retractions 段落的成对方向及删除关系的差异。报告支持从两端检查同一关系，不实现 PubMed 编辑或 PMID 对齐。 |

本作处理 DOI 注册元数据中的更新关系。历史作品 Bib Portage 处理 BibTeX 的父条目继承和文献迁移，两者使用的文件和关系语义不同。

## 数据、来源与复现

样本于 2026-12-02 UTC 从 Crossref 生产接口读取。样本保留响应包装和工作 DOI、文献类型、索引时间、完整更新陈述。没有存储论文摘要或全文。每个端点、原始响应 SHA-256 与已保存字段投影的 SHA-256 在采集记录中依次列出。原始响应随 Crossref 更新可能变化。独立运行使用已固定的投影；重新采集只需另选新目录执行 `python3 examples/capture.py new-snapshots`，此命令需要网络。[采集记录](evidence/capture-sha256.txt) · [采集代码](examples/capture.py)

Crossref 将一般书目事实列作可自由复用，将 Crossref 生成数据与 Retraction Watch 数据库列作 CC0；摘要版权另计。样本中的 retraction-watch 来源来自 The Retraction Watch Database，Center for Scientific Integrity，通过 Crossref 分发。代码、附带组装书目和测试由本批编写，项目未另附代码授权条款。[Crossref 元数据许可说明](https://www.crossref.org/documentation/retrieve-metadata/) · [Retraction Watch 数据库](https://retractionwatch.com/retraction-watch-database-user-guide/) · [DOI 命名规范](https://www.doi.org/doi-handbook/html/)

项目 P06，批次 20261202-4877b1d2b9。负责人为 /root/p06。开发与实测使用 Python 3.12.14、Linux x86_64、Crossref REST、源码阅读及标准库测试。立项目标及实测过程见[迭代记录](evidence/iterations.md)。

## 打开通知关系背后的原记录

运行 `python3 notice_trails.py trace L1 examples/bibliography.txt examples/snapshots/*.json`，按同一份书目和快照的报告编号定位证词。输出包含每条证词的原始 JSON、对应的源文件、SHA-256 和精确位置。例如 L1 可以直接看到两种报告日期由哪个字段和哪一方记录。程序将无效日期和同一证词内部相互矛盾的表示单独列出。L 编号只在同一份输入中使用。[来源摘录](evidence/concern-trace.json) · [逐位置回读](evidence/trace-check.txt)

[独立初审、终审及受审提交](reviews/README.md)
