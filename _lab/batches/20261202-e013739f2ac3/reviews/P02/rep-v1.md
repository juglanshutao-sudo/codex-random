# 整簇换签 · V1 独立复现评审

评审人为 `/root/review_rep`，未参加本项目研发。冻结 V1 为 `a7f6d7e8dcfe246b8309702c3f9151ce2b42d8ca`。以下在冻结项目目录执行，结果写到临时目录。

```sh
OPENBLAS_NUM_THREADS=1 python -B experiment.py --out "$tmp/batch"
OPENBLAS_NUM_THREADS=1 python -B verify.py "$tmp/batch"
cmp "$tmp/batch/trials.csv" evidence/v1/trials.csv
cmp "$tmp/batch/summary.json" evidence/v1/summary.json
OPENBLAS_NUM_THREADS=1 python -B -m unittest -v
```

输出含 `Wrote 15000 trials and exact tails` 与 `"summary_reconciled": true`，两个 cmp 均返回 0，4 个测试通过。独立抽中作者校验首末行之外的 rho=0.3、第 177 次，分别在 8 个簇均值与 16 个个体上穷举对半组合。实现只取组合内的数值，通过 `(2*fsum(组内)-fsum(全体))/(n/2)` 求每个差。观测值 −0.955249798218817，两个尾部数为 4、150，与该行记录分别相同。

## 量纲反例

```python
from experiment import design, count_tails
import numpy as np
for scale in (1., 1e-16):
    y = (np.arange(16, dtype=float) * scale).reshape(1, 8, 2)
    v, c, p = count_tails(y, np.array([0]), design(8), design(16))
    print(scale, v[0], c[0], p[0])
```

```text
1.0 -8.0 2 2
1e-16 -8e-16 70 12870
```

分派 0 将最小的八个结果分为一组，只有该组及互补组能达到最大绝对差。正比例缩放保序，正确尾部始终分别为 2/70 和 2/12870。固定绝对容差 1e−14 使第二行所有分派被判并列。直接枚举验算器也使用同一绝对下限，不能独立检出此类错误。固定标准正态样本的已发表数字仍已成功重现。

**V2 验收意见。** 让比较对单位变化保持不变，例如依据各试验的尺度规范化再计算，并正确处理常数样本。至少在两种量纲下重复此例和真实并列例，两种枚举实现均须通过。同时重跑标准实验并核对已公布的误报计数与区间。
