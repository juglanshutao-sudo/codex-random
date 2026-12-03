# P06 调研：ONIX 供应报价审查

出版商、分销商和书目聚合商在新品上架、临时折扣及跨国调价时，需要回答某条 XML 记录在指定国家、日期、供应商和币种下究竟传递了哪些报价。复核人需要知道每个报价来自哪个 ProductSupply / SupplyDetail / Price、如何设置日期和领土，以及被排除或无法判定的理由。输入为单个本地 ONIX 3.0 或 3.1 产品消息快照。工具输出应保留不同价格类型、币种、零售价与促销价以及供应商，产生可供交接的 JSON 审查记录。

## 已核实的一手参照

| 参照 | 可借鉴的能力 | 本项目的边界 |
|---|---|---|
| [Jonix](https://github.com/zach-m/jonix) | 版本识别，3.0 和 3.1 产品复合结构的数据提取 | 专注报价与来源，不重建通用 ONIX 数据模型 |
| [onixcheck](https://github.com/titusz/onixcheck) | 使用官方 XSD 校验 2.1/3.0/3.1 并指出报错位置 | 审查可解释的业务重叠；结构合规可单独用该程序验证 |
| [Metabooks 指南](https://metabooks.com/es/ayuda/ayuda-metabooks/recommendations-for-metabooks-onix-english-only/price) | 同一示例的长/短标签、成交币种、条件价、起止日期和区间写法 | 平台特定的录入规则仅作为兼容背景，不能升级为标准 |

## 需求与样例

1. [BookNet Canada](https://www.booknetcanada.ca/blog/2020/4/17/sending-onix-30-update-dont-recreate) 解释同一产品的多个市场、供应商及不同国家价格。验收时用两个独立供应商报价，确认不会跨供应商产生冲突。
2. [Google Play Books](https://support.google.com/books/partner/answer/6374180?hl=en-GB) 提供仅适用于美国的 4.99 美元促销（2015-12-21 至 2016-01-02）。测试一天前/首日/末日/次日及另一国家，输出应包含首末日。
3. [BIC](https://bic.org.uk/wp-content/uploads/2025/08/BIC-Bites-Introduction-to-Pricing-in-ONIX-250805.pdf) 说明英国本地和出口市场都可能使用 GBP。测试不能通过币种判断地区。
4. [PASA 指南附录 A](https://publishsa.co.za/wp-content/uploads/2024/11/PASAMeta_Prod-Guidelines-Nov2024.pdf#page=43) 明确 sales rights → market → price 的层级继承关系。若上一级未知，程序不能退回默认全球范围。
5. [EDItEUR 格式规范公开副本 P.26](https://www01.hanmoto.com/pub/onix/ONIX_for_Books_Format_Specification_3.0.2.html) 说明价格可从消息头继承货币和价格类型，日期边界为含当天，零价和无法报价需区分，数量价格和离散价格带有别于简单金额。
6. Metabooks 的 14 起、15 止以及 24 + 日期格式 06 提供同一时段的等价表示。需容许示例中合法 short/reference 两种标签或清楚报告限制。

## 范围

精确定义筛选的输入条件及输出位置。只将同一产品和供应商、同币种、同价格类型/限定条件、同日同国生效的不同数值标成“潜在重叠，待核对”。数量价、折扣规则、未知地区码、销售渠道限制、币种缺失、未估价等要保留原始信息并明确待核。销售权、市场状态和库存会影响能否成交，本工具给出的是报价候选，不是可售性决策。离线运行不换汇，不改写源文件、推送零售平台或同步增量消息。建议使用自主编写的最小样例；不拷贝有版权的第三方文件。

## 实现复核采用的规则

- 05 是删除已有产品记录的通知。删除快照保留通知而不产生报价。06 类供应商标识为 GLN，01 属于自定义方案，应保留命名域。程序只对这两类有明确依据的标识跨来源关联；单次查询不验证 GS1 名录中的登记主体。[删除通知](https://ns.editeur.org/onix/en/1/05) · [供应商标识](https://ns.editeur.org/onix/en/92) · [GS1 校验位](https://www.gs1.org/services/check-digit-calculator)
- Metabooks 用订购 50 册说明最低订购量，还区分暂定价格。项目把购买数量作为查询参数，暂定和未知状态移交复核。EDItEUR 区分增值税、销售税与环保税，项目保留原始税项，不推算税款。[Metabooks 指南](https://metabooks.com/es/ayuda/ayuda-metabooks/recommendations-for-metabooks-onix-english-only/price) · [价格状态](https://ns.editeur.org/onix/en/61) · [税种](https://ns.editeur.org/onix/en/171)
