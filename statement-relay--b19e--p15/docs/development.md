# 设计与迭代记录

项目登记 415 / P15，批次 20261201-b19e74a3，负责人 /root/p15。目录 statement-relay--b19e--p15。C 类财务数据工具，目标是给需要汇总多次下载记录的人一份可解释且可重放的活动分录表。本项目的输入是账户内银行签发的交易事件，能力集中在身份、更正与审计。

## 参照与取舍

| 参照 | 已核对的内容与本项目的处理 |
| --- | --- |
| [GnuCash 用户邮件（2024-02）](https://lists.gnucash.org/pipermail/gnucash-user/2024-February/110880.html) | 银行跨文件复用 FITID 会破坏重复检测。构造同号不同工资的复现样本，两份原始声明都保留。 |
| [OFX 工作组 2.0.1 DTD 的 LibOFX 镜像](https://raw.githubusercontent.com/libofx/libofx/master/dtd/ofx201.dtd) | 检查 STMTRS、BANKTRANLIST 与 STMTTRN 的嵌套、四个必需交易字段、CORRECTFITID/CORRECTACTION 成对及 DELETE/REPLACE 注释。四份模拟报表通过此 DTD 的 lxml 验证。DTD 具有其原版权，此处只提供链接及文件摘要。 |
| [ofxtools 银行报表模型](https://github.com/csingley/ofxtools/blob/master/ofxtools/models/bank/stmt.py) | 独立解析器对 BRANCHID、账户类型、交易类型、十进制金额、可选更正标识及币种子结构的模型。币种转换不在本实现范围，存在相应交易聚合时拒绝该文件。 |
| [FDX OFX 2.2 §11.14.1](https://financialdataexchange.org/common/Uploaded%20files/OFX%20files/OFX%202.2.pdf#page=337) | 原范例中 FITID 00002 的支票 −200、00003 的 ATM −300、账面余额 200.29。用独立生成器重建这三项数值和对应账户，测试检查前导零、签发日期与发生额。未照搬原文，使用自建信封与日期元数据。 |

## V0 · 实质核心验证

风险是同一条更正链是否依赖下载顺序。将目标到更正画成有向边，先求无向连通分量，再判定唯一、无环、没有缺失根的链。与原始金额相同的另一账户保留同一 FITID。测试在三个源文件的全部六个排列上逐次建新库，活动分录、来源和完整 JSON 逐项相同。验收采用手算的 USD 996.35 与 EUR 20.20，并核对删除指令的历史链。本阶段回答乱序还原假设，不能处理银行两条相矛盾的说法时，进入 V1 审计工作流。

## V1 · 实质端到端交付

加入 SQLite 事务式源文件归档、SHA-256 原件回读、确定性来源索引、整条关联链隔离、CSV / JSON / 可读摘要、严格返回码，以及从原始 XML 独立检读全部来源位置的程序。单个账户净额使用 Decimal 的充足精度，单链币种不一致时隔离。有争议的语料中保留 14 个来源位置、3 条待查链，未受影响的 USD −3.75 和 EUR 20.20 仍可导出。

作者在 Python 3.12 上运行 README 的两条验证命令。附加结构验证需 lxml 和下载的 DTD，可运行 `python3 tools/validate_dtd.py /path/to/ofx201.dtd`。本项目只用公开规范片段重建的案例和合成账户，没有使用真实账户数据。V1 等待独立评审，后续依据可复现的问题和参照差距迭代。
