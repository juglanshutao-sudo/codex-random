# V4 独立终验 · 跨期复查队列

**结论：PFM-3 已关闭，P15 通过独立交付验收。** 原 V1 的 PFM-1、PFM-2 在本次冻结版继续通过。审查人为 `/root/arts_topics`；日期为 2026-12-03 UTC，环境为 Debian 13 x86_64、CPython 3.12.14。运行版本从 `git archive 5431cfb2f9a83bd15aa21afcd6972cf99b2caa69:parent-filing-map--f706594b80d9--p15` 解到新的临时目录。以下测试不使用产品模块构造预期结果。

## 重跑 V3 的实际失败输入

采用上版[独立评审](final-product.md)记录的 XML 修改方法，保留相同子 LEI、直接母公司角色、源记录及发布范围，重新执行 `compare_filings.py`。四组状态都能在 CSV 按 `review_required=True` 筛出。单独打开 JSON，主观察都是 REVIEW_REQUIRED，汇总的 required_slots 和 comparable_review_slots 都为 1。

| 前期 | 后期 | review_sides | missing_sides |
|---|---|---|---|
| MISSING | CONFLICT | after | before |
| CONFLICT | MISSING | before | after |
| MISSING | AMBIGUOUS | after | before |
| AMBIGUOUS | MISSING | before | after |

直属后期冲突案例仍可追到 RR 第 1 和第 3 条。使用相同输入运行旧版会把它列作 EVIDENCE_FIRST_OBSERVED 并从复查队列遗漏，V3 的报告记录了该差异。

## 独立构造 30 组跨期 XML

从 `examples/audit` 拿取格式有效的记录作模板。用 ElementTree 填写两期的名单、起点、终点、角色、例外原因及正确的 RecordCount。每次分别运行 JSON 和 CSV 出口，将 CSV 写到文件后用 DictReader 重新打开。以构造输入时的状态表判断每侧和每个角色是否有证据、缺记录或待复查，另算去重后的角色数、可比复查角色、前后期各状态数与覆盖率分子，逐项和输出比较。

首先让第一个机构的 direct 角色取 MISSING、REPORTED、EXCEPTION、AMBIGUOUS、CONFLICT 的全部 25 个有序前后组合，其他角色均缺记录。AMBIGUOUS 由自指记录产生。CONFLICT 同时含三个不同的有效父 LEI 与一条 NON_PUBLIC 例外，要求两种导出中都保留三个候选、四条证据。同一角色两侧都冲突只占一个待复查名额。全部 25 个组合通过，常规初见、缺失、确认母公司与例外互转等观察码符合输入事实。

另将两个子 LEI 的 direct、ultimate 四个角色按顺序安排为前期 `CONFLICT / AMBIGUOUS / MISSING / CONFLICT`，后期 `CONFLICT / MISSING / AMBIGUOUS / REPORTED`，在五种条件下重跑。

| 名单与发布范围 | 待复查角色 | 可比复查角色 | 实际主要观察规则 |
|---|---:|---:|---|
| 两期同名单、同范围 | 4 | 4 | 四行均 REVIEW_REQUIRED |
| 同名单，全球发布变为单 LOU | 4 | 0 | 四行均 PUBLICATION_SCOPE_CHANGED，同时保留复查标记 |
| 后期只观察首个机构 | 3 | 2 | 共同范围内待复查者列 REVIEW_REQUIRED，退出名录者列 WATCHLIST_LEFT |
| 两侧分别只观察各自一个机构，无交集 | 3 | 0 | 只列 WATCHLIST_ENTERED 或 WATCHLIST_LEFT，现有一侧仍可待复查 |
| 上一行的名录同时变换发布范围 | 3 | 0 | 名录进出与复查两条信息分别可筛选 |

四角色同范围时，前期有两次 CONFLICT 和一次 AMBIGUOUS，后期各一次，按期计数正确。清单外的一侧未误入 missing_sides。逐行检查 JSON 的 review_required 为布尔值、CSV 对应 True/False；review_sides、missing_sides、evidence、状态、观察码一致。

## 官方数据与既有案例

继续用上轮单独从 GLEIF 下载、经 ZIP 散列核对的两期六份原生 XML。再次逐字节核对 V4 冻结成员，用原生 LEI 记录生成清单，并打开本版重新生成的 CSV。固定并集为 29 个机构、58 个角色，两期有申报分别为 14 和 36。各用各自名录时，两侧分母分别为 22 和 36，可比角色为 0，百分比均为 null，共 22 个退出、36 个进入。固定口径下分别得到后期缺失 14、后期初见 36、双方缺失 8。各条两侧证据按序号复核到原生 RR 和 RepEx。

原四行审计案例的换母、申报转例外、关系跨时间边界及两侧无证据结果均保持。自行删除后期一条原生关系后，该 direct 行变为 EVIDENCE_ABSENT_AFTER，其他角色和随之更新的证据序号正确。原自指两角色、开始/结束纳秒边界、时区等价和超出精度的错误定位均通过。

```sh
python3 -B tests/test_filing_map.py
python3 -B tests/test_comparison.py
python3 -B tests/test_review_visibility.py > visibility.json
cmp visibility.json evidence/v4-review-visibility.json
python3 -B tests/release_oracle.py > release.json
cmp release.json evidence/v3-release-oracle.json
python3 -B tests/official_oracle.py demo/official-map.json
```

单期 14 项和跨期 9 项测试通过；新增作者测试中的 15 组与其原始 JSON 证据逐字节一致，两期官方 oracle 输出亦可逐字节复现，单期 oracle 确认 matched_report=true。上述官方数据为格式样本；此终验覆盖交付工具的文件比对、角色分类与审计工作流。
