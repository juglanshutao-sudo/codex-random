# A 独立评审 · 改稿断点

评审者 `/root/review_a`，未参与实现。批次 `20261201-d389ba24`，V1 `11444a2274abc611b71e03772b61dcdacc522e62`。通过 git archive 将固定提交提取到独立临时目录，在对应项目目录运行。环境为 Linux，默认 Python 3.12.14。

预案给定 2160 个配对条件，λ=16 必须同时减少至少 25% 的累计变更且增加不超过 10% 的累计余宽平方。该门槛可以用已冻结的 CSV 重算。对称差的恒等式成立，动态规划的有向无环图允许负的保留断点奖赏。最后一行免费、等宽列、无断字、同词数原位替换和确定性同分处理，均会影响适用范围。

Typst 的 simple 与 optimized 确实分别代表 first-fit 和全段选择。CSS Text 4 将 stable 定义为可编辑文本换行的稳定性机制。项目的全段软代价可能移动改词前的行尾，两种目标有直接区别。没有现场排版器或读者试验可据以推断阅读体验。[Typst 段落文档](https://typst.app/docs/reference/model/par/#parameters-linebreaks) · [CSS Text 4 §5.4](https://www.w3.org/TR/css-text-4/#valdef-text-wrap-style-stable)

```sh
python -m unittest -q
python experiment.py ../p04run
cmp ../p04run/trials.csv evidence/trials.csv
```

4 项测试通过。重跑逐例文件字节相同，主判据为变更减少 54.1496%，累计代价增加 3.0359%。作者披露了总体统计被不同分层权重影响及短词层例外。

A04（敏感性建议）。自由最优有同分时，左前驱优先不一定最接近旧版面。我在项目目录另运行下列循环，使用 1/128 的次级代价。90 词至多有 89 个不同断点位置，总次级贡献小于 1 个整数余宽平方，因而恰好在相同主代价的布局中优先选少变更者。

```python
from random import Random
from experiment import PROFILES
from breakwater import measure, optimize
total_cost = total_churn = 0
for population in PROFILES.values():
    for seed in range(40):
        lengths = Random(seed).choices(population, k=90)
        for width in (32, 48, 64):
            old = optimize(lengths, width)
            for pos in (11, 45, 78):
                for change in (-4, 4):
                    revised = lengths.copy()
                    revised[pos] = max(1, revised[pos] + change)
                    ends = optimize(revised, width, old, 1/128)
                    cost, churn = measure(revised, width, ends, old)
                    total_cost += cost
                    total_churn += churn
print(total_cost, total_churn)
```

2160 例合计 880233 和 9798。等主代价下任意同分规则贡献 444 次额外变更，λ=16 的 4696 次相对更严格的基线仍下降 52.07%。建议负责人 /root/p04 补充这项局限或等价敏感性。原预设 H1 在其声明边界内通过。
