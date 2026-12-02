# 发票舍入账 · Invoice Rails

电子发票接收方在批准付款前，可以沿每项等式查到具体 UBL 字段，核对一分钱的差异从何而来。程序只读原始发票，在本机输出文本或 JSON。目录 `invoice-rails--f9ea--p07`，负责人 P07。

## 运行和复现

需要 Python 3.10+ 标准库。下列命令在本目录运行。

```sh
python3 invoice.py fixtures/returns.xml
python3 invoice.py fixtures/payable-error.xml --json > report.json
python3 -m json.tool report.json
python3 invoice.py - --json < fixtures/mixed.xml
python3 -m unittest -v
```

退出码 0 表示范围内等式全部吻合，1 表示存在差额，2 表示无法形成完整报告（输入或范围问题）。每项保留原声明、预期金额、差额（声明减预期）、公式、原始操作数字段路径以及规则链接。路径中的同名节点序号从 1 开始。文本输出展示路径和公式，JSON 另附可访问的来源链接。

## 检查的金额

从数量、单价和计价基数计算行基础金额，应用行折让与附加费；将行净额与单据级调整按 VAT 类别及精确税率分组，比较税基、组税额、税额合计、未税与含税总额，再扣预付、加付款舍入额。带基数和百分比的行或单据级调整另算一遍。每条等式使用上游的账面金额，便于定位局部矛盾。如单价层列出毛单价及折让，用 R046 精确核验净单价；仅给折让、缺少毛价时，报告说明核验边界。

金额差异旁的 R120、R040 对照结果另按参考规则的**未舍入**目标值及含边界 ±0.02 判断。两种判断都展示，退出码以严格逐分配置为准。

本地 `strict-cent-v1` 配置采用精确有理数表示十进制输入及计价基数除法。行基础额、百分比折让和组税额均四舍五入到分，负半分远离零；加总已入账金额时保持精确。金额字段与分对齐，单价、数量、税率可含更多小数。Peppol R120、R040 与部分 EN 规则在可执行断言中允许容差，因此此处的差额是按所列配置算出的审核提示。项目只覆盖算术，不签发 UBL、EN 16931 或 Peppol 合规结论。

输入为 UBL Invoice-2，单币种、VAT 类型 S（正税率）、Z/E/AE（零税率）。支持负数量。信用票根节点、行税额或行代扣、汇总税舍入、第二税币种及其他税类超出范围。可识别的超范围金额字段带完整路径返回退出码 2。文件限制 8 MiB，数值词法最长 64 字符，DTD、异常金额、重复必需字段和缺失税组均给出输入错误。

## 参照与验收

