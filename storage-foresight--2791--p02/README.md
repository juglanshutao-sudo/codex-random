# 库容的代价

一个可复算的单库小水电调度实验。输入逐日来水、用水需求和季节先验，重放三种放水选择，查看哪一天开始缺水、哪一格水溢流、总发电量改变多少。结果为离散合成模拟，面向水资源建模者。

[预报消融、训练留出与视距实验](docs/controlled-study.md) · [原始配对实验与反例](docs/results.md) · [查看三项一手参照与研究设计](docs/design.md) · [查看逐日水账](evidence/results/ledger.csv)

## 先重放一次

在项目目录中运行，输出指向新目录或空目录。模拟和验证只用 Python 标准库。验证环境为 CPython 3.12.14，绘图可选依赖为 matplotlib 3.10.8。

```bash
python study.py --output my-run --sweep
python study.py --input data/fork.csv --capacity 3 --initial 3 --target 1 --turbine 2 --reserve 2 --output my-fork
python -m unittest discover -s tests -v
python audit.py
python research.py v2 --output my-v2
python research.py v3 --output my-v3
```

先打开 `my-fork/ledger.csv`，比较两条轨迹第一天的 `turbine_units`。预知策略在干分支留下全部水，湿分支则提前过机 2 格。两种因果策略在同一天拥有相同信息，两分支的首步各自相同。再看 `my-run/summary.csv` 中 `false-alarm/0` 的 `shortage_m3` 和 `energy_mwh`，能读到多发电和次日取水的代价。

## 模型与信息集

每格 10,000 m³，每期 24 h。模型先合并期初库容和当天已实现来水，按合同需求优先取水。过机量受剩水和每日机组上限约束，余水超过库容的部分记为弃水。每日水账满足期初库容 + 入流 = 供水 + 过机 + 弃水 + 期末库容。缺水是需求减去实际供水。取水、过机和弃水流向三个不同的出口。每天可以同时进水和放水，库容上限约束每日结束时刻。

水的密度 1,000 kg/m³，重力加速度 9.81 m/s²，净水头 30 m，效率 0.85。每格电量为 ρgHηV / (3.6×10⁹ J/MWh) = 0.694875 MWh。默认每天最多过机 3 格，对应约 86.86 kW 的日均功率。分数以 MWh 等价值表示，每缺水一格扣 3，每弃一格扣 0.25，期末低于目标的每格扣 0.5。权重是实验偏好。

| 策略 | 决策时持有的信息 | 释放规则 |
|---|---|---|
| oracle 预知 | 全期实际来水、合同需求 | 后向动态规划枚举整数库容与可行放水，含期末罚分。并列最优取较小放水量 |
| rolling 滚动 | 当天实况、已公布的季节来水先验与合同需求 | 预测未来 H−1 日，重算 H 日最优，只执行首日。未来第 k 天预测为该日先验 + 当天实况偏差/(k+1) 向零取整 + 偏置，下界为 0 |
| reserve 储备 | 当前可用水及库容 | 优先取水后，只释放超过固定储备量的部分，受机组上限约束 |

滚动窗口末采用相同期末目标作近似延续价值，临近整场终点自动缩短窗口。真实整场结算对三者均只收取一次最终罚分。所有策略使用同一真实来水回放。默认库容 8 格、初库 4 格、机组 3 格/日、终点目标 3 格、储备 4 格、窗口 4 天、偏置 0 格。储备量是固定规则参数，没有针对三组样本校准。每个完整 T 日预知求解约需 O(T·(C+1)·(K+1)) 操作，滚动上界另乘窗口长度 H，适合小型整数格点案例。

## 替换输入与复核

自定义 CSV 参照 [两日样例](data/fork.csv)。`scenario` 为非空标识，同一情景的 `day` 从 1 连续编号。`inflow_units` 为实况，`prior_units` 为决策前公开的季节先验，`demand_units` 为合同需求，均填非负整数格数。将已实现未来实况复制进先验会改变实验的信息条件。运行 `python study.py --help` 查看覆盖参数。零库容、零过机能力、一天轨迹均有效。CSV 结果始终按情景、策略及日序存放。

- `ledger.csv` 包含期初/期末、入流、合同与实供、缺水、过机、弃水和当日收益。`forecast_next_units` 是当天签发的次日预测，空格表示没有签发。每日收益按整数微 MWh 等价值记录，便于逐项复核。
- `summary.csv` 给出原始物理总量、期末成本、最终得分及次日预测平均绝对误差。`sensitivity.csv` 由 `--sweep` 生成，在相同实况下分别改变滚动偏置（−2、0、+2 及用户设定）与固定储备（0、指定值、满库）。
- [合成输入](data/seasons.csv) 由 `python data/make_seasons.py` 原样写到标准输出。每种形态均用相同的 8 个固定种子，产生 −1、0、+1 格的逐日扰动。全场取水需求和先验均随已知 12 日周期重复两次。
- `python plot_results.py evidence/results/summary.csv my-figure.png` 重绘默认 24 场研究图。制图依赖可从 `requirements-plot.txt` 安装。图中细线是固定样本极值范围。
- [阶段与验证记录](docs/iterations.md) 包括 V0 穷举与 V1 产物。负责人为 `/root/p02`，项目号为 `20261201-2791e7e3-P02`。

[独立审查、冻结源码与最终复验](reviews/README.md)
