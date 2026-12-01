# P03 · Leverage Line 方法审查

批次 20261201-f9ea0616。评审任务 `/root/catalog` 独立于项目研究与实现，使用 CPython 3.12.14。

| V1 审查对象 | Git 提交或 SHA-256 |
| --- | --- |
| 提交 | `d50095e71b0d70dec60c7120b51ca654f17d895a` |
| `STUDY.md` | `e85541f0291bbbda0c78eeb4dd931dc1a23f83fb993bc0181a0ea7b2b4d3c516` |
| `calibration.py` | `94482c88e77e620d4947b05d8b5a251212c85d86f8fd95c28016ba780c25d7bd` |
| `evidence/trials.csv` | `a5f4892abbfcbfa029a0f9d331944370125d713301f0d504db54828b2cf727be` |

## V1 独立核查

使用 CPython 3.12.14、NumPy 2.3.5 和 SciPy 1.17.0，从种子独立生成 1,000 个数据集。以 SciPy 的 linregress、theilslopes 的 joint 截距及 siegelslopes 的 hierarchical 拟合，逐行对比 3,000 组系数。另用三点 Simpson 积分计算工作区间内平方误差，因被积式为二次式而精确。截距、斜率、RMSE 的最大绝对差分别为 1.07×10⁻¹⁴、5.33×10⁻¹⁵ 和 7.11×10⁻¹⁵。原始四项测试通过。

独立复算 H1 的两项各 100/100，H2 为 100/100、配对中位改善 2.678893，H3 的 clean/good 斜率绝对误差中位数为 0.022518/0.003586。检查设计可见同一 seed 的 bad 与 vertical 使用相同污染残差，clean 与 good 共享噪声；方法未收到污染标记。结论限定在预注册的单侧污染设计。

最终版本复验待作者冻结 V2/V3。

## 可重做的独立检查

在项目目录执行。先将以下各段以其标注文件名保存于 `/tmp/f9methods/`（`mkdir -p /tmp/f9methods`）。逐段命令与校验脚本如下。

<details><summary>p03_check.py</summary>

`PYTHONPATH=. python3 -B /tmp/f9methods/p03_check.py` · SHA-256 `dda6c893cb5d42daea19283e6a0d6058a4f74384ef997f5fad03b53fd99851f2`

```python
import csv,json,math,random
from statistics import median
from collections import defaultdict
import numpy as np
from scipy.stats import linregress,theilslopes,siegelslopes
rows=defaultdict(dict)
for r in csv.DictReader(open('evidence/trials.csv')):
    rows[(int(r['seed']),r['condition'],int(r['k']))][r['method']]=r
assert len(rows)==1000
maxerr=np.zeros(3); outcomes={}
for (seed,case,k),results in rows.items():
    rng=random.Random(seed); eps=np.array([rng.gauss(0,.12) for _ in range(41)])
    far=np.array([rng.uniform(8,10) for _ in range(41)])
    order=list(range(41)); rng.shuffle(order); mask=np.isin(np.arange(41),order[:k])
    x=np.linspace(-1,1,41) if case not in ('bad','good') else np.where(mask,far,np.linspace(-1,1,41))
    y=.5+1.5*x+eps-((4*far*mask) if case in ('bad','vertical') else 0)
    fits=[linregress(x,y),theilslopes(y,x,method='joint'),siegelslopes(y,x,method='hierarchical')]
    for method,fit in zip(['OLS','Theil-Sen','Siegel'],fits):
        xx=np.array([-1.,0.,1.]); errs=fit.intercept+fit.slope*xx-(.5+1.5*xx)
        rmse=np.sqrt(np.dot(errs**2,[1,4,1])/6)
        ref=[fit.intercept,fit.slope,rmse]
        obs=[float(results[method][nm]) for nm in ['intercept','slope','rmse']]
        maxerr=np.maximum(maxerr,np.abs(np.array(ref)-obs))
        outcomes[(seed,case,k,method)]=rmse,abs(fit.slope-1.5)
assert np.max(maxerr)<1e-10
s=json.load(open('evidence/summary.json'))['hypotheses']
for cond,nm in [('vertical','vertical_wins'),('bad','bad_wins')]:
    w=sum(outcomes[i,cond,8,'OLS'][0]>outcomes[i,cond,8,'Theil-Sen'][0] for i in range(100));assert w==s['H1'][nm]
d=[outcomes[i,'bad',14,'Theil-Sen'][0]-outcomes[i,'bad',14,'Siegel'][0] for i in range(100)]
assert sum(v>0 for v in d)==s['H2']['wins'] and abs(median(d)-s['H2']['median_improvement'])<1e-12
for c,k in [('clean',0),('good',8)]:
    assert abs(median(outcomes[i,c,k,'OLS'][1] for i in range(100))-s['H3']['median_slope_errors'][c])<1e-12
print('3000 independent SciPy fits and Simpsons-rule RMSE agree; maximum differences',maxerr,'hypotheses',s)
```

</details>

