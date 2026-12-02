# 转账批次对账簿 · SEPA Tally

财务运营和支付导出开发者可以在向银行提交文件前，逐个核对批次的笔数和欧元控制和。输入是本地 ISO 20022 `pain.001.001.09` XML。终端报告给出汇总差额和应检查的 XML 位置，JSON 还列出每笔转账的金额。程序仅读取文件，在本机运行。

## 运行

需要 Python 3.9 或更新版本，仅使用标准库。以下命令在本项目目录执行。

```sh
python3 -B tally.py examples/balanced.xml
python3 -B tally.py examples/offset.xml --json
python3 -B tally.py - --json < examples/unmeasurable.xml
python3 -B demo.py
python3 -B -m unittest discover -vs tests
```

第二、第三条命令会输出报告并返回状态码 1。实际使用时将示例路径换成自己的 XML 路径。可用 shell 重定向保存 JSON。金额和各批次的笔数本身属于业务数据，应据此选择报告的保存位置。

| 退出码 | 含义 | 处理方式 |
| --- | --- | --- |
| 0 | 本工具检查的笔数、币种和控制和一致 | 继续办理业务所需的其他文件检查 |
| 1 | 文件可读取，发现差异或无法测算的交易 | 按 findings 中从 1 开始的位置回查原文件 |
| 2 | 输入不可读取、XML 结构不支持或输入超过 16 MiB | 检查错误说明和 XML 版本 |

## 怎样读报告

示例有 2 个批次，共 5 笔、33.81 欧元。运行 `examples/offset.xml` 时文件头完全对平，第一个批次申报 10.32 欧元而明细为 10.30，第二个申报 23.49 而明细为 23.51。只复算文件头会漏掉这两处。差额的符号统一为“申报值减明细复算值”。

在 JSON 中，`group` 表示文件头，`batches` 按原文件的 `PmtInf` 顺序排列，`transfers` 按 `CdtTrfTxInf` 顺序排列。路径相对于 `Document/CstmrCdtTrfInitn`，例如 `PmtInf[2]/CdtTrfTxInf[1]/Amt/InstdAmt/@Ccy`。货币金额用两位小数字符串表达。任何交易金额无法确认时，该笔、所属批次及全文件的复算金额为 `null`，其他批次的核对和所有能够统计的笔数照常报告。报告不复制付款人、收款人、银行账号、业务标识或附言。

## 核对口径

- 接受默认或带前缀的准确 .09 命名空间。定位一个文件头、至少一个批次并逐笔读取其直接子节点。用整数欧分相加，每一层的笔数与总额均直接依据实有明细。分组错误不会被相反方向的其他分组错误抵消。
- 文件头及每个批次均须各有一个 `NbOfTxs` 和一个 `CtrlSum`。计数为 1–15 个 ASCII 数字，控制和最多 18 个总数字，按本工具书写口径最多两位小数。正号、前导零、整欧或一位小数可被识别。三位小数（含末尾零）、指数记法及负值会产生诊断。
- 交易范围为 `Amt/InstdAmt`、`Ccy="EUR"`、每笔 0.01–999999999.99 欧元。其他币种、等值金额 `EqvtAmt`、重复或缺失的金额都需人工处理。工具不换汇或代为取整。
- 该结果只评价已列出的控制字段。完整 XSD、账户、银行专属接入规范、签名、授权及付款是否被接受都在本工具的适用范围之外。输入上限 16 MiB，XML 使用标准库 ElementTree，带 DTD 的文件会被拒绝。

## 实际工作依据和边界

| 已查阅材料 | 由此实现的能力 | 剩余边界 |
| --- | --- | --- |
| [EPC SCT Customer-to-PSP Implementation Guidelines 2025 v1.0](https://www.europeanpaymentscouncil.eu/document-library/implementation-guidelines/sepa-credit-transfer-customer-psp-implementation-1) | 表项 1.4、1.5、2.4、2.5 对应文件和批次的强制笔数、控制和。2.95 规定 EUR 指示金额区间及两位小数 | 银行对控制字段的核查依双方约定。本工具只实现 EUR 指示金额分支和指定字段 |
| [Bank of Ireland · PAIN.001.001.09 XML File Structure](https://businessbanking.bankofireland.com/app/uploads/6142222-SEPA-Credit-Transfer-PAIN-001-001-09-XML-File-Structure-Aug-25-V3-FA_7634816.pdf) | 银行用于企业文件准备的格式表给出文件头笔数和控制和精度。工具用直接子节点归属批次 | 银行渠道的其他强制字段需用对应渠道的规范另行检查 |
| [Paysera · XML payment import / Control Validation](https://developers.paysera.com/tools/payment-import/import-formats/xml) | 支付导入流程明确校验控制和与明细总额、申报笔数与实际笔数。由此构建提交前的本地差异报告 | 本项目未调用支付服务，未进行实盘导入或客户访谈 |

需求依据来自公开的企业付款文件准备及导入流程；尚无实测用户节时或银行接收率数据。

## 可复核证据与来源

作者在 Python 3.12.14 上运行了这三个合成案例。原始报告为 [balanced.json](evidence/balanced.json)、[offset.json](evidence/offset.json) 和 [unmeasurable.json](evidence/unmeasurable.json)。`demo.py` 从 XML 独立调用 CLI，复核三个退出码并将每个完整 JSON 与已保存证据比较。[演示结果](evidence/demo.txt) 和 [命令行回归测试](evidence/tests.txt) 记录了作者验证结果。[V0 核心探针](evidence/v0.txt) 记录了最先完成的 0.10 加 0.20 欧元核对。

程序、测试及示例均为本批次原创；所有测试数据均为合成数据。示例文件故意省略账户和结算字段，便于分发与核对。外部规范仅作行为依据，未分发其代码、XSD、客户清单或数据文件。运行时使用 Python 标准库（Python Software Foundation License）；项目未引入第三方包。

## 审查后的改进

V2 修正数值词法。对账只裁去 XML 的空格、制表符和换行，不换行空格包围的金额会定位到该笔 InstdAmt。独立评审最先在 V1 复现了误接收，修正以同一 CLI 输入和合法 XML 空白作对照。

V3 对含无法计量交易的批次另外报告可计量笔数及已知 EUR 小计。示例 unmeasurable.xml 中 5 笔有 3 笔可计量，已知 30.35 欧元，文件全额和差额仍显示 unknown。操作员能够先核对可计量部分，再处理余下两笔；只有各笔都有合法 EUR 金额时才给出完整差额。JSON 的 measurable_count 和 known_eur 在文件头和各批次使用相同语义。

[独立评审与最终复验](reviews/README.md)
