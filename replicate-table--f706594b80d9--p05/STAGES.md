# 开发与复验记录

## V0 · 校验数据与估计量

目标是确认官方逐人权重可以复现公布的直接估计，并选择一组能够发现错误分母的测试数据。实际从 Census 的 DC 和 WY 人员 ZIP 提取逐人数据，单独读取 2023 用户校验 CSV；用逐列求和的独立探针核对下列对照。在非均匀测试中用 Python Fraction 构造比例，并让同一公式分别使用变化分母与固定分母。

| 域 | 样本人数 | 估计 | 官方 SE | 官方 90% MOE |
|---|---:|---:|---:|---:|
| DC 全部人口 | 6735 | 678972 | 0 | 0 |
| DC 男性 | 3139 | 320816 | 507 | 834 |
| DC 0–4 岁 | 299 | 38438 | 277 | 456 |
| WY 85 岁及以上 | 144 | 10517 | 1026 | 1687 |

`python3 tools/risk_probe.py` 重建四组公布值；变化分母算法的标准误为 43.461349368 个百分点，固定分母得到 40。原始结果还保留舍入前数字。V0 探针使用内存中的两份小样本，尚未提供分组报告、输入检查或可重开的定义。[原始结果](evidence/v0.json)

## V1 · 流式分组和可重放报告

实际交付一遍读取的人员 CSV、gzip、ZIP 工具，包含分组与目标定义、81 套分子和分母、逐组状态、CSV 表和副本明细。官方全州人口的零 SDR 值可在独立探针和副本表核验。正式报告遇到零 SDR 时保留点估计并标记需核实的误差。

在 Python 3.12 下运行 `python3 -B -m unittest discover -s tests -v`，10 项测试通过。DC 成年女性年龄组、WY 85 岁及以上人群两例从命令行实际保存并重放，测试比较每例四份输出文件的内容。另直接对官方未裁列 `csv_pdc.zip` 执行下列流程。其 CSV 与离线样本逐字节一致，SHA-256 为 `5ffdc88234104038e6155fa7a265975cad28a37f36ca4bb2e11cabd3ce966794`。

```bash
python3 replicate_table.py csv_pdc.zip --definition examples/dc_women_by_age.json > dc-untrimmed.csv
cmp dc-untrimmed.csv examples/dc_result/table.csv
```

当前边界：工具实现单一 ACS 年度的人员频数和组内百分比；零 SDR 或零估计需要核对控制项或应用其他方差方法。未对所有可能的数据发行变体进行验证。[测试原始输出](evidence/v1-tests.txt) · [DC 输出](examples/dc_result/table.csv) · [WY 输出](examples/wy_result/table.csv)
