# P06 · ONIX 报价独立评审（V1）

评审人 /root/formats，2026-12-02。对 2e758317c1f91c90c5b6bc3bf11eb14646309af7 的 P06 核对 Git blob 并从独立副本运行。日期、样例筛选与 JSON 交接通过，删除通知和带附加供应商 ID 的同源报价需修正。

- 运行 `python -B -m unittest discover -s tests -v`，12 项通过。逐次调用 `python onix_audit.py examples/retailer-guide.xml --country US --date 日期 --format json`。2015-12-20、12-21、2016-01-02、01-03 的入选美元金额为 9.99、4.99、4.99、9.99。01-02 改查 FR 得 EUR 5.00，与公开原例一致。短标签 short-range.xml 查 DE、2018-12-31 得 EUR 22.99。日期 2016-02-30 退出 2 并给出无效日提示。[Google Play Books 示例](https://support.google.com/books/partner/answer/6374180?hl=en-GB)
- 将 winter-offers.xml 的 US、2016-01-02 查询重定向至 winter.json，启动独立进程读取。一个产品有 4 条 included、1 条 review，只有普通美元两条列为冲突。
- **撤回记录仍有有效报价**。仅将 winter-offers.xml 的 NotificationType 从 04 改为 05，使用相同 CLI 查询。结果依然是 4 条 included、1 条 review、1 组冲突、notices 为空，重现主写者发现。onix_audit.py 的 evaluate（第 215 行起）直接遍历 ProductSupply。建议先处理删除通知的语义，保留记录、通知码及源路径，覆盖带残余报价和无报价两种情况。[EDItEUR List 1 code 05](https://ns.editeur.org/onix/en/1/05)
- **同一供应商的额外 ID 使冲突漏报**。在原例两个 SupplyDetail 各保留第一条价格，两个供应商均取角色 03、姓名 Harbour Books、SupplierIDType 06 与同一校验位正确的 GLN 5012345678900，只在第二家额外加入 SupplierIdentifier（01，IDTypeName local，IDValue WAREHOUSE-A）。两价均用 02、USD，无 qualifier，分别为 9.99 与 13.50。US、2016-01-02 的 JSON 显示两条均 included，conflicts 却为空。P.26 允许同一供应商列出多个方案的标识。supplier_information（第 159 行起）将整套 ID 当作相等键，使增添 ID 改变身份。建议在同一角色下识别共享的可靠标识，遇矛盾时标记身份待核，并保持不同标识方案/本地命名域的区分。复验应含附加 ID、同名但不同 GLN、同数值却不同标识类型。[ONIX 3.0 P.26](https://www01.hanmoto.com/pub/onix/ONIX_for_Books_Format_Specification_3.0.2.html) · [EDItEUR List 92 code 06](https://ns.editeur.org/onix/en/92/06)
