# 采购公告两日期对照

采购过程 <code>ocds-23g63a01-200502</code>，核对范围 <code>/awards</code>。

| 截止点（含） | 截至该点的公告数 | 最近公告 |
|---|---:|---|
| <code>2018-12-31</code> | 1 | S1 |
| <code>2019-01-21</code> | 2 | S2 |

期间公告 S2。

## 10 条净变化

| 字段或条目 | 操作 | 期初值 | 期末值 | 期初来源 | 期间来源 |
|---|---|---|---|---|---|
| <code>/awards/@s:1201/amendments/@s:001</code> | 新增 | 缺失 | <code>{&quot;amendsReleaseID&quot;:&quot;ocds-23g63a01-200502-award&quot;,&quot;description&quot;:&quot;One awarded item has been removed in favor of other two ones.&quot;,&quot;id&quot;:&quot;001&quot;,&quot;rationale&quot;:&quot;Items have been changed after negociations with the awarded supplier.&quot;}</code> | — | S2 |
| <code>/awards/@s:1201/items/@s:14111500/classification/description</code> | 移除 | <code>&quot;Printing and writing paper&quot;</code> | 缺失 | S1 | S2 |
| <code>/awards/@s:1201/items/@s:14111500/classification/id</code> | 移除 | <code>&quot;14111500&quot;</code> | 缺失 | S1 | S2 |
| <code>/awards/@s:1201/items/@s:14111500/classification/scheme</code> | 移除 | <code>&quot;UNSPSC&quot;</code> | 缺失 | S1 | S2 |
| <code>/awards/@s:1201/items/@s:14111500/description</code> | 移除 | <code>&quot;Printing and writing paper&quot;</code> | 缺失 | S1 | S2 |
| <code>/awards/@s:1201/items/@s:14111500/quantity</code> | 移除 | <code>130</code> | 缺失 | S1 | S2 |
| <code>/awards/@s:1201/items/@s:14111500/unit/name</code> | 移除 | <code>&quot;Ream&quot;</code> | 缺失 | S1 | S2 |
| <code>/awards/@s:1201/items/@s:14111506</code> | 新增 | 缺失 | <code>{&quot;classification&quot;:{&quot;description&quot;:&quot;Computer printout paper&quot;,&quot;id&quot;:&quot;14111506&quot;,&quot;scheme&quot;:&quot;UNSPSC&quot;},&quot;description&quot;:&quot;Computer printout paper&quot;,&quot;id&quot;:&quot;14111506&quot;,&quot;quantity&quot;:150,&quot;unit&quot;:{&quot;name&quot;:&quot;Ream&quot;}}</code> | — | S2 |
| <code>/awards/@s:1201/items/@s:14111511</code> | 新增 | 缺失 | <code>{&quot;classification&quot;:{&quot;description&quot;:&quot;Writing paper&quot;,&quot;id&quot;:&quot;14111511&quot;,&quot;scheme&quot;:&quot;UNSPSC&quot;},&quot;description&quot;:&quot;Writing paper&quot;,&quot;id&quot;:&quot;14111511&quot;,&quot;quantity&quot;:20,&quot;unit&quot;:{&quot;name&quot;:&quot;Ream&quot;}}</code> | — | S2 |
| <code>/awards/@s:1201/value/amount</code> | 修改 | <code>13363.23</code> | <code>13452.0</code> | S1 | S2 |

## 原始公告

| 编号 | 公告 ID | 发布时间 | 本地包与位置 |
|---|---|---|---|
| S1 | <code>ocds-23g63a01-200502-award</code> | <code>2018-12-31T23:00:00Z</code> | <code>examples/zambia/01-award.json#/releases/0</code> |
| S2 | <code>ocds-23g63a01-200502-awardAmendment</code> | <code>2019-01-21T09:00:00Z</code> | <code>examples/zambia/02-amendment.json#/releases/0</code> |
