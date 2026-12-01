# TariffFold

分时费率怎样分摊跨越换价和夏令时的电表读数？TariffFold 按真实经过的秒数切分**单表购电量**，输出可逐段复算的 JSON 台账。样例使用自拟的伦敦教学费率，所有金额仅含能源费。用户可编写自己的工作日、周末价表。

## 运行

需要 Python 3.10+ 与当前系统的 IANA 时区库。也支持已安装的 Python `tzdata` 数据包。运行和测试均离线，标准库即可。

```sh
python3 tariff_fold.py examples/tariff.json examples/fold.csv --output fold-ledger.json
python3 tariff_fold.py examples/tariff.json examples/march.csv
python3 -B -m unittest -v
```

秋季示例在英国本地时间 01:00 BST 起、02:00 GMT 止，实际用时两小时。01:15–01:45 出现两次，在这两个窗口共分摊 1 kWh，单价 £0.50，另外 1 kWh 按 £0.20 计算，合计 £0.70。[完整秋季台账](evidence/fold.json) · [春季台账](evidence/march.json)

## 文件约定

- CSV 表头为 `interval_start,interval_end,consumption`。起止使用带 `Z` 或 `±HH:MM` 的 ISO 日期和时间，支持秒和整分钟；`consumption` 为该半开区间内实际累计的 kWh。单文件限同一电表。允许乱序、零电量、非连续区间，重叠会报出行号。
- JSON 的 `zone` 是计划采用的 IANA 地区时区，`currency` 是三字母货币代码。各费率的单位为该货币/kWh，使用十进制字符串，可以为负。工作日为当地周一至周五。每类日从 00:00 起，后续按递增 HH:MM 生效，延续到下一边界或午夜。跨午夜价段在下一类日的 00:00 指明。完整范例见 [费率模型](examples/tariff.json)。
- 区间内假定功率不变，每段按“输入 kWh × 该段实际秒数 ÷ 整行实际秒数”计电量。样例和实现均在分摊前后保留精度。JSON 金额、单价和电量用整数或分数字符串，如 `7/10`。用 Python `fractions.Fraction` 可精确重加。每行对账后输出整表合计。
- 台账的 `csv_line` 对应来源行，`utc_start/end` 可核实时长。当地结束时间按独立转换显示，在回拨边界可能早于当地起点。`start_fold` 取 1 表示重复钟点的第二次出现。`--output` 在验证完成后替换输出，默认写标准输出。
- 包含每周重复的能源收费；节假日、季节表、固定费、阶梯、需量费、税款及供应商特定舍入应另行建模。给出的读数不能描述区间内真实负荷曲线。

## 需求与参照

面向复核导出读数的电能分析者。公开计量接口展示了春季跳钟时一条名义「半小时」记录跨越 90 个墙钟分钟，供应商还描述了账单专用取整。将行首当地时间直接乘单价的工作表在跨价段时可能误分。本项目用行号、实际秒数、双时间轴和精确金额替代人工拆行。可观察验收是复算每段并还原输入 kWh、正确识别跳过或重复的当地费率窗口；并未进行用户访谈。

| 2026-12-01 查看的来源 | 直接观察与采用范围 |
|---|---|
| [Octopus / Kraken GB 接口指南](https://developer.oegb-kraken.energy/guides/rest/api-endpoints/) | 消费接口将三笔区间读数和混合偏移公开作示例。`examples/march.csv` 仅转录这三条数据事实，保留原值、分辨率与偏移；费率独立自拟。没有接入客户账户。 |
| [OpenEI Utility Rate Database API v8](https://openei.org/services/doc/rest/util_rates/?version=8) | 费率结构与工作日、周末时段表相互引用。此处采用同一分离方式，粒度是分钟；模型只覆盖重复周表。 |
| [Python zoneinfo](https://docs.python.org/3/library/zoneinfo.html) | 官方文档演示同一当地钟点在回拨前后的两个偏移，以及 UTC 转换时自动设置 fold。台账按系统 IANA 数据投影和记录两者。 |

本目录实现、测试和教学费率由 `/root/p08` 编写，未复制第三方项目源码。上述参考的文档与数据源保留原权利。构建工具为 Python 标准库、Git 和命令行。关键难点是跨价区间的精确分数分摊，以及当地时间断层内的费率选择。V0 原始探针在 [evidence/v0_probe.py](evidence/v0_probe.py)。

## 读数能确定多大的金额区间？

`reading_audit` 将每条原始读数、电量对账、等功率估算和上下限放在一起。假设功率非负且没有指定峰值，在已出现费率中将整行用电集中在最低价段或最高价段，即得到该行的两个极端金额。这是输入约束给出的范围。相邻两条读数各自约束自己的电量，整表上下限分别加总即可。秋季样例的 2 kWh 可以产生 £0.40–£1.00 的能源费，等功率估算为 £0.70。春季样例三行都只落入单价 £0.20 的实际价段，因此上下限都等于 £0.041。

`unmetered_gaps` 列出相邻读数之间缺失的 UTC 区间和真实秒数。文件首尾之外的覆盖期未知。合计和费用范围只覆盖有读数的时段，对缺测区间不插值。如果要复现历史时区细节，使用相同的 IANA 数据版本。本次验证环境为 Linux、Python 3.12.14、系统 tzdata 2026c。

[版本证据与复现](evidence/iterations.md) · [独立审查记录](../_lab/batches/20261201-5abd1a/reviews/p08-product.md) · [项目登记](project.json)
