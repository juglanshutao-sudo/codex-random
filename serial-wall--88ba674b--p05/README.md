# 期刊移动墙对账

电子资源馆员在替换链接解析器的馆藏清单前，可以用两份 KBART TSV 回答一个问题：以同一结算日计算，哪份清单多出或少了哪些期刊日期段？工具按全文、摘要、部分文章分别计算区间，并把每段指回两份原表的物理行。输出描述文件声明的覆盖范围；确认本馆订阅权限和某篇文章的实际可读性仍需查许可证或访问平台。

## 先体验一个月末缺口

需要 Python 3.10 或更新版本，只用标准库。进入本目录后执行下列命令。输出位置需为尚未存在的目录。

```sh
python3 serial_wall.py samples/scenario-old.tsv samples/scenario-new.tsv \
  --identity same-package --as-of 2024-03-15 \
  --start 2023-12-01 --end 2024-03-15 --out local-report
```

打开 `local-report/intervals.tsv`，筛选 `id:delta` 与 `fulltext`。2024 年 1 月 16–31 日失去全文，2 月 1–14 日新增全文，2 月 15–28 日两版共有，闰日 2 月 29 日新增全文。另有一行摘要覆盖整个分析窗，不能抵销一月的全文缺口。1 月失去的区间在旧文件第 2 行找到依据，2 月新增的区间来自新文件第 3 行。也可直接查看[随附演示结果](samples/scenario-report/intervals.tsv)。

同一演示中的 Archive Letters 从 P1Y 改为 R10Y;P30D，截至 3 月 15 日，新覆盖延伸到 2 月 14 日。Volume Register 仅给出起卷，新表还使用本工具无法解释的 P1W。查看 [review.tsv](samples/scenario-report/review.tsv) 得到字段和行号，然后在 [sources.tsv](samples/scenario-report/sources.tsv) 查原值。此演示的馆藏、刊题与变更情景均为自制测试数据。

## 用真实 KBART 文件操作

随包保留 BACON 发布的 OpenEdition 政策子包 4 行与期刊总表 9 行。对两份完整源表使用相同的 9 个题名 ID 筛选，从源文件逐字节复制表头和命中行。下例比较两个包在同一分析窗声明的范围，`old` 指用作基准的政策子包，`new` 指用作对照的总表。两者属于不同范围的清单，不能据此推断一次许可证撤订或续订。

```sh
python3 serial_wall.py samples/public-bundle.tsv samples/public-all.tsv \
  --identity issn --as-of 2026-12-02 \
  --start 2021-01-01 --end 2026-12-02 --out public-check
```

例如 MIDAS 出现在总表摘录第 3 行。其起年 2013 的最后一个可能日期仍早于分析窗，末期开放，因此在分析窗内可判定为 `gained`。Austriaca 两份都只写终年 2024，故 2024-01-02 至 12-31 的共同覆盖无法精确到日。完整源表共 676 与 62 条数据行，二者 `embargo_info` 全为空。程序只读取每行的规则，包名中的 embargo 不提供期限。[公开样本结果](samples/public-report/intervals.tsv) · [源 URL、原始行号、完整文件及摘录 SHA-256](evidence/public-selection.txt)

自己的文件使用相同的命令，替换文件名、结算日、日期窗和输出位置。若两表确实共用供应商包内的 `title_id` 命名空间，选 `same-package`；否则选 `issn`。文件路径与计算日期都由调用者提供。TSV 使用 UTF-8（兼容 BOM 和 CRLF），一条物理行对应一条记录。必需列为 `publication_title`、`date_first_issue_online`、`date_last_issue_online`、`embargo_info`、`coverage_depth`，并至少有一个身份列 `title_id`、`print_identifier`、`online_identifier`。支持额外列及列顺序变化。可提供只有表头的空包，用于检查整包加入或移除。

## 如何读结果

| 文件 | 馆员的操作 |
| --- | --- |
| `intervals.tsv` | 按刊名、规范 ISSN、深度和 `status` 筛选。首末日均包含；同一状态的相邻段遇到来源行改变会分开。 |
| `review.tsv` | 按 `source_row` 回供应商确认粒度、自由文本注释、卷期、墙或标识歧义。一个输入行可以有多条理由。 |
| `sources.tsv` | 用 `old:2`、`new:3` 等找到输入文件及原字段 JSON。行号包含表头。 |
| `run.json` | 保存两份输入的文件名、行数、SHA-256、计算配置、各状态段数。段数不表示期数或天数。 |

处理顺序为题名对应、逐行估计日期、按覆盖深度叠加、逐段比较。每份文件各建一组“确定覆盖”与“可能覆盖”的区间。某日两边确定则为 `unchanged`；仅新表确定且旧表无可能记录为 `gained`，反向为 `lost`。有记录但证据不足写入 `uncertain`，两表皆无覆盖的日期略去。`old_definite` 和 `new_definite` 列出保证覆盖的行，`old_possible` 和 `new_possible` 列出可能覆盖的全部行，包含确定行。多个重叠来源用逗号分隔。结果可按日期窗及身份策略重跑。

### 两项难点与规则

1. **相对日期墙及不精确日期。** `--as-of` 是两表共用的结算日，日期窗要求 `start ≤ end ≤ as-of`。选择的日历口径把当日、当月或当年算作第一个桶。RnD/M/Y 保留最近 n 个桶；PnD/M/Y 排除最近 n 个桶；一条 R 与一条 P 取交集，最后与行覆盖及分析窗相交。例如结算日 2024-03-15 时，P1Y、P12M、P365D 的最晚可访问日分别为 2023-12-31、2023-03-31、2023-03-16。月份和年份用日历边界。长度接受 1 到 9 位正整数。空规则表示没有另行声明的墙。重复类型、周数等平台扩展需人工核实。
2. **题名身份及多段覆盖。** 包内 ID 可由用户显式声明共用，跨包只用带校验位的规范 ISSN 对应，比较纸本与电子两个标识列。相同包内 ID 可承载多条离散日期。同一身份连到一侧多个本地题名、ID 与 ISSN 冲突、仅题名文字相同且缺少一致标识时，整个候选组转不确定。仅有题名拼写无法可靠对应改名期刊。计算分别保留 `fulltext`、`abstracts`、`selected articles`；未知深度对该题名各已知深度按可能覆盖处理。

