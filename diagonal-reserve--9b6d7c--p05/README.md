# 赔款发展三角回测台 · Diagonal Reserve

给准备金复核员的年度累计赔款工作底稿。指定评估年，重算各事故年的未决发展，查每个发展因子的贡献行，再打开下一条日历对角线核对预测。输入、计算和输出均可离线重开。

## 五分钟复核 RAA

在本目录使用 Python 3.10 或以上版本，无第三方依赖。以下命令使用两个全新的输出目录；再次试算请取新名称。

```sh
python reserve.py examples/raa.csv --as-of 1990 --tail 1 --out run-1990
python reserve.py examples/raa.csv --as-of 1989 --tail 1 --out run-1989
cat run-1990/summary.json
cat run-1989/holdout.csv
python test_reserve.py
```

|评估年|最新累计|最终累计|未决发展|次年检验|
|---|---:|---:|---:|---|
|1990|160987.00|213122.23|52135.23|输入止于 1990，1991 年各预测格暂无实际额|
|1989|143693.00|证据不足|证据不足|9 个已有事故年有次年实际，8 个可计分；链梯 MAE 1754.50，同格持平基线 1882.38|

打开 [1989 明细](evidence/raa-1989/holdout.csv) 找到 1985 年。其 1989 年末金额为 25955，第 5→6 期因子只用当时已知的 4 对。次年预测 29913.19，实际 26180.00，高估 3733.19；持平基线仅低估 225.00。1981 年缺少预测所需的第 9→10 期配对，1990 年则是尚未进入截面的新事故年。两行均保留实绩与状态。

在 [1990 因子](evidence/raa-1990/factors.csv) 中，第 1→2 期的分子为 65473、分母为 21829。沿 [配对底稿](evidence/raa-1990/pairs.csv) 可找到参与的 9 个事故年。第 6→7 期的 1982 行从 15599 降至 15496，冲回 -103 完整计入。完整表和逐事故年结果在 [1990 输出](evidence/raa-1990/)。

## 连续估值年的次年回测

```sh
python -B reserve.py examples/raa.csv --backtest-from 1981 --as-of 1989 --tail 1 --out rolling-raa
cat rolling-raa/vintages.csv
python -B research/check_vintages.py rolling-raa
```

每一行都是一次独立的年末复核。这段窗口包含 9 个估值年，对应 1982–1990 年的实绩。1981 年还没有发展配对，1 个有实绩的已有事故年中可以预测 0 个，覆盖率为 0%，误差留空。1989 年可以预测 8/9。九个截面合计 45 个有实绩的已有事故年格，其中 36 个可打分，覆盖率 80%。另有 9 个新事故年，分别单列。[按估值年查看](evidence/raa-rolling/vintages.csv)

1989 截面的平均带符号误差为 +912.66，九个截面合并后为 −478.82。正数代表高估。36 格的链梯 MAE 为 1988.03，同格持平 MAE 为 3429.97。合并时每个可计分单元占一票，保留原始精度。这个对比描述 RAA 样本中已能估计的格子，9 个缺配对的老事故年没有误差观测。[组合汇总](evidence/raa-rolling/summary.json)

在 vintage_holdouts.csv 按 as_of 和 origin 找预测，error_exact 给出精确的带符号误差。在 vintage_factors.csv 按同一 as_of 和对应的 from_age 查分子、分母和配对数。若要逐行复核任一截面的原始贡献，单独以该年的 `--as-of` 运行，打开 pairs.csv。[逐格回测](evidence/raa-rolling/vintage_holdouts.csv) · [逐年因子](evidence/raa-rolling/vintage_factors.csv)

起止评估年均包含在内。existing_due 统计尚有下一发展期的已有事故年，existing_with_actual 统计其中次年有实绩的数量。覆盖率为 scored / existing_with_actual；分母为零时留空。missing_actual 和 unestimable_with_actual 分开计数。窗口如含未来尚无实绩的年份，该年保留预测与缺报状态。下一年进入训练时，各到期格必须已补齐。每条误差衡量一个发展期，尾因子只影响最终值。

## 交接时核对金额和源表

