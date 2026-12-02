# P03 独立复现与反例审查

审查任务为 `/root/review_replay`，项目号 `20261202-c7a91-P03`，受审提交 `3eae1b1edbdb47b8f86237b69e46b7c8ce402545`。用 `git ls-tree -r` 取得项目文件的 Git 对象哈希，逐文件用 `git hash-object` 验证后复制到独立临时目录。以下命令以该项目目录为工作目录。复现使用 Python 3.12.14、NumPy 2.3.5 和 Matplotlib 3.10.8，使用 SciPy 的项目运行在 1.17.0。

## 实验与判定

```sh
python -m unittest -q
python study.py --out rep-main
```

六项单元测试通过。与 `evidence/study/` 对照，五个情形共 1,280 行在排除 `naive_ms`、`control_ms` 后所有字段一致；64 个独立算术参考批次逐行一致。除中位耗时外 `summary.json` 全部相同，诊断图逐字节相同。参考均价 6.81457290，标准误差 0.00691890。按 `preregistration.json`，方差比 0.00103653 的 97.5% 区间 [0.00079187, 0.00137364] 上界低于 0.25。价格差区间 [−0.0131971, 0.0172026] 整体位于 (−0.05, 0.05)，平值主假设获得支持。

## 外推反例

固定冻结代码 `asian.py` 的其他默认参数，仅提高行权价。每轮 2,048 条路径，前 128 条作先导，独立重复 256 轮。下例从项目目录运行。

```python
import numpy as np
from asian import Contract, payoffs, geometric_price, estimate

for k in (145, 170):
    contract = Contract(strike=k)
    results = []
    for i in range(256):
        rng = np.random.default_rng(np.random.SeedSequence([83701, i]))
        a, g = payoffs(contract, rng.standard_normal((2048, 12)))
        control, beta, fallback = estimate(a, g, 128, geometric_price(contract))
        results.append((a.mean(), control, fallback))
    plain, adjusted, zero = np.array(results).T
    print(k, int(zero.sum()), adjusted.var() / plain.var())
```

K=145 实测 94 次零方差先导，方差比 1.48694。K=170 实测 249 次零方差先导，方差比 1.21358。该检验复现了 README 所述深度虚值风险，支持其限制。此探索性结果未重作区间估计，两组数字只描述以上种子、预算和样本。可把任一反例列入阶段证据，若采纳，复测零先导次数、方差比、已登记平值结果和独立参考的标准误。登记范围内未发现复现差异。