只到年的起日可能落在当年的任一天，故最后一个可能起日之后才能保证已经开始；月精度同理。只到年的末日可能落在当年任一天，故最早可能末日之后转为不确定。首末日包括端点。末期日期、末卷和末期号均空，按持续到结算日处理。仅给出卷期、缺少起始日期、无效日期、起末倒置、未知墙、含自由文本注释等均保留人工复核。自由文本可能包含缺期，程序保守地将相应行的整个可能区间交给馆员，其他可确认的行仍可独立证明覆盖。明确标为 monograph 的行从期刊计算中排除并保留记录。输入缺列、字段数不一、编码错误与非法分析窗会以状态 2 终止；报告在解析完两表后整组写入，既有结果可保留重开。

## 需求、参照和材料

- ABES 把比较期刊访问方式列为馆员复用 KBART 的场景，也说明 CERCLES-BACON 以错误报告向供应商反馈。对账表提供可追溯日期段，复核表可作为沟通依据。BACON 公开元数据按 CC0 分发。产品使用动机来自此公开流程，尚无馆员实际试用记录。[ABES 关于 BACON、再利用及纠错](https://abes.fr/documentation-electronique/bacon-signalement-ressources-electroniques/)
- OpenEdition 将清单分为 masterlist、访问政策包与许可包。真实演示用同一组刊名筛选总表和政策包，比较其文件覆盖范围。[OpenEdition 下载说明](https://kbart-openedition.readthedocs.io/en/latest/access.html)
- OCLC 把同刊不同覆盖段拆成多行，给出空末期、R2Y、P1Y、R10Y;P30D 等示例。工具按日期范围计算变化，不能向 WorldShare 导入或推送变更。NISO Phase II 对单位的说明将粒度与移动频率关联；这里固定采用上述日历口径，真实平台的本地规则需单独确认。[OCLC KBART values and formatting](https://help.oclc.org/Metadata_Services/WorldShare_Collection_Manager/Knowledge_base_collections/Maintain_your_knowledge_base_collections/KBART_values_and_formatting) · [NISO RP-9-2014 §6.6.14](https://travesia.mcu.es/server/api/core/bitstreams/aaccc737-2116-4349-bafa-b85323347c2a/content#page=32)
- 历史邻项 Folio Sort 对应 MARCXML 书目号或 ISBN。本项目交付的是连续日级别的期刊覆盖变化和两侧来源。代码、自制情景与测试由本项目编写，外部材料仅使用公开 CC0 元数据与文档中简短的标准规则符号。

## 复现与阶段记录

```sh
python3 probe_v0.py
python3 -m unittest -v
```

**V0。** 先实现结算日固定的移动墙原型。在跨闰日窗口手算核对 R2Y、P1Y、R10Y;P30D、P12M、P365D 五组边界，再挂接清单读取。此试验仅覆盖规则计算。[原始结果](evidence/v0.txt)

**V1。** 增加双输入文件、保守身份匹配、精度上下界、区间扫描、复核及来源导出。10 项自动测试涵盖两种真实命令入口样例、报告重新读取、物理行重排后来源追踪、同输入零增减、同刊多段、深度差异、标识碰撞、错误输入与保留既有结果。固定种子的 150 组区间数据通过独立逐日枚举比对；日历规则另以按日回退跨越日历桶的解释器比对。完整两份公开文件也已运行，以 62 行政策子包对照 676 行总表得到 691 个证据段。产品边界仍包括无法从卷期或自由文本还原精确日期，以及清单与实际订阅状态可能不同。独立评审由批次另行记录。[测试实录](evidence/tests.txt) · [全量运行实录](evidence/full-run.txt)

公开源文件按日更新。若持有与记录哈希一致的完整下载，可在新建的目录里运行 `python3 samples/extract_public.py ALL.txt BUNDLE.txt EMPTY_DIRECTORY` 重建逐字节摘录。SHA-256 改变时脚本会报错，以免把更新后的资料标为本次样本。对全量文件执行以上公开样本对账命令即可重跑全量口径。

## 回答指定日期的馆员查询

`python -B explain.py samples/scenario-report id:archive fulltext 2024-02-01` 从已保存清单解释 Archive Letters 在当日的新增全文覆盖。结果给出完整日期段、四类依据、原始字段、文件哈希和人工复核原因。这一天由新清单第 6 行支持；日期超出原查询窗口时会报错，区分没有报告段与没有该刊。[逐日取证样例](evidence/explained-day.json)

- **V2。** 根据独立产品评审，逐字段比较新旧纸本与电子 ISSN。共用纸本号而电子号从 1476-4687 变到 2434-561X 时，即使同一 title_id，相关日期段也进入待核，并在两份源行保留冲突原因。单侧字段缺省但另一个有效身份一致的场景不触发该替换判断。11 项测试通过，两份随附离线报告重建逐字节相同。
- **V3。** 新增按“身份、覆盖深度、日期”重开汇总和原始依据的命令，减少人工跨三张 TSV 追查同一访问申诉的步骤。演示报告返回 gained、完整期间 2024-01-01 至 2024-02-14 及支持源 new:6。该结论针对交付清单中的记录。
