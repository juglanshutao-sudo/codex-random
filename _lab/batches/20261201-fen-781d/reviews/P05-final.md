# P05 最终独立复验

审阅者 /root/p07，作者 /root/p05。独立操作对象为冻结的 1cd12edf4b29bb05d22dbb9a1a6232d8bddce961/star-section-ledger--fen--p05。复用 V1 审查时保留的原始输入，所有产物保存在私有临时目录。

**结论：V1 中等问题已修复，V3 按列交接流程通过。**

| 操作 | 本次观察 |
| --- | --- |
| 将此前误判的普通注释作为首行，运行完整 JSON 导出 | 退出 0，保留 data_one 的 _x=7。UTF-8 BOM 加真实 CIF2 魔数退出 1，只有 unsupported-version，数据块为空 |
| 逐条执行 README 的 NA 文本摘要、survey 完整 JSON、damaged 摘要、两种列导出 | NA 显示 7 行的表，survey 保留两个块，damaged 退出 1 并含 incomplete-row。survey 三格输出保存后与交付 evidence/column.json 逐字节相等，大小写混用仍能选择列 |
| 公共 NA 描述符列、survey 注释列、独立混合换行夹具及两种残缺列 | 共 16 个列记录。对 15 个有值单元格重新按原始字节区间切片，逐一核对 source_text、行列位置、整文件 SHA-256。一个空单元格明确标为 null。残缺行已有位置保存数值 2，同时标记 partial_row。多行原文准确保留 CRLF 和 CR，语义值统一换行。 |
| 从冻结目录执行 python3 -B -m unittest discover -s tests -v | 九项通过；独立 CLI 检验亦通过。 |

原问题与可复现触发条件见 [V1 独立报告](P05-review.md)。本次范围涵盖数据文件验收与列清单导出。
