# P05 · 最终独立复验

独立复验 /root/review_practice，2026-12-03 UTC。最终提交 `9d6872e59f53c6e50d7563939e4ab05898e9f5e5`，Git 树 `95fc07b5c9ea65a8b6cccd868961ba64a3d2c440`。Linux 6.18.64 x86_64，Python 3.12.14。将逐文件核对过 Git blob 的版本复制到独立临时目录；通过 CLI 运行，再用 Python 标准库重新打开交付物。本文命令从项目目录运行。

## 分钱勾稽与归档识别

沿用首轮那份仅含表头 `origin,1` 和 `2021,0.01` 的 tie.csv。运行 `python -B reserve.py tie.csv --as-of 2021 --tail 1.5 --out orig05`。重开 reserves.csv，latest=0.01、ultimate=0.02、outstanding=0.00；新增 ultimate_exact=3/200、outstanding_exact=1/200、display_adjustment=0.01。收件人可算出 0.02−0.01−0.00=0.01，再用两个精确分数核对实际未决。给同一表另加 2020 年的 0.01，组合精确最终/未决为 3/100、1/100；逐行展示总额到组合需分别调节 −0.01、+0.01，summary.json 的两个字段正确。另取初评 s05 台账，仅把 2022 事故年第 3 期远期实绩 75 改成 76，再按 2022 截面、尾因子 1.25 跑两次：5 份计算 CSV 全部字节一致，源文件 SHA-256 却已区分两次入账。原分钱与指纹问题均通过复验。

## 滚动回测

```sh
python -B reserve.py examples/raa.csv --backtest-from 1981 --as-of 1989 --tail 1 --out roll05
python -B reserve.py examples/raa.csv --as-of 1990 --tail 1 --out canon05
python -B test_reserve.py
```

独立读取 RAA 的原始矩阵，仅用 Python Fraction 做配对求和。针对每个估值年 y 和下期发展年龄 d，取所有满足“对中第二格日历年≤y”的事故年，令最新额乘以配对列和之比，再减隐藏的实绩。以 (估值年, 事故年) 匹配 vintage_holdouts.csv。45 格已有实绩，36 格可预测，36 个精确有符号误差和 36 个持平基线误差逐个吻合。九年合并独立得到 MAE 1988.030363、基线 MAE 3429.972222、平均带符号误差 −478.820685；摘要为 1988.03、3429.97、−478.82，覆盖率 80.00%。1990 年常规工作流复现最新 160987.00、最终 213122.23、未决 52135.23。1990 摘要 SHA-256 为 `c24546e0dbe9a7fb5373e5e03c03c0522fe95c64518a5f380872a7ac0791ed03`。作者套件 11/11 通过。

结论：初评项关闭。滚动指标以有实绩且可估的观测格为分母，报告另给覆盖率；手算复核与这一口径吻合。