摘要的 source_sha256 为原始 CSV 字节指纹，换行或未来区数据的变化也会改变它。reserves.csv 的 ultimate_exact、outstanding_exact 以整数或分数记录未舍入值。逐行以及 summary.json 的 totals 均满足下式，所有项使用展示金额。

```text
ultimate = latest + outstanding + display_adjustment
组合展示额 = 对应列所有行展示额之和 + 对应的 row_sum_adjustment
```

例如两行各 0.01，尾因子为 1.5。每行最终精确值 3/200、未决 1/200，展示值为 0.02、0.00，display_adjustment 为 +0.01。两行最终展示额合计 0.04，组合按精确额计算为 0.03，因此 ultimate_row_sum_adjustment 为 −0.01。未决展示额合计 0.00，组合为 0.01，调整为 +0.01。可重跑 `python -B reserve.py examples/rounding.csv --as-of 2021 --tail 1.5 --out rounding-demo`。[逐行](evidence/rounding-2021/reserves.csv) · [组合](evidence/rounding-2021/summary.json)

## 导入自己的台账

表头为 `origin,1,2,...`，每行一项四位事故年、每列一个年度发展期，从 1 开始连续编号。每格填同一口径、同一单位的非负累计金额，最多两位小数，不含千分位或货币符号。同一事故年的负增量可录入。例表的原始单位延用 RAA 数据。空白不同于数字 0。

```csv
origin,1,2,3
2022,100,140,130
2023,50,75,
2024,30,,
```

将上表存为 `my-triangle.csv`，运行 `python reserve.py my-triangle.csv --as-of 2024 --tail 1.02 --out my-report`。2024 年最新额合计 235。第 1→2 期为 215/150，第 2→3 期为 130/140。最新一行从 30 经两个因子推到约 39.93，再乘尾因子得到 40.73。

某格日历年等于事故年加发展期再减一。到评估年已经到期的格必须连续填齐；缺报会给出事故年与期号，修正后可重跑。截面外可以携带之后收集的实绩，正好下一年才用于回测；更远年份不参与此轮评估。事故年可不连续，缺少的整行不会自动补出。评估日早于首个事故年、无效金额、重复事故年、表头断期或非正尾因子均拒绝。数据应属于可共享发展模式的同一业务组。输出父目录须存在。

## 读报告

|文件|口径|
|---|---|
|pairs.csv|每个相邻期、同一事故年的两笔累计及差额，附两个日历年。|
|factors.csv|成对期末金额合计 / 成对期初金额合计；保留样本数及分子分母。样本不足为 no_pairs，分母之和为零为 zero_denominator。|
|triangle.csv|每一个评估日已进入的事故年与发展期一行。observed 和 projected 标明实绩与推算；无法继续推算时留空并附首个失败环节。|
|reserves.csv|从最新额逐期乘因子，再乘显式尾因子得 ultimate。outstanding 等于 ultimate 减 latest。尾因子仅作用一次，不用于下一年实绩检验。|
|holdout.csv|仅下一日历年，可与训练表相同的输入中读取封存实绩。误差为预测减实际；baseline 指最新累计。scored、new_origin、missing_actual 或因子诊断指明是否纳入平均绝对误差。|
|summary.json|总计与可估数。只有全部已进入事故年均可估时才发布组合最终额及差额。existing_with_actual 为有实绩的已有事故年数；两个 MAE 都使用同一组 scored 单元。|

金额显示为两位小数、因子为十位，内部使用精确有理数，逐行金额及总额在展示时各自取最近偶数舍入。累计实付口径得到预计未付赔款，累计已发生口径得到后续发展。此处提供年度确定性链梯、给定尾因子和回测，没有随机区间、通胀调整或自动尾部外推。输入只有一期时，最终值即最新额乘尾因子。

[来源、验收与独立 V0](RESEARCH.md) · [迭代记录](HISTORY.md) · [独立长表运算结果](evidence/v0-result.json) · [独立初评](reviews/practice-v1.md) · [V3 命令行验收](evidence/v3-tests.txt) · [滚动长表复核](evidence/v3-raw-check.json)
