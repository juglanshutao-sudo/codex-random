# P01 Ratio Compass · 文献与判据独立复核

审查者 `/root/sources`。复核 2026-12-01 冻结提交 `a41e7f3f312614de594fba005d7d682b4056be97` 的独立 git archive 副本。运行环境 CPython 3.12.14、NumPy 2.3.5。已查阅项目 PROTOCOL、REFERENCES、README、结果表、ratio.py 和 CLI。

von Luxburg 与 Franz 的几何构造区分有界、两条射线及整条实轴。Franz 的比值综述在模拟中比较了 Fieller 与 Taylor 法。项目研究的问题比这些论文窄，规定了已知协方差、联合正态均值估计及非零总体分母。这样的已知方差枢轴可精确校准，预先设定的 ±0.012 检验模拟及实现的一致性。它无法额外证实对其他抽样模型的推断。[几何构造，§2](https://www3.stat.sinica.edu.tw/statistica/oldpdf/A19n312.pdf) · [Franz 综述](https://arxiv.org/abs/0710.2024)

**独立检验。** 用独立种子 18012026 生成 4096 对观测，SE 分别为 2 和 1.5、相关系数 0.8。对每对观测在七个候选比值逐一比较返回集合与未展开的正态对比不等式。28,672 项中 0 项不符。另走用户 CLI，`python3 -B compass.py case --x -4 --y 2 --sx 1 --sy 1.5 --corr=-0.5` 得有界集合 [−1.168774339471165, 0.326748012629931]。

```python
import numpy as np
from statistics import NormalDist
from ratio import fieller
rng = np.random.default_rng(18012026)
x = rng.normal(.4, 2, 4096)
y = 2.7 + .6*(x-.4) + rng.normal(0, .9, len(x))
out = fieller(x, y, sx=2, sy=1.5, corr=.8)
z = NormalDist().inv_cdf(.975)
for t in [-100, -3, -.1, 0, .1, 3, 100]:
    oracle = abs(y-t*x) <= z*np.sqrt(1.5**2-2*t*.8*2*1.5+t*t*4)
    assert np.array_equal(out.contains(t), oracle)
```

**结果及限制。** 独立计算弱分母的无界解析概率为 0.9428099024，与报告的 0.9404 相容。跨信号条件共用随机数，同一比值及相关系数的三个 Fieller 覆盖率实际是同一批命中标记。对于所见 8192/8192 命中的 delta 单元，零次漏覆对应单侧 95% 漏覆概率上限 0.00036562。报告的四项判据在预定网格内有可观察的否证条件。

**需要修正的 CLI 边界。** `python3 -B compass.py case --x -4 --y 2 --confidence 1e-17` 返回 2 并把错误归于输入 SE、相关或 z。此正置信度满足文档声明的区间，但 (1−confidence)/2 舍入到 0.5，z 变为零。可使用稳定的中心分位数算法，或明确给出可表示范围与针对 confidence 的错误。该问题不会改变 95% 网格结果。
