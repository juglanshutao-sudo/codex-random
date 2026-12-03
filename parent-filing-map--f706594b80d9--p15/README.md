# Parent Filing Map

把机构 LEI 清单变成两行一组的会计合并母公司申报表。直接母公司和最终母公司各占一行，可分别交接。每个结论都带有原始 XML 记录的位置。CSV 适合筛选，JSON 保留输入文件指纹、角色覆盖率和完整证据。运行需要 Python 3.10 或更新版本，主程序只使用标准库。

## 比较两期申报

审计员可直接把两期 RR 与 RepEx 文件交给 `compare_filings.py`。同一行并列前后期的申报状态、母公司、例外原因和 XML 证据位置。示例用两个 GLEIF Concatenated 格式样包，观察日期为 2021-11-18 和 2022-02-09。JSON 附两期输入摘要、SHA-256、各期清单标识与共同分母。

```bash
old=examples/releases/2021-11-18
new=examples/releases/2022-02-09
python3 -B compare_filings.py --before-rr "$old/rr.xml" --before-exceptions "$old/repex.xml" --after-rr "$new/rr.xml" --after-exceptions "$new/repex.xml" --watchlist examples/releases/fixed-watchlist.txt
python3 -B compare_filings.py --before-rr "$old/rr.xml" --before-exceptions "$old/repex.xml" --after-rr "$new/rr.xml" --after-exceptions "$new/repex.xml" --before-watchlist "$old/watchlist.txt" --after-watchlist "$new/watchlist.txt" --format json
```

| 观察口径 | 共同角色分母 | 前期有申报 | 后期有申报 | 读到的变化 |
|---|---:|---:|---:|---|
| 两期共用 29 个 LEI 的固定并集 | 58 | 14 / 58 | 36 / 58 | 14 个角色只在前期有证据，36 个只在后期有，8 个两期均缺。 |
| 使用两份样本各自成册的名录 | 0 | 无共同分母 | 无共同分母 | 前期 11 个机构、后期 18 个机构，清单没有交集。22 个角色退出观察，36 个角色进入观察。 |

[固定清单 CSV](demo/changes-fixed.csv) · [固定清单 JSON](demo/changes-fixed.json) · [分期名录 CSV](demo/changes-release-rosters.csv) · [分期名录 JSON](demo/changes-release-rosters.json)

单看各自名录，前期的 22 个角色有 2 个已报母公司、12 个例外、8 个缺记录。后期 36 个角色有 2 个已报母公司、34 个例外。两个比例对应不同机构集合。按固定清单得到的变化也仅描述样本包含的申报证据，不能据此推断公司新设、关系终止、并购或股权变化。

**判读顺序**

1. 清单外的一侧在 JSON 中为 `null`，在 CSV 中为 `OUTSIDE_WATCHLIST`。进出清单与 `MISSING` 分开记录。如果对照了不同发布范围，例如全局数据与单 LOU、不同 LOU，共同清单的行保留双方证据，并标为 `PUBLICATION_SCOPE_CHANGED`，可比角色数为零。两份同日发布可以比较，但前次全部输入时间必须早于后次全部输入时间。
2. 相同发布范围和共同清单内，一侧无记录会标为 `EVIDENCE_ABSENT_AFTER` 或 `EVIDENCE_FIRST_OBSERVED`。双方都无记录为 `NO_EVIDENCE_BOTH`。如果一侧为 CONFLICT 或 AMBIGUOUS，该角色的主要观察码优先为 `REVIEW_REQUIRED`，即便另一侧为 MISSING。
3. 两侧各有确认的不同母公司 LEI 才报 `REPORTED_PARENT_CHANGED`。母公司申报和例外互转、例外原因变化各有专门的观察码。相同的有效期数据因时钟跨界产生 `RELATIONSHIP_TIME_BOUNDARY`；单纯续办提示变化、源期间字段修订、维护状态变化分开记录。下表展示完全虚构的四行核对案例。
4. 建立完整复查队列时，CSV 筛选 `review_required=True`，JSON 筛选同名布尔值。`review_sides` 给出 before、after 或双方，`missing_sides` 指明哪一侧在其观察清单内缺记录。清单外侧不计作缺记录。清单进出、发布范围变化仍保留各自的主要观察码，其中已有证据的冲突也会进入复查队列。
5. JSON 的 `comparison.review.required_slots` 为并集内待查角色数，每个角色最多计一次。`comparable_review_slots` 只计可比较的待查角色。`before` 和 `after` 分别按 CONFLICT / AMBIGUOUS 汇总，两侧都有问题时各计一次。比较输出的 schema_version 为 2。每行给出一个主要观察码。发生多项改动时可通过两侧的完整 `evidence` 查看同期变化。原始证据重排、等价时区与原因列表次序不改变认定。快照仅显示两次观察，不能重建期间每个事件或真实业务生效日。

