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

## V2/V3 方法终审 · PASS

研究计算提交 `2bef59bb17b5c07acf9da802ad54fcb72d0a1ce7`，含几何图的最终快照 `33e838ae207f1c39fba7072a60ed428e7fb3ecde`。`calibration.py` SHA-256 `266e16335091f5a13a48edf01b9f1bedde4f3c7597d2fbd68a34beffc93b6f9e`，`sensitivity.py` SHA-256 `24812f8f6ad4bb5ec444562f2b37c908d34ea45444f7677cd3d8456cb66a730f`。从快照重核原始 3,000 次拟合并执行 7 项测试（含输出冲突和重复发布），随后运行以下命令。CSV、JSON 和成图均逐字节吻合，PNG SHA-256 `855c0e4f813c7ee4838c3ea8c878b2e6c2847f8bcf955ee663b5747d5f5f6694`。

```bash
python3 -B sensitivity.py --out /tmp/f9methods/final/geometry
diff -r evidence/geometry /tmp/f9methods/final/geometry
python3 -B -c 'import plot_geometry; plot_geometry.render("/tmp/f9methods/final/geometry.png")'
cmp /tmp/f9methods/final/geometry.png evidence/geometry.png
```

独立从种子和无放回顺序重建 900 个补充样本，以 SciPy 三个估计量复算 2,700 次新增拟合，系数和误差的最大绝对差为 7.11×10⁻¹⁴。逐种子重算九个设置的胜负数和中位改善。k=14 时，单侧污染下 Siegel 相对 Theil–Sen 的配对中位改善为 2.67889。双侧同符号偏移条件下该差为 −0.000631，保持错误直线条件下为 1.99478。几何和偏移结构会改变比较结果；补充条件只作事后敏感性分析。此提交的 README 与 project.json 仍指向 V1 状态，已转交整合者更新公开入口。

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

<details><summary>p03_final.py</summary>

`PYTHONPATH=. python3 -B /tmp/f9methods/p03_final.py` · SHA-256 `00fb899bc5e420e1804cc9788ab4feb71d130df5a36ccd8a5d2aa5d87a5a0e96`

```python
import csv,json,math,random
import numpy as np
from scipy.stats import linregress,theilslopes,siegelslopes
from statistics import median
from collections import defaultdict
rows=defaultdict(dict); errors=defaultdict(dict);maximum=0
for r in csv.DictReader(open('evidence/geometry/trials.csv')):
    rows[(int(r['seed']),int(r['k']),r['condition'])][r['method']]=r
for (seed,k,arm),results in rows.items():
    rng=random.Random(seed);eps=np.array([rng.gauss(0,.12) for _ in range(41)])
    f=np.array([rng.uniform(8,10) for _ in range(41)]);order=list(range(41));rng.shuffle(order)
    select=np.isin(np.arange(41),order[:k]);mirrored=np.isin(np.arange(41),order[1:k:2])
    x=np.linspace(-1,1,41);x[select]=f[select]
    if arm!='one_sided':x[mirrored]*=-1
    shift=-4*(x if arm=='two_sided_wrong_line' else f)*select
    y=.5+1.5*x+eps+shift
    for method,fit in [('OLS',linregress(x,y)),('Theil-Sen',theilslopes(y,x,method='joint')),('Siegel',siegelslopes(y,x,method='hierarchical'))]:
        val=math.hypot(fit.intercept-.5,(fit.slope-1.5)/math.sqrt(3))
        for label,number in [('intercept',fit.intercept),('slope',fit.slope),('rmse',val),('slope_error',abs(fit.slope-1.5))]:
            maximum=max(maximum,abs(float(results[method][label])-number))
        errors[arm,k,seed][method]=val
assert len(rows)==900 and maximum<1e-10
for cell in json.load(open('evidence/geometry/summary.json'))['cells']:
    ds=[errors[cell['condition'],cell['k'],i]['Theil-Sen']-errors[cell['condition'],cell['k'],i]['Siegel'] for i in range(100)]
    assert sum(x>0 for x in ds)==cell['siegel_wins_vs_theil'] and abs(median(ds)-cell['median_paired_improvement'])<1e-12
print('2700 independent fits across 900 samples; median improvements and wins in all 9 arms; max abs coefficient/metrics difference',maximum)
```

</details>
