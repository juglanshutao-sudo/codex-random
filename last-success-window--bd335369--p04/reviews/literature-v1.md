# P04 独立评审 · 问题与已有工作

评审人 /root/research_literature；批次 20261202-bd335369。评审冻结提交 `d48e44cf2d92abd3c45cb44c0be852e6b7fa931c`。从子树用 `git archive` 提取到独立 /tmp 快照并执行。两项预注册假设均获支持。摘要首句的比较对象需要明确。

## 已有工作

Bruss（2000）的赔率后缀用于已知成功概率的独立指标。这里用其规则选后缀，随后按真实马尔可夫链对它计分，符合“错用独立规则会损失多少”的问题。Hsiau 与 Yang（2002）已研究马尔可夫依赖试验的末次成功，出版摘要明确说明完整刻画了齐次情形。本文在已知平稳 p、ρ 上给出有限网格、期别动作差值、最优单后缀比较和可复算路径。核对前者的论文信息及后者出版摘要，未从摘要推断其正文的具体策略公式。[Bruss 原文](https://doi.org/10.1214/aop/1019160340) · [Hsiau 与 Yang 出版摘要](https://www.cambridge.org/core/journals/journal-of-applied-probability/article/abs/selecting-the-last-success-in-markovdependent-trials/09D192C389B4BA5D4E2CA678E11B31CC)

## 复跑与比较对象

分别运行 `python -B last_success.py 12 3/10 0`、`python -B last_success.py 12 3/10 3/5` 和 `python -B last_success.py 12 3/10 3/10 000000000011`。在 ρ=0 时最优和赔率规则均为 44.100%；在 ρ=0.6 时最优 30.000%、赔率规则 17.136%；在 ρ=0.3 时最优见 1 停于第 10、12 期，胜率 30.723%，最好单后缀 30.429%。路径 000000000011 的质量为正，最优停在 12 获胜，赔率规则停在 11 落败。`python -B reproduce.py --check` 核对 160 个合法格及 133,568 条路径。项目以表和路径回放呈现结果。

首页开头将“相关从 0 改到 0.6”和“少赢 12.864 个百分点”写在同一句。**12.864 是同在 ρ=0.6 时两种策略的差距**。固定赔率策略跨两个相关值的胜率减少 44.100−17.136=26.964 个百分点。建议首句明确分子和基准，正文 DEMO 表中的数字可保持。ρ=0.3 时所有后缀的劣势是 0.294 点，不应与上例 12.864 点合并为一种结构损失。

## 适用范围的独立反例

输入 p、ρ 足以确定结果依赖“齐次一阶二态马尔可夫链、从平稳边际开始”这一前提。取三期，均匀选择 000、011、101、110。每期边际 1/2、两个相邻对的 11 概率都为 1/4，故两处相邻相关均为 0。观察前两位为 11 即停在 2，否则等到 3 见 1 才停。它赢所有非零路径，达到 3/4。把同一策略应用于 8 条等可能的独立路径，则只赢 1/2，恰为 iid 最优值。独立运行的复核：

```sh
python - <<'PY2'
from itertools import product
from fractions import Fraction
parity = ["000","011","101","110"]
iid = ["".join(p) for p in product("01", repeat=3)]
for paths in (parity, iid):
    def win(x):
        t = 1 if x[:2] == "11" else 2 if x[2] == "1" else -1
        return t >= 0 and t == x.rfind("1")
    print([Fraction(sum(x[i:i+2] == "11" for x in paths),len(paths)) for i in (0,1)],
          Fraction(sum(map(win,paths)),len(paths)))
PY2
```

这说明从时间序列只估出边际及相邻相关，尚不足以应用本文给出的最优胜率。数学模型章节列明的马尔可夫假设宜在首段同时给读者。