| 虚构案例 | direct | ultimate |
|---|---|---|
| TEST0000000000000172 | 两期确认不同的母公司 LEI | 已报母公司转为有依据的 NON_PUBLIC 例外 |
| TEST0000000000000269 | 同一关系期间跨过截止时刻 | 两期均无记录 |

```bash
python3 -B compare_filings.py --before-rr examples/audit/before-rr.xml --before-exceptions examples/audit/before-repex.xml --after-rr examples/audit/after-rr.xml --after-exceptions examples/audit/after-repex.xml --watchlist examples/audit/watchlist.txt --format json
python3 -B tests/test_comparison.py
python3 -B tests/release_oracle.py
```

[案例的双侧原始证据](demo/changes-audit-case.json) · [两期独立 XPath 结果](evidence/v3-release-oracle.json) · [官方包地址与六个成分文件散列](examples/releases/provenance.json)

## 先打开一张真实样表

[官方样例生成的 CSV](demo/official-map.csv) · [同一结果的 JSON](demo/official-map.json) · [冲突与日期边界示例](demo/boundary-map.json)

GLEIF 的 2021 年格式演示包中有 11 个机构标识。以这些标识为清单查询 11 月 10 日的两份 Level 2 样本，得到 22 个角色。下表的“有申报”包括已披露例外。

| 角色 | 有母公司 LEI | 有披露例外 | 在输入中缺记录 | 有申报 |
|---|---:|---:|---:|---:|
| 直接 | 1 | 6 | 4 | 7 / 11 |
| 最终 | 1 | 6 | 4 | 7 / 11 |

例如，`5493007BPZS3LU7J0U61` 的两种角色都指向 `GOVERNMENTOFCANADA35`。最终角色来自 RR 第 1 条，直接角色来自 RR 第 2 条。两条记录的会计凭证期间都已结束，会计合并关系期间仍然开放。它们的续办日期已过，文件中登记状态仍为 `PUBLISHED`，结果保留这两个事实。基金 `6354009BJOFO62XYIX17` 的两个角色分别有 `NON_CONSOLIDATING` 例外。基金经理和主基金有另外两条关系记录，汇总中单列其数量。

## 生成和交接

在项目目录运行。下列命令输出到终端，可重定向到自己的文件。输入是解压后的原生 XML。

```bash
python3 filing_map.py --rr examples/official/GoldenCopy_rr.xml --exceptions examples/official/GoldenCopy_repex.xml --watchlist examples/watchlist.txt --as-of 2021-11-10
python3 filing_map.py --rr examples/official/GoldenCopy_rr.xml --exceptions examples/official/GoldenCopy_repex.xml --watchlist examples/watchlist.txt --format json > my-map.json
python3 filing_map.py --rr examples/boundary/rr.xml --exceptions examples/boundary/repex.xml --watchlist examples/boundary/watchlist.txt --format json
```

清单为 UTF-8 文本，每行一个 LEI，支持空行和以 `#` 开头的注释。小写归一化，重复项合为一组并保留首次出现顺序。每个 LEI 校验 20 位格式和模 97 校验位。可用 `--lei FILE` 提供同一批发布的 LEI-CDF 3.1，关联法律名称、登记状态及姓名记录序号。名称缺失时保留 LEI 行。官方演示包的 LEI 文件日期为 11 月 17 日，仅用于取样清单和校验日期保护。