- 采购方收到单据后，可以批准、整体拒绝或发起部分争议。核对付款控制流程取自 [Peppol BIS Billing 3.0 §4–5](https://docs.peppol.eu/poacc/billing/3.0/bis/)。目前只把接收方所需的金额核验纳入产品。
- 数量与价格基数的关系以及容差来自 [R120](https://docs.peppol.eu/poacc/billing/3.0/rules/ubl-peppol/PEPPOL-EN16931-R120/)，百分比调整另参照 [R040](https://docs.peppol.eu/poacc/billing/3.0/rules/ubl-peppol/PEPPOL-EN16931-R040/)。
- 类别税基乘税率的规则与付款余额关系分别见 [BR-CO-17](https://docs.peppol.eu/poacc/billing/3.0/rules/ubl-tc434/BR-CO-17/) 与 [BR-CO-16](https://docs.peppol.eu/poacc/billing/3.0/rules/ubl-tc434/BR-CO-16/)。
- [OASIS UBL 2.3 Invoice 汇总表](https://docs.oasis-open.org/ubl/os-UBL-2.3/mod/summary/reports/UBL-Invoice-2.3.html)列有行 TaxTotal、WithholdingTaxTotal、总税 RoundingAmount、货币汇总代扣等可选语义。逐项注入后均需拒绝，避免误给完整通过。
- 作者夹具 `returns.xml` 使用 9 × 22.75、−2 × 17.50 两行，加收费 2.25 后，20% 税基 172，应付 206.40。公开样票另通过固定 Git blob 调取，完整原文保留在上游。[OpenPeppol 原始文件](https://github.com/OpenPEPPOL/peppol-bis-invoice-3/blob/master/rules/examples/base-example.xml)
- 两张自建简化样票用于分组和差错复验。手算第一行 3 × 23.70 ÷ 4 = 17.775，入账 17.78，再加 0.50 得 18.28。该组另减 2，计税 3.26，零税组另有 8。含税 27.54 扣预付 10，再减 0.04，实付 17.50。`payable-error.xml` 单独将实付写成 18.50，报告应定位 BR-CO-16 差 1。

## 迭代记录

V0 针对定点除法、负半分及大数运行 `python3 evidence/v0_probe.py`，五组输入均得到手算值。原始结果见 [v0.txt](evidence/v0.txt)。尚待验证 XML 字段到这些运算的映射。

V1 接入 XML、行与单据调整、VAT 分类、金额层级和 CLI 导出。公开样票的两行 2800、−1500，加单据附加 25 后税基 1325，25% 税额 331.25，应付 1656.25。10 项等式均吻合，自建错误样票定位付款额差异，8 项测试通过。原始 [公开样票报告](evidence/v1-public.json)、[错误报告](evidence/v1-mismatch.json)、[测试输出](evidence/v1-tests.txt)。该阶段仍需独立复验核心流程、异常输入及交付范围。

V2 修正 V1 独立评审的三项发现。先复现行税、行代扣及总税舍入三种输入均误判通过，再对照 UBL 字段定义拒绝超范围输入。带方向项在税基及行额报告中保留正负系数、角色及 ChargeIndicator 原值与路径；复算程序从同组行额、折让和收费重建 19.48。替换公开样票原文为自制离线夹具，固定来源的获取与校验可单独运行。10 项测试通过。[V2 测试](evidence/v2-tests.txt) · [含操作数的报告](evidence/v2-replay.json)

V3 将净单价检查推进至毛单价与价格折让，允许单位价格的小数超过两位。毛价 24.82345、折让 0.12345 导出应为 24.7；账面 23.70 会单独命中 R046。另读取上游 Schematron 函数和规则源码（Git blob `378399b4008b0520d2097832d5abb876d3b5b53b`），对 R120、R040 实施含边界的未舍入容差对照。十组输入与独立 Decimal 算式核对，两组规则各有“严格差异、参考容差内”和“超出参考容差”的实例。12 个测试通过。[R046](https://docs.peppol.eu/poacc/billing/3.0/rules/ubl-peppol/PEPPOL-EN16931-R046/) · [Schematron 源码](https://github.com/OpenPEPPOL/peppol-bis-invoice-3/blob/master/rules/sch/PEPPOL-EN16931-UBL.sch) · [十组对照原始输出](evidence/v3-comparison.txt) · [测试](evidence/v3-tests.txt)

## 公开样票及复现

```sh
python3 verify_public.py --download
python3 verify_public.py --file /path/to/base-example.xml
python3 evidence/reference_cases.py
```

前两项任选一种。在线命令读取 GitHub API 固定 blob `bc5930214d267c9eea932d81dc479a83c1cf5021`，仅在内存使用。离线命令接收自行获取的相同字节。脚本先验证 SHA-256 `1b7cc3ff1834c8963f2c93f30f171b58002cbf0b2c52dc8765e7e83aebb9f7c9`，再验证原票及将单价 400 改为 399.99 的派生输入。真实读取的 9228 字节得到应付 1656.25，派生输入 R120 差 0.07。[固定 Git blob API](https://api.github.com/repos/OpenPEPPOL/peppol-bis-invoice-3/git/blobs/bc5930214d267c9eea932d81dc479a83c1cf5021) · [校验输出](evidence/v3-public-retrieval.json)

容差对照仅实现上述两条断言的算术条件；对没有毛价的价格折让、司法辖区税率、税务身份、发票合法性及整套规则结果没有作出判断。
