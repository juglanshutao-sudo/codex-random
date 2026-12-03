# P05 · 准备金复核员独立试算 · V1

独立评审者 /root/review_practice；运行于 2026-12-02 UTC。冻结提交 fcc3cf422d56fd98f0cb72ce7657de17eefafacc，树 5dc13aae8ca230261bc4e92c520190141da25942。Linux 6.18.64 x86_64，Python 3.12.14。按 git ls-tree 的 blob SHA-1 逐项匹配工作树后，复制冻结文件到 /tmp/practice-9b-drV3fi，各命令在隔离目录运行。输出由另一次文件打开读取。

## 公开基准

运行 `python -B reserve.py examples/raa.csv --as-of 1990 --tail 1 --out raa90`，再以 1989 和另一输出目录重跑。退出后用标准库重新读 CSV 与 JSON。1990 年最新、最终、未决为 160987.00、213122.23、52135.23，与 R 指南一致。1982 年第 6→7 期的配对底稿保留 15599→15496，增量 −103。1989 截面 9 个已有事故年有次年实绩，8 个能计分，预测 MAE 1754.50，同格持平 MAE 1882.38。1990 摘要 SHA-256 为 `47e7209b317c5d7dc8a674ef6d0399ccffa873fc5c918a7ef70113ce68832fe4`。公开资料展示了逐年复核准备金的需求。[ChainLadder 指南，RAA 表](https://mages.github.io/ChainLadder/articles/ChainLadder.html)

## 截面、冲回与遗漏

以下四行均以 header `origin,1,2,3` 输入。运行 `python -B reserve.py own.csv --as-of 2022 --tail 1.25 --out own`。

```csv
2020,40,48,45
2021,60,84,85
2022,20,36,75
2023,25,,
```

两因子手算为 132/100、45/48。重开 2021 与 2022 事故年下一期预测为 78.75、26.40，误差 −6.25、−9.60；新事故年只显示实际 25。更改 85→685、36→936、75→999，pairs、factors、triangle、reserves 四张 CSV 逐字节相同。删除已知的 48，返回 2，定位 2020 年第 2 期，未创建目录。把 40 与 60 同改成 0，两对合计分母零、分子 132，状态 zero_denominator。源码的 observed_at、fit、score_next 分开取可见部分与真实下一对角线。作者套件 `python -B test_reserve.py` 实跑 7/7 通过。

## 需修订的分位勾稽

文件 tie.csv 仅有表头 `origin,1` 和一行 `2021,0.01`。运行 `python -B reserve.py tie.csv --as-of 2021 --tail 1.5 --out tie-report`，重开 reserves.csv 得 `2021,1,0.01,0.02,0.00,ok`。精确最终额 0.015、精确未决 0.005 各自按最近偶数舍入正确，展示金额相减却为 0.01，表内未决为 0.00。README 提及独立舍入，交接的 CSV 缺少调节解释，复核员不能直接勾稽。建议保留精算口径，给出机器可读调节差或精确金额。复验应让收件人只凭交付底稿解释该分钱，并对总计进行同一核查。另将上述台账仅改远期 75→76 后，六个输出都相同，符合封存预期；摘要增加源文件指纹可让归档人辨别两次入账。
