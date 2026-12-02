# Stopping Ledger · 随停置信带

连续查看同一枚公平硬币从第 10 至第 100 次的结果时，95% Clopper–Pearson 区间至少一次漏掉真实概率的机会为 **20.8268%**。同一路径上的 Jeffreys 混合置信序列为 **1.9702%**。代价体现在第 100 次观测的平均宽度上，两者分别为 **0.2024、0.3219**。这些数字来自有限状态计算，每条路径都在其概率权重下计入。[实验报告](REPORT.md) · [登记设计与文献](DESIGN.md)

Run from this directory with Python 3.10+ and its standard library.

```sh
python3 stopping.py --help
python3 stopping.py replay --file evidence/path.txt --first 10 --every 1 --benchmark .5
python3 stopping.py risk --p .5 --first 10 --every 10 --horizon 100
python3 stopping.py risk --p .01 --first 10 --every 1 --horizon 100 --detail
python3 experiment.py --out reproduced
python3 oracle.py > reproduced/oracle.csv
python3 probe.py
python3 -m unittest -v
```

For a six-draw stream use `replay --bits 101101 --first 1`. A scheduled terminal look always occurs even when the spacing misses it. Supply `--confidence .99` for 99% intervals. The fixed prior is Beta(½,½). Input probabilities are binary64, with exact-comparison fallback using their shortest round-trip decimal forms. Horizons are 1–500 and confidence levels are .5–.999999999. A replay reads a text file or inline data, ignores whitespace, and accepts only zeros and ones. All CSV goes to standard output. Redirect it to retain an analysis.

**Reading a path.** Each row gives the cumulative successes and both raw interval endpoints. `excludes` compares that look against the prespecified benchmark. `stage=first` identifies a stop, and `after` describes the counterfactual continuation using the remaining supplied observations. The demo begins with 9 successes in 10 draws. CP excludes .5 at draw 10 and includes it at 11. This example was constructed to demonstrate reentry. [Trajectory](evidence/trajectory.csv)

**Reading a risk summary.** Set truth and benchmark jointly with `--p`. Each method's `ever` is its own first-miss probability, `final_miss` uses only the terminal look, and `final_mean_width` averages endpoint differences over all terminal counts. `mixture_miss_at_cp_stop` evaluates the mixture interval at the first CP exclusion, or at the horizon when CP never excludes. Detailed rows contain first-crossing and common-stop masses at each look plus probability still surviving each method. [All conditions](evidence/conditions.csv) · [Look-level masses](evidence/crossings.csv)

These results apply to stationary independent Bernoulli trials. The cap bounds numerical work. Very small printed probabilities may underflow to zero. Endpoint values are floating-point approximations. Use the decision flags for equality cases. The code, constructed path and generated tables were created for this study. Related papers provide formulas and context. [License](LICENSE) · [Iteration record](ITERATIONS.md)

### Check sensitivity to serial dependence

`python3 dependence.py --p .5 --rho 0 .25 .5` measures the probability of ever excluding the stationary success rate when repeated outcomes cluster. The stationary two-state model starts with a Bernoulli(p) observation. After outcome x the next success probability is (1−ρ)p + ρx. The instrument applies the original iid intervals throughout, so this diagnostic exposes the price of violating their trial model. The first-crossing recursion keeps both the last bit and the accumulated count for each surviving path. At ρ=.25 the mixture exclusion probability rises from 1.97% to 10.75% for the registered 91 looks. These are finite-model probabilities. [Seven dependence settings](evidence/dependence.csv)
