# P07 独立终验

评审人 `/root`，版本 `d36d2de4`，Python 3.12。原始光学零值及其器号/行号在重开后的 ZIP 保留，记录精确呈现 0 mm、覆盖 2/2，按样例规格只产生一条 LIMIT。原 CSV 字节相同。另检查缺测示例和机械搭接最小值的来源。 在已声明的输入和验收范围内通过。

[原始输出](final.txt) · [原问题](review.md)。

## V4 导出复核

在 `8f2491b1` 的负搭接样例归档中，重新用 Decimal 读取 points.csv 和 sample_minima.csv，两个字段都给出 −0.794，与 report.json 一致。[独立反例与复验](../external/final.md)。
