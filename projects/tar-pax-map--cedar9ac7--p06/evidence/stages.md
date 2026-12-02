# 实际迭代记录

V0 / 2026-12-01。在临时目录运行 examples/v0_probe.py（会写 probe.tar），分别观察 Python 逻辑成员、原始 512 字节记录与 GNU tar -tRf。全局记录头位于块 0、局部记录头位于块 2、成员头位于块 4、载荷位于块 5。原始输出在 v0.txt，立项与参照在 ../research.md。

V1 / 2026-12-02。实现严格校验头部和结束标记的物理扫描、PAX 覆盖作用域、GNU 长名、成员及区段输出、二分查询，构造合成样本。实现 SHA-256 ce03721c647b718220f19f0ad134419af0a119ff09a2e1452184ea42ffc1cca4。v1-tests.txt 与 demo.txt 留存端到端及三种写入格式的差分测试。

V2。独立评审 /root/p04 构造局部 PAX size=3 而原始八进制区失效的归档。V1 返回 byte 1148 invalid octal。作者复现，并在解码普通成员数值前应用扩展字段优先级，保留扩展本身的物理尺寸解析和未覆盖字段校验。中间实现 SHA-256 854227d3e5db7f457e413a93856cd1b72e9272a224acfe7c30ccb15622e1f858。test_overridden_bad_numeric_header 同测正例与去掉 PAX 后的反例，独立复验见 ../reviews/p04.md。

V3。为缩小与归档审阅需求的差距，新增属性级反向定位及影响成员清单。旧版只能告知字节属于哪个扩展，新版按实际记录边界和来源匹配，识别全局声明被局部遮蔽的情形。record-query.txt 是真实端到端查询，v3-tests.txt 含边界回归和 GNU 长链接检查。另对 KiCad 真实资源归档验证全部 4936 个成员。最终实现 SHA-256 8d53eff8806c1518011008c939320ec81b3dc61ef5c1c72cdcb8c9d3a60b7198。独立复验包含 V3 三个属性查询。
