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

## V2 · 修复独立评审 P05-1

评审用手工编辑的权重 `1_0` 得到了有效的 10 人估计。重现后为完整权重、副本权重及参与谓词的问卷编码加入逐字段十进制校验。单元格可有外侧空白和一个可选正负号，其余字符必须为 ASCII 数字；空白问卷编码沿用缺失值规则。非法值在产生输出之前终止，给出 CSV 行号和列名。负副本权重仍参与计算。

运行 `python3 -B -m unittest discover -s tests -v`。修复前新增错误输入测试的 7 个子例失败；修复后 12 个测试通过，覆盖下划线、全角数字、小数、指数、空权重、前导零、正负号及空问卷编码，两套 V1 示例逐字节重放。[独立评审](reviews/product.md) · [V2 运行记录](evidence/v2-tests.txt)

## V3 · 重叠人群间的占比差

地方分析中，一个年龄组与总体共享样本。新增可重叠的 `domains` 与可重开的、带方向的 `contrasts` 定义，逐副本重算两侧百分比后求差，输出各侧百分比、差值、SE、MOE、异常原因及完整副本审计表。原有互斥分组和两个 V1 结果包均通过逐字节重放。

DC 25–44 岁组相对成年总体的女性占比差为 −0.9599969504 个百分点，配对 SE 为 0.1732530313，90% MOE 为 0.2850012365。按两侧独立计算会得到 SE 0.1894753073。另在部分重叠的 25–44 岁域和 35–64 岁域上得到差 1.6338604134、配对 SE 0.2026964233、独立近似 SE 0.2361229321。独立脚本在真实人员记录上逐列求和，以有理数计算两侧方差与协方差，使用 `var(A−B)=var(A)+var(B)−2cov(A,B)`，并核对导出 CSV 的差、SE 与 MOE，绝对容差 1e-12。

```bash
python3 replicate_table.py examples/data/dc_person.csv.gz --definition examples/dc_contrasts.json --report contrasts
python3 tools/contrast_probe.py
python3 -B -m unittest discover -s tests -v
```

17 项自动测试通过。新定义解析、反转方向、同域比较、不同域点差为零但方差为正、空总体、零副本分母、目标人数为零、配对明细和原 CLI 重放均已覆盖。方法限于同一年度、同一调查文件的占比差，跨调查或跨年度的数据不能直接按副本号配对。[结果包](examples/dc_contrast_result/contrasts.csv) · [有理数核验记录](evidence/v3-covariance.json) · [测试原始记录](evidence/v3-tests.txt)
