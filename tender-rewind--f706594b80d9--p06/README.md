# Tender Rewind

采购编辑可以用同一 OCID 的多份 OCDS 公告还原任一时点的采购状态，并追到改变金额、合同条款或中标结果的原始公告。所有命令在本目录运行。需要 Python 3.10+，仅使用标准库，读取本地 JSON 文件。

## 估价何时从 1000 美元变成 2000 美元？

随附的是 Open Contracting Partnership 教程中「Data merging tool」项目的五份示例包。第一次招标在 1 月 1 日发布，1 月 31 日更新说明，2 月 5 日提高估价，3 月 1 日和 3 月 3 日分别发布一份 750 美元的 award。原包内的 URI 保留为来源标识，查询使用本地内容。

```sh
python rewind.py history examples/releases/*.json --ocid ocds-213czf-000-00002 --path /tender/value/amount
python rewind.py snapshot examples/releases/*.json --ocid ocds-213czf-000-00002 --as-of 2016-01-31
python rewind.py snapshot examples/releases/*.json --ocid ocds-213czf-000-00002 --as-of 2016-03-02T12:00:00Z
```

| 发布时间（UTC） | 估价变化 | 来源 |
|---|---:|---|
| 2016-01-01 09:30 | 新增 1000 USD | [首次招标](examples/releases/01-tender.json) |
| 2016-02-05 10:30 | 1000 → 2000 USD | [招标修订](examples/releases/03-amendment.json) |

[估价变动 CSV](examples/output/estimate-history.csv) 可以直接用表格软件打开。[1 月底快照](examples/output/january.json) 保留原估价。[最终快照](examples/output/compiled.json) 有两条独立的 award。按 3 月 2 日中午查询时只有第一条。

## 查询自己的公告

```sh
python rewind.py snapshot package-a.json package-b.json --ocid YOUR-OCID --as-of 2025-06-30 > compiled.json
python rewind.py history package-a.json package-b.json --ocid YOUR-OCID --path /contracts --format jsonl > contract-changes.jsonl
```

- `--as-of` 包含该时刻。日期表示该 UTC 日全天。精确时刻需要时区，例如 `2025-06-30T17:00:00+01:00`。排序以 release 的 `date` 为准，不用包的生成时间。省略截止时间读取全部公告。
- 路径使用斜线分段。对象数组以稳定的 `@s:文字ID` 或 `@i:整数ID` 分段，例如 `/awards/@s:ocds-213czf-000-00002-award-supplier-one/value`。字段与 ID 中的 `~`、`/` 分别写成 `~0`、`~1`。查询包括该路径及其后代。按照整表替换的数组在数组本身记录完整前后值。
- `history` 默认输出 CSV，也支持逐行 JSON。每行有操作、前后值、公告 ID、原始时间和 tag、本地文件及其 `#/releases/N` 位置、原包 URI。新增行的 `before`、删除行的 `after` 用 JSON `null` 表示缺失。删除整个对象时会保留对象级和叶子级证据，用精确金额路径也能查到删除。相同值重发不会产生变更行。
- 相同 OCID 内，同 ID 同内容的重发去重并报告出处，同 ID 不同内容报错。并列时间且写入相容的公告按 ID 排序；争写同一字段或删除另一公告更新的父对象时报错并指出路径。业务上有理由按 ID 决定先后时可用 `--ties id`，日志会注明这一选择。诊断写入 stderr，输入错误退出码为 2。
- 输入支持多个过程，一次命令选择一个 OCID。输出是可独立保存的 compiled release。截止日前没有该过程时返回错误。为确保时间线可解释，已编译的 release 和声明扩展的包会报错。未来公告的日期用于筛选，其字段不参与当前快照计算。

## 合并范围

以随附的 OCDS 1.1.5 release schema 为准。普通对象递归合并，省略字段保留，显式 null 删除。忽略空对象与空的标识符合并数组。普通数组元素按 ID 合并并保持首次出现次序；核心 schema 的整表例外（如 additionalIdentifiers）、原始值数组以及没有 ID 字段的对象列表按整表替换。部分数组允许无 ID 的对象，此类对象按公告与其原数组位置单独追加。重复的数组标识符报错。带语言后缀的核心属性按 schema 的 patternProperties 识别。根部 id、date 和 tag 在合并后重新生成，业务对象的 id 按正常规则处理。JSON 小数按十进制读写。

本工具面向核心字段的时间重放，执行所需的结构和类型检查。未声明的扩展字段会指出具体路径。引入扩展的包需要按扩展 schema 单独定义匹配规则。工具保留公告时间含义，无法推断现实合同的生效日、获取缺失的公告或核实采购真实性。内存开销与选中公告和导出的变动数量相关。时间解析支持普通 RFC 3339 秒及小数秒，历法范围由 Python datetime 决定，不接收闰秒 `:60`。

## 验证与来源

```sh
python tools/probe.py
python tools/check_sources.py
python -m unittest discover -s tests -v
python tools/verify_examples.py
```

[来源、授权和同类项目对照](evidence/research.md) · [42 个文件及原始下载的哈希](evidence/sources.json) · [阶段记录与重跑结果](evidence/stages.md) · [实际自动验证输出](evidence/v1-results.txt)
