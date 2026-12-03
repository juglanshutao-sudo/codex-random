# P03 V4 文献与假设终验 · 通过（Ljung–Box 图文歧义已闭环）

审查人 /root/research_literature。最终 SHA 为 84c7a0530a7b4ed669f2c58744f1090ffcaef794，上版为 81b4d8723cb5ed3e5ad82b196e68d6cf99c4aecd。使用独立单项目快照，Linux、CPython 3.12.14、NumPy 2.3.5、SciPy 1.17.0。

**9 阶和 10 阶给出不同判断。** 从 91 个实测上游流量原始值单独拟合带截距的 AR(1)，以 90 个拟合残差的中心积求 ACF，再按 Ljung–Box 公式分别累加，独立于项目的诊断实现。复验核心如下，x 取 examples/delaware.csv 的 x 列。
```python
import numpy as np
from scipy.stats import chi2
intercept, slope = np.linalg.lstsq(
    np.column_stack([np.ones(len(x)-1), x[:-1]]), x[1:], rcond=None)[0]
v = x[1:] - (intercept + slope*x[:-1])
v -= v.mean()
n = len(v)
for m in (9, 10):
    q = n*(n+2)*sum(((v[k:]@v[:-k])/(v@v))**2/(n-k) for k in range(1,m+1))
    print(m, m-1, q, chi2.sf(q, m-1))
```

| 累加 ACF 阶数 | 参考自由度 | Q | 近似 p | 5% 诊断 |
|---:|---:|---:|---:|---|
| 9 | 8 | 16.0261178889 | .0420078067 | 触发 |
| 10 | 9 | 16.5544514307 | .0561678982 | 未触发 |

R 的 Box.test 文档明确分别定义 lag 和 fitdf。该项目对量测记录预定使用 10 项、扣除一个已拟合 AR 参数，因此应采用第二行。V4 README、方法说明与正式 CLI 均按照 Q(10)、df=9、近似 p=.05617 陈述。上版图上 Q(9) 的歧义会影响 5% 判断，此处已消除。[R Box.test](https://stat.ethz.ch/R-manual/R-devel/library/stats/html/box.test.html)

**正式入口与不同条件。** 独立运行 `python echo_lags.py inspect --csv examples/delaware.csv --max-lag 8 --out river`，得到 91 对数据、82 个公共锚点以及 Q(10)=16.554、df=9。打开实际 PNG，第三图十根成对 ACF 柱与标题一致；重新渲染与归档 PNG 的 SHA-256 同为 9b1a046b230ae6ffce1bd0e35e3af8761377bdb5f637142e42da2d9f57395d31。另取 default_rng(783) 的 32 个标准正态输入及 y=roll(x,2)+.5z，调用 inspect --max-lag 3，诊断自动改为 Q(6)=1.818、df=5、p=.8737，证实标签随数据长度变化。单独比对 V3/V4 的 400 条验证记录，新表每行增加 lags=10，df=9，原各数值字段逐项一致。

保留 V3 范围：原五种固定条件支持对应模拟结论。河流观测缺乏传播时延真值，输入残差的近似检验只提供白化充分性的诊断。主要研究与补充诊断的时间证据和方法边界见前次独立报告。

最终快照实跑 `python3 verify.py` 退出码 0。通过 13,185 条模拟记录、15 个检验阈值、400 条输入诊断、三种阶数与调整自由度、九阶反事实及实测图重绘。无待修正文献或统计解释问题。
