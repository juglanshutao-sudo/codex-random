# Binround · 维修库房补货单

维修物料员可以用盘点数、尚未收货的采购行和工单预留量，在给定日期生成一张按供应商排列的补货建议单。每行显示可用量、触发阈值、原始缺口、整包数和预计超出目标的数量。逐笔审计可以回答“为什么这张在途单据没有抵扣缺口”。

## 运行

在项目目录使用 Python 3.10+ 标准库。实际运行环境为 Linux、Python 3.12.14。

```sh
python3 -B binround.py examples/bins.csv examples/movements.csv --through 2026-12-07
python3 -B binround.py examples/bins.csv examples/movements.csv --through 2026-12-07 --format json -o review.json
python3 -B -m unittest discover -s tests -v
```

第一个命令将 CSV 写至标准输出。用 `-o 文件名` 保存。可直接打开已生成的 [示例补货单](examples/buy-sheet.csv) 和 [逐笔审计](examples/audit.json)。审计包含截止日和两个输入文件的 SHA-256，方便归档核对。程序先校验整份输入，再原子替换指定的输出文件。无效输入返回状态 2，标准错误给出原因。

## 用示例核对一次采购建议

示例是自编维修场景。PUMP-1 货位有 4.5 m 密封条，12 月 5 日确定到货两卷，每卷 2.5 m，12 月 7 日的维修工单预留 6 m。截止当日可用 3.5 m，低于阈值 5 m。要补到 10 m 需 6.5 m，至少 3 卷。供方此行起订 4 卷，因此买 10 m，结余预计 13.5 m。审计中可看到一张取消的订单、一张待确认的申请和一笔次日才需要的预留，各自排除的原因均已记录。

| 货位 | 截止日可用 | 建议 | 补货后可用 |
| --- | ---: | --- | ---: |
| PUMP-1 | 3.5 m | 4 卷密封条 | 13.5 m |
| PUMP-2 | 5 m | 到达最低线，暂缓 | 5 m |
| LATHE | −9 个 | 2 箱 M8 螺母，每箱 24 个 | 39 个 |

筛选 CSV 的 `decision=order` 可得到本次采购行，`hold` 行保留了暂缓采购的理由。超目标量帮助买方识别整包采购产生的额外占库。

## 准备库存与单据

两份 UTF-8 逗号分隔文件接受 BOM、引号、列换序、首尾空格。表头采用示例内精确字段名。数量只接受通常的十进制写法，最多 18 位整数、6 位小数。使用整数百万分之一单位精确计算。

| 库存表字段 | 填写方式 |
| --- | --- |
| bin, sku, supplier | 明确到货位的物料键，每个货位和 SKU 组合仅一行，每行一个供应商 |
| issue_unit, pack_unit, pack_size | 发料单位、订购包装名、每包包含的发料量。包装换算大于零。两种单位同名时每包必须等于 1 |
| min_packs | 触发时该采购行的供应商起订包数，允许 0 |
| on_hand, minimum, target | 盘点时可用实存、触发线、补货目标，均为非负发料单位。目标大于或等于触发线 |

| 流转表字段 | 填写方式 |
| --- | --- |
| ref | 全表唯一的单据行号，如 PO-120/1。多行单据需带明细号 |
| bin, sku | 与库存行对应。每笔预留指定一个出库货位 |
| kind, status | 收货为 receipt，预留为 reservation。状态选 firm、pending 或 cancelled |
| due | 收货或领用日期，采用 YYYY-MM-DD |
| quantity, unit | 仅填尚未履行的正数量。单位须与该货位的发料或采购单位完全匹配。独立包装单位按整包录入 |

输入应反映同一次盘点，已收货数量计入现存，已领用的预留量从未结单中移除。过期但尚未履行的 firm 单据也计入截止日。可用库存等于现存加确定到货减确定预留。严格低于 minimum 时才补货，包数取向上整包和起订量的较大者。每个货位独立采购，跨货位合单或按供应商总金额起订的合同需要另外处理。指定日期的净余额用于制定采购建议，同一天内的收发顺序、供应商交期和实际发生的缺货需买方另行核实。此工具没有采购下单接口。

## 需求依据与参照

| 实际查阅的公开文档 | 直接观察与取舍 |
| --- | --- |
| [Oracle Min-Max Planning](https://docs.oracle.com/en/cloud/saas/supply-chain-and-manufacturing/26b/famml/how-min-max-planning-replenishment-quantities-are-calculated.html) | Oracle 按库存、供应和需求计算可用量，以严格低于最低线触发，再应用订购量约束。Binround 实现这个判断，将这些中间量随建议导出。Oracle 同时支持多种需求选项、供需截止日及最大订购量。 |
| [IBM Maximo Reorder Formular](https://www.ibm.com/support/pages/node/1133109) 和 [单位转换排障记录](https://www.ibm.com/support/pages/node/95905) | IBM 记录了维护工单预留和订货单位的实际工作流，以及缺失单位转换时符合补货条件的物料消失的案例。Binround 要求显式的包装换算，出错时指出数据行。Maximo 的合同、批次和失效日管理仍需业务系统承担。 |
| [Odoo 18 Reordering Rules](https://raw.githubusercontent.com/odoo/documentation/18.0/content/applications/inventory_and_mrp/inventory/warehouses_storage/replenishment/reordering_rules.rst) | Odoo 的手动补货表允许买方检查后发起订购，其文档示例用整包向下舍入以控制最高存量。Binround 针对愿意接受整包超储的库房，向上达到补货目标并显示超量。报价、制造及运输路线由其他系统管理。 |

Oracle 和 IBM 文档于 2026-12-01 查阅，Odoo 文档于 2026-12-02 查阅。上述排障记录表明单位混用会造成实际漏补。我们推断，可以用一张带换算依据的采购清单减少人工逐行复算；尚未在实际库房衡量节省的工时或采购效果。没有运行上述商业系统。业务规则比较源于文档，示例、源代码和测试均为本项目原创，无第三方代码或数据再分发。

## 交付与验收

P05 负责人维护本目录。`binround.py` 负责导入、截止日过滤、审计与导出，`replenishment.py` 负责数量换算和整包计算。验收包含两个独立货位处理同一 SKU、负可用库存、恰好达到阈值、供应商起订、非法数据及输入文件保护。单测和 CLI 回归均可在无网络环境运行。阶段证据在 [迭代记录](evidence/stages.md)。

## 发现被后续收货遮住的缺货

`lowest_projected_balance` 是起始现存量和各个到期日日终余额中的最低值；`first_negative_close` 指出首个负数日，空值表示未观察到日终缺货。JSON 的 `daily_balances` 给出当天收货、预留、结余和参与计算的单据引用。同日单据先合计，输入没有时刻，无法判断日内先后。例如现存 3 件、12 月 2 日预留 8 件、5 日到货 12 件，则 7 日结余为 7，2 日已出现 −5。截止日的采购判断和期间缺货可以同时成立。

两种导出都带有由原始文件内容和截止日计算的 `snapshot_id`，采购单可直接与对应审计核对。起始现存是用户提供的同一快照；截止日之前尚未执行的过期单据依其原到期日投影，不能据此推定过去真正发生过缺货。

[独立终审](../_lab/batches/20261201-003cd6c1/reviews/P05-final.md) · [批次作品与复验](../_lab/batches/20261201-003cd6c1/README.md)
