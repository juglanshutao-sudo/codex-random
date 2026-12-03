# P06 独立产品评审

评审任务为 create_batch / 20261202-f706594b80d9 的普通产品评审，执行人为 data_review，向 /root 报告。2026-12-03 UTC，Linux 6.18.64，Python 3.12.14。V1 提交 `31a07935b199c90dbfdcc86daf55d48542a9ba42`，项目树 `e1afb13553c4b42db32e26721fecf3b6566e5838`。先使用 `git rev-parse 提交:项目目录` 确认树对象，再从 `git archive 提交:项目目录` 提取独立临时副本，以下观察均来自该版本。

## 实际操作与参照

运行 `python rewind.py history examples/releases/*.json --ocid ocds-213czf-000-00002 --path /tender/value/amount`。重新读取 CSV，先从 2016-01-01 公告取得 1000 USD，后从 2016-02-05 修订取得 2000，来源均定位到包内原 release。`python tools/verify_examples.py` 重建四份交付输出，编译记录与官方教程的 JSON 一致。`python tools/check_sources.py` 核对 42 个文件，9 个自动测试通过，包含同刻不相容写、匿名数组元素以及移除后再添加。源码根据随附 schema 决定整表数组和 ID 数组合并，金额使用 Decimal。有效例子的原始字段与时间线适合编辑复查。[OCDS 合并指南](https://standard.open-contracting.org/latest/en/guidance/build/merging/)

## 发现 P06-1 · 整表数组内空值 · 中

复制 `examples/releases/01-tender.json` 到 bad-list.json，仅将第一份 release 的 `tender.submissionMethod` 设为 `["electronicSubmission",null]`。运行 `python rewind.py snapshot bad-list.json --ocid ocds-213czf-000-00002`，实际退出 0，快照仍带该数组；用 history 和 `--path /tender/submissionMethod --format jsonl` 查询也把原数组写入变动记录。

使用 jsonschema.Draft4Validator 和仓内 `resources/release-schema-1.1.5.json` 单独校验该 release，仅收到一条错误，路径 tender/submissionMethod/1，原文 `None is not of type 'string'`。整个字段可以用 null 删除，但数组成员只接收字符串。core.py 的 check_literal 对所有 None 提前返回，使含无效值的编译结果可被下游当作核心格式使用。建议检查整表数组项和子字段的实际可空性，对该输入退出 2 并显示元素位置；保留合法字段删除行为。

责任人为 P06 作者，发现人为独立评审 data_review。V1 满足教程与原有 fixture，P06-1 已报协调者，待修正后重跑快照及查询。
