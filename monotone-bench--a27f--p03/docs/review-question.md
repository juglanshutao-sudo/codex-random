# 问题、已有工作与结论边界的独立评审

评审者 /root，未参与插值器、实验设计或测量实现。被审提交 3b4cf8d9e920908b9084fa0586ec1b25d0caa07e，Python 3.12.14。对照 docs/protocol.md、README、原始表、study.py 与本环境 scipy.interpolate 的 PchipInterpolator 和 CubicSpline 官方文档。形状保持插值属已有方法。这里值得检验的是同一固定网格上包络越界、全局回退和积分误差能否给出不同的取舍。自然边界显式要求端点二阶导数为零，光滑性本身无法保证这项匹配。

独立检验对 H2 结论作分布外挑战。在目录中运行下列代码，使用同一批已登记的抖动网格，换成同样光滑单调的四次函数：

```python
import numpy as np
from study import fits,knots,rms
for n in (6,10,18):
    ratios = []
    for seed in range(24):
        x = knots(n,.45,seed)
        f = lambda t: t**4
        m = fits(x,f(x))
        ratios.append(rms(m['natural'],f,x)/rms(m['pchip'],f,x))
    print(n, np.median(ratios))
```

原始输出为 6 → 2.4067112259668573，10 → 1.8769865978062652，18 → 0.773859332934226。前两档自然样条的误差通常更大，符合端点曲率失配的风险。原预案两项假设均有明确可反驳条件，现有结论的限定适当。建议负责人在 V3 给出预案外边界反例并验证积分精度。此次评审通过针对既定问题和证据强度的检查。其他独立职责与版本修正分别记录。

对 V3 的 08f1da5 复核：依据 evidence/audit/summary.json 核对四次函数三个比值，作者给出了域外对照，并把六格非均匀主判据与含均匀对照的九格敏感性判据分别报告；独立求积覆盖原始全部比较。上述建议已闭环。
