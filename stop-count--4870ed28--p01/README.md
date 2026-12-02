# 停表计数 · Stop Count

重复一项成功率为 p 的独立试验，遇到第三次成功就停。成功率刚好为 1/2 时，第三次成功平均发生在第六次试验，但终止比例 3/T 的期望为 0.57944。这个实验让调查设计者改变门槛和预算，逐状态核对估计偏差、区间覆盖及平均成本。

## 五分钟复现

在本目录运行。核心和测试只用 Python 标准库，已验证 Python 3.12.14。

```sh
python run.py case capped --r 1 --cap 2 --p .5 --states
python run.py case inverse --r 3 --p .5 --limit 600
python run.py case fixed --cap 12 --p .5
python run.py study --out reproduced
python -m unittest discover -s tests -v
```

第一条输出 [三种终止状态的 JSON](data/example.json)。依次读 mass、proportion、conditional，再看各区间的两个端点和 covers。第二条允许更改截断点以检查遗漏尾部。study 在目标目录写 summary.csv 和 states.csv.gz，同名文件会被替换。[预置汇总](data/summary.csv) · [压缩的逐状态原始表](data/states.csv.gz) · [实验分析及三个参照](docs/analysis.md) · [迭代记录](docs/iterations.md)

![3 次成功或 12 次试验下的区间覆盖与均方误差。六个点位各自计算，不在它们之间插值。](docs/coverage-risk.png)

## 终止和读表约定

| design | 停止时刻 | 成本 |
|---|---|---|
| fixed | 始终做 C 次 | C |
| inverse | 第 r 次成功恰好出现 | 平均 r/p，p 必须大于零 |
| capped | 第 r 次成功和第 C 次试验中较早者 | 平均成本在表中单列 |

状态 hit 包含第 C 次恰好达到 r 的情形。cap 是 C 次后仍未达到 r。固定次数始终标 fixed。固定预算对照使用相同的最多试验次数。选择 capped 往往减少平均观测次数。

* t、k 分别是累计试验数与成功数。mass 为给定 p 下的终止概率。cap_mass 为预算到达仍未命中门槛的总概率。
* proportion 是 k/t。conditional 是给定终止状态时首试成功的条件概率。bias 是相对真值 p 的有符号偏差；mse 是均方误差。
* stop 表示反演实际停止分布的等尾区间，fixed_cp 表示把 t 视作固定时的 Clopper–Pearson 区间。wald 为截在 [0,1] 的常规 Wald 区间。cover 为包含 p 的无条件概率，length 为期望区间长。
* inverse 表只展开至 L=limit；真实偏差、MSE、覆盖、长度在相应汇总值与「汇总值加 tail_mass」之间（另有浮点误差）。mean_trials 用解析值。有限预算输出列出全部可能终点。
* case 支持固定或封顶 C 为 1 至 512、封顶门槛 1 至 C；纯逆门槛 1 至 64 且 r≤L≤4000。置信度范围为 .001 至 .999。若尾质量很大，该次纯逆结果只提供宽的误差界。

实验只描述固定 p、相互独立且每次观测都完整的伯努利序列。固定人群无放回、时变成功率、多个自适应中期决策会改变终止状态概率。

插图可由 `python docs/plot_results.py` 从已提交的 CSV 重绘，验证版本 matplotlib 3.10.8。实验计算与测试均可离线运行。