每次应从同一个发布时段选择 RR-CDF 2.1 和 RepEx 2.1 全量文件。工具检查 XML 命名空间、记录数量、全量文件类型、发布者及 UTC 日期。默认允许各生成器的文件时间相差 900 秒；核对属于同一版且确有更大时间差时可设置 `--max-skew-seconds`。相近时间只能作为配对检查，发布批次仍由数据提供方确认。GLEIF 全量与单一 LOU 全量的覆盖范围不同；单一 LOU 的结果仅描述该 LOU 的输入。增量文件必须先还原为全量快照。

`--as-of` 指定期望的快照 UTC 日期。关系以 RR 头部的精确 `ContentDate` 评估，例外以 RepEx 头部的 `ContentDate` 观察。历史查询需要该日的发布文件。只有 `RELATIONSHIP_PERIOD` 决定关系时间范围，起止时刻都包含在内，多个范围取并集。缺少该可选范围时使用文件报告的关系状态，并附上标记。会计期间、凭证期间、登记日期与下次续办日期分别保留。原文件报告的 `LAPSED` 会单列，未来或倒置的登记时间会送审。时间精度至纳秒，额外的尾零兼容，超过纳秒的非零部分会返回带记录位置的输入错误。自指母公司会标记 SELF_PARENT，待审角色保留证据并从已确认覆盖中排除。

## 怎样读一行

| status | 该角色在输入快照中的证据 |
|---|---|
| REPORTED | 一个不同的母公司 LEI 有当前有效的 ACTIVE / PUBLISHED 申报。 |
| EXCEPTION | 报送了直接或最终角色的例外。一个 Exception 可以有多个原因与法规引用。 |
| MISSING | 所给文件中没有这个角色的记录。是否存在母公司仍然未知。 |
| CONFLICT | 两个已确认的母公司 LEI、不同例外记录的不同原因组合，或已确认关系与例外同时出现。 |
| LAPSED | 仅有一方 ACTIVE 关系的登记已失效，保留最后申报的标识以供跟进。 |
| NOT_CURRENT | 仅有已结束、不在有效期内，或已撤销、重复登记、转出的关系记录。具体情况在 disposition 中。 |
| AMBIGUOUS | 登记未定、临时标识、关系状态 NULL、登记时序异常，或已失效申报与其他候选事实竞争。 |

覆盖率分母为唯一清单机构数的两倍，分子为 REPORTED 和 EXCEPTION 行数。每条源记录保留独立序号，相同申报重复出现只计算一次。JSON 的 `parent_ids` 是已申报或登记失效的候选标识集合；在冲突行中请检查全体 `evidence`。被排除或尚待澄清的标识也会出现在其原始证据内。每个 `rr:RelationshipRecord[n]` 或 `repex:Exception[n]` 对应该输入集合的第 n 条原生记录，序号从 1 开始。JSON 的 `sources` 可查文件名、时间与 SHA-256。保留原始输入与该 JSON 即可定位复核。

## 复验与来源

```bash
python3 tests/test_filing_map.py
python3 tests/official_oracle.py demo/official-map.json
```

第二条命令需要可选的 lxml，独立执行 XPath 查询、核对三个原始文件的 SHA-256，并逐行比较双方的角色、状态、母公司和原因。已保存的[逐行比对](evidence/v1-xpath.json)、[CLI 回归输出](evidence/v1-tests.txt)、[阶段记录](evidence/stages.md)和[来源与能力边界](evidence/research.md)可离线查阅。[V1 独立评审意见](reviews/product.md) 与 [V2 反例回归](evidence/v2-counterexamples.json) 已归档。[V3 独立复验](reviews/final-product.md) 记录了 PFM-3 的四个混合反例。[V4 回归证据](evidence/v4-review-visibility.json) 涵盖 15 种情形，可运行 `python3 -B tests/test_review_visibility.py` 重现。V4 的独立复验已通过。

本表用于特定快照的会计合并关系申报核对。样本文件还含有 GLEIF 为演示编制的实体。生产使用时需换成所需日期和发布范围的完整数据。程序按流读取 XML，只保留清单和命中证据。它检查计算所需字段，没有执行完整 XSD 或全部 GLEIF 数据质量规则。

[独立终验记录](reviews/README.md)列有评审者、修订前后的实测、所验提交及适用边界。
