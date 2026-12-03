# P01 · V3 最终独立复现

**通过。** 审查者 `/root/review_reproduce`（复现与反例席），批次 20261202-b9067e688427，冻结提交 `5b1e8d23844f4a801f2f0af7ba7e41426b1a03f2`。在 /tmp 中使用冻结件的新副本，Python 3.12.14、Matplotlib 3.10.8。未改产品。

运行 `python3 pilot.py`、`python3 check_cli.py`、`python3 check_limit.py`、`python3 verify_moves.py`、`python3 experiment.py reproduced` 和 `python3 figure.py reproduced/histogram.csv reproduced/comparison.png`。压缩普查、分层汇总、直方数据、抽样记录和图像与归档逐字节一致；普查和换位检验的合并 stdout 与 `evidence/v3/replay.txt` 全等。18 阶控制、CLI 异常回放、两个公开的 `--hits --json` 示例分别与 V3 证据逐字节相等。

重放本席 [V1 独立脚本](reproduction-check.py)，子集变换核对全部 66,066 张表，小阶固定边际最早分歧仍为 (3,4)。五阶局部拥堵零解和十八阶两个独立禁格 5,711,921,639,424,000 解均通过。修订的检测器可识别总数恰好抵消的二阶系数错误；原程序实际核对小阶 9,264 次定向换位。

[本轮独立脚本](reproduction-final-check.py) 从项目根目录以 `python3 /path/to/P01/reproduction-final-check.py` 运行。对新的七阶棋盘直接枚举全部 5,040 个排列，逐一比对三种换位前后的完整违约频数、共享背景及新增/失去的具体排班。同行换位增 203、失 195，净 +8；同列增 203、失 212，净 −9；异行异列的两格共同出现于 50 种背景排班，增 153、失 206，净 −53。对应 V3 演示结果可复现，其中五阶瓶颈最低一次违约，频数为 36。

本席 V1 未留阻断项。所有量化结论均在文章所述范围内获得支持，合法解数穷尽至四阶，换位穷尽至三阶，更大阶有样本与闭式控制。没有由有限实验证明任意规模的运行耗时上界。
