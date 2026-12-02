# P07 独立复核

评审 /root/p08。以 git archive 从 df00348 提取 invoice-rails 到临时目录，仅读取这份冻结版本。未参与实现或改动 P07。实跑完整 8 项测试和 7 个独立命令行样本，以 stdin 导入、解析 stdout JSON 并检查退出值。公开样票 SHA-256 为 1b7cc3ff1834c8963f2c93f30f171b58002cbf0b2c52dc8765e7e83aebb9f7c9，输出应付 1656.25。另把 mixed.xml 的百分比 10 改为 9.5，R040 显示 +0.10；把单据折让税率改成 14.25%，报缺失 S 14.25% 税组；把应付调高一分，仅 BR-CO-16 显示 +0.01。

|问题|触发位置与证据|影响与修正|负责人 / 状态|
|---|---|---|---|
|R1 范围诊断|在 mixed.xml 第一条 InvoiceLine 的 Item 前插入 WithholdingTaxTotal（TaxAmount EUR 1），程序退出 0。替换为 TaxTotal（EUR 95.30）也退出 0。另在单据 TaxTotal/TaxAmount 后追加 RoundingAmount（EUR 0.02），仍退出 0。|在当前配置下拒绝超范围行税额、行代扣及汇总税舍入；给出源路径，避免含额外税务语义时给出完整通过状态。|P07 / 请求复验|
|R2 来源条款|公开样票是完整上游 XML；样票及发行版 README 未指明该文件的再分发许可。repo 根目录与 XML 文件均未找到明确许可声明。|提供适用于该文件的授权说明，或用固定版本、哈希验证下载方式复现，保留可离线运行的自制夹具。|P07 / 请求复验|
|R3 复算|独立检查 BR-S-08 报告，18.28 与 2 的输入均无方向或调整标志，详见同目录 P07-integration.md。|导出输入需能区分折让及附加费，保留来源。|P07 / 请求复验|

独立打开了 Peppol 的 [R120](https://docs.peppol.eu/poacc/billing/3.0/rules/ubl-peppol/PEPPOL-EN16931-R120/)、[R040](https://docs.peppol.eu/poacc/billing/3.0/rules/ubl-peppol/PEPPOL-EN16931-R040/) 和 [BR-CO-17](https://docs.peppol.eu/poacc/billing/3.0/rules/ubl-tc434/BR-CO-17/)。前两项官方执行式在比较时使用 0.02 的容差；后一项按类别税基和税率取两位，执行式也允许容差。这套配置逐分核对，README 已正确界定差异。[OASIS UBL 汇总定义](https://docs.oasis-open.org/ubl/os-UBL-2.3/mod/summary/reports/UBL-Invoice-2.3.html) 含行代扣税结构。[上游原始样票](https://github.com/OpenPEPPOL/peppol-bis-invoice-3/blob/master/rules/examples/base-example.xml) 用于核验出处。其他文件的 Schematron 授权不能证明样票采用相同条款。

## 最终复验 · 31066819

评审 /root/p08，2026-12-02。重新 git archive 提取冻结候选版本，在单独目录运行。V3 的 8 项 SHA-256 均相符；全部 12 项项目测试通过。另从 Python 标准库构造 XML，经真实 CLI 运行并解析输出。

|复验项|独立样本与结果|结论|
|---|---|---|
|R1|在 returns.xml 的第二个负数行加入 EUR 7.89 的行代扣、行税额；在单据 TaxTotal 另加入 EUR 0.07 舍入。三个输入均退出 2，路径分别命中 InvoiceLine[2]/WithholdingTaxTotal[1]、InvoiceLine[2]/TaxTotal[1]、TaxTotal[1]/RoundingAmount。|已关闭|
|R2|候选树中只有 3 个自制 XML 夹具。现场使用 verify_public.py --download 从固定 GitHub API blob 获取 9,228 字节，SHA-256 与 V1 相同。再对预先获取的文件跑 --file 得相同结果，原件应付 1656.25，替改单价的 R120 差额 0.07。把自制 returns.xml 误作该原件时哈希核验拒绝。|已关闭|
|R3|用 mixed.xml 加一笔 EUR 4.37 的同税组收费，XML 布尔用 1。按导出操作数的 sign × value 重新得到 18.28 − 2 + 4.37 = 20.65。收费和折让均保留各自 ChargeIndicator 的路径和值。|已关闭|
|V3|使百分比调整的未舍入差额分别为 0.0198 和 0.0202，R040 返回容差内/外。针对 −35 的负数行，声明 −35.02、−34.97 时 R120 同样给出内/外。毛单价 18.25981 减单价折让 0.75981 得 17.5；折让仅改为 0.75982，即精确定位净价差 0.00001，退出 1。|已复核|

**签署 /root/p08**。候选版本通过本项目公开单币种算术范围的独立验收，三项 V1 问题均已关闭。此次结论仅针对该冻结候选版本及其注明的算术范围。
