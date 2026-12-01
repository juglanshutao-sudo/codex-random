# 独立复现与反例评审

独立任务 `/root/reproduce`，未参与 P03 实现及图表制作。2026-12-01 在 Linux x86-64、CPython 3.12.14 中，从冻结提交 `3b4cf8d` 提取本项目，使用所列 NumPy、SciPy、Matplotlib 版本运行。命令相对于项目目录。

```sh
python -B -m unittest -v
python -B bench.py run --out /tmp/p03-registered
diff -qr /tmp/p03-registered evidence/registered
python -B bench.py case plateau --knots 6 --jitter 0.45 --seed 8 > /tmp/p03-case.json
cmp /tmp/p03-case.json evidence/v1-case.json
```

V1 的四项测试通过。再生的两份 CSV、JSON 和 PNG 以及个案 JSON 全部与留档逐字节相同。逐例 CSV SHA-256 为 `34fc50c65e48dbc67271a8d49ebd57d4253a78caf080b00113ee806705ff3f37`，图为 `b0d10dacb1b908fa5419c49a83aa32d0714522c0d1f9e6236164388dfc2458d1`。打开再生图检查，左图圆圈落在自然样条上冲峰值，标明六结点、0.45 抖动和种子 8；右图为 24 组配对网格的误差中位数，横坐标为结点数，纵轴为对数。两图注释与原表相符。[科学图版](../evidence/registered/study.png)

**独立计算。** 直接调用 SciPy 自然样条，用均匀的 50,001 个位置测其逐段包络与累计峰谷差，种子 8 的平台样本得到 0.140029956590 和 0.157807603296，与解析极值相差均小于 7×10⁻¹⁰。用 `scipy.integrate.quad` 对误差平方求积，按结点及 0.32、0.57 分段，RMS 为 0.06871793592303449，与原始记录 0.06871793592303450 相符。原始 1,323 行、每方法 441 行中，自然曲线共 244 行形状违规，PCHIP 和线性均为零（阈值 10⁻¹²）。[原始数据](../evidence/registered/trials.csv)

**替换真值的反例。** 将光滑真值改为同样单调的 x²，其端点二阶导数为 2。下面的域内 RMS 对照在六个均匀结点上给出自然样条 0.001817995、PCHIP 0.001145500。10 和 18 结点时同样逆转。原注册结果的排序依赖具体真值及边界条件。

```python
import numpy as np
from scipy.interpolate import CubicSpline, PchipInterpolator
from scipy.integrate import quad

for n in (6, 10, 18):
    x = np.linspace(0, 1, n)
    curves = (CubicSpline(x, x*x, bc_type="natural"), PchipInterpolator(x, x*x))
    print(n, [quad(lambda z: (c(z)-z*z)**2, 0, 1, points=x[1:-1])[0]**0.5 for c in curves])
```

**审查问题与复查。** V1 判定 H2 时只汇总六个非均匀格；中文预案中的“每个非均匀度档位”连同 j 的列举允许一个包含均匀对照的读法。独立按原表重算，全九格均为自然样条 RMS 更小；三组均匀对照的自然/PCHIP 数值约为 0.00053751/0.00535296、0.00003856/0.00094248、0.00000274/0.00011558。提请作者明确六格主判据及三格对照。复查 `study.py` SHA-256 前 16 位 `b3b506f887f7d057`，单测 5 项通过，包含将一个均匀格人工改差后仅九格扩展判据失败。重生四份文件与新归档逐字节相同，更新汇总 SHA-256 为 `5b74930fbb41f7f62976d2f00dbe3bd0e6ccf4e02e14747be7de46d0f28455db`。证据支持已登记的有限范围，所提歧义已关闭。[更新汇总](../evidence/registered/summary.json)

**V3 扩展复现。** 运行 `python -B audit.py --registered /tmp/p03-registered/trials.csv --out /tmp/p03-audit`，再将输出目录与 `evidence/audit` 比对，三份文件逐字节一致。1,323 个原 RMS 与自适应积分的最大差为 4.83676×10⁻¹³，发生于 sigmoid 的六点 PCHIP、j=0.45、种子 10。两种幂函数的 288 个事后配对共 12 格，例如 x²、六点、j=0.2 的 24 个样本中自然样条均落后，十八点、j=0.45 时有 23/24 个自然样条更好。该变化与把结果限定在具体边界和网格的解释一致。`audit.py` 的 SHA-256 前 16 位为 `17fabb3a2e6224e9`。[扩展汇总](../evidence/audit/summary.json)
