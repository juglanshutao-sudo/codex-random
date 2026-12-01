# TariffFold 迭代记录

| 阶段与目标 | 实际变化和可执行证据 | 结果及下一风险 |
|---|---|---|
| V0 可行性，回拨会否丢失第二段同名时钟 | `python3 evidence/v0_probe.py` 枚举 UTC 分钟再转换，在伦敦三月和十月的时钟变化处统计 01:15–01:45 的两种 fold。见 [原始结果](v0.txt)。 | 春季 0+0 分钟，秋季 30+30 分钟。待处理真实 CSV 与非整分端点。 |
| V1 `ec86653`，完成可独立使用的命令 | 引入费率 JSON、区间 CSV、按每个实际民用分钟分界点扫描、按价段合并及精确分数台账。用 Python unittest 回归和两条 CLI 运行保存结果。 | 公开三行三月样例总额 41/1000 GBP，秋季一行六段合计 7/10 GBP。独立逐秒对照 Lord Howe 两次半小时调钟也相符。审查发现 1883 年芝加哥折叠结束时刻没有按秒拆开。 |
| V2 `c927e02`，校正历史秒级 fold | 当一个民用分钟区间的两端 offset 或 fold 相异时，二分查找首个改变的实际秒。新增芝加哥历史回归。结果见 [6 项测试](v2-tests.txt)。 | 原记录报告 fold 1 达 60 秒，修正为 24 秒 fold 1 和 36 秒 fold 0。此前总费用正确，审计状态现可逐段匹配。余下问题为用户无法从等功率估算看出读数的价格不确定性。 |
| V3，说明缺测及未知负荷形状对金额的影响 | 逐行记录最低/最高可行金额、分摊量与原始量，分别汇总。列出内部无读数时间段，不假设缺测为零功率。输出 schema 升至 2。新增负电价、跨 DST 缺口和不跨价段的取值范围验证。见 [8 项测试](v3-tests.txt) 和当前 [秋季结果](fold.json)。 | 秋季样例的上下界为 2/5 和 1 GBP，以均匀假设取 7/10 GBP。三月读数的界限退化至单一值。试验重复依赖一致的时区库。 |

开发环境为 Linux、Python 3.12.14、tzdata 2026c。V3 核心源码 SHA-256 为 `b9aec9102145df4a6790b42e1093e16a2f32ba691281af8483e4f759fc4c8e75`。复现时可使用以下命令逐字节核对导出的 JSON。

```sh
python3 evidence/v0_probe.py
python3 -B -m unittest -v
python3 tariff_fold.py examples/tariff.json examples/fold.csv | cmp - evidence/fold.json
python3 tariff_fold.py examples/tariff.json examples/march.csv | cmp - evidence/march.json
```

独立评审者为 `/root/p09`，他使用第二套逐秒对照并检查失败后原始成品是否保存。[独立复验与问题闭环](../../_lab/batches/20261201-5abd1a/reviews/p08-product.md)
