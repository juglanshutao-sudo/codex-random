# P04 方法终审

**数值研究通过，有界诊断需修复；本提交终审未通过。** 冻结提交 `e33fff7812f6c37b89b50386d6ab3314fea1a9f7`，CPython 3.12.14、NumPy 2.3.5、SciPy 1.17.0，独立 git archive。

原始 20,763 条谱及 405 个独立边界特征根再次通过。H1 比值 0.15284222，H2 为 6764 对 4151（分母 6912）。`OPENBLAS_NUM_THREADS=1 python -B -m unittest -q` 通过六项。运行 `OPENBLAS_NUM_THREADS=1 python -B calibration.py --source results --out /tmp/cal`，729 条洁净拟合及 54 条汇总按字节相同。另对 187,353 条配对拟合由原始谱结果独立施加理论倍率，54 格的误差中位数、已知校正中位数、残差报警数及 >10% 未报警计数全部吻合。V3 复用同一个频谱并以已知注入倍率回校，同模误差与各阶独立噪声区分清楚。

**新缺陷 M2。** 对已知长度 0.24 m、线密度 0.02 kg/m、阶次 1、2，误差界为零，两点应唯一确定参数。执行：

```sh
python -B spoke.py --length .24 --mu .02 --modes 1 2 --hz 100 200.00000003 --relative-hz-bound 0
python -B spoke.py --length .24 --mu .02 --modes 1 2 --hz 100 199.99999997 --relative-hz-bound 0
```

前者两阶 y 严格递增，EI 为 +2.68927×10⁻¹¹ N·m²，程序却返回下界 0 和 zero_rigidity_possible=true。后者两阶 y 严格递减，物理可行集为空，程序却输出 feasible、零刚度可行，且张力区间次序倒转 [46.080000004607996, 46.08]。这来自数值优化器的绝对可行性容差，在近边界改变了状态分类。请 P04 负责人校验精确可行性、闭区间端点和 EI=0 条件，加入两侧的回归检查。已发布实验结论不受影响。运行下列独立 V3 对照使用 `OPENBLAS_NUM_THREADS=1 python -B /tmp/finalmethod04.py`。

<details>
<summary>独立参考程序</summary>

```python
import gzip,csv
from pathlib import Path
import numpy as np
p=Path('results')
truth={r['case']:[float(r[k]) for k in ['true_t_N','true_d_Nm2']] for r in csv.DictReader((p/'truth.csv').open())}
ratios={0.:[],.005:[]}
with gzip.open(p/'spectra.csv.gz','rt') as f:
    for r in csv.DictReader(f):
        a=float(r['amplitude'])
        if a in ratios: ratios[a].append([float(r['four_t_N'])/truth[r['case']][0],float(r['four_d_Nm2'])/truth[r['case']][1],float(r['four_residual'])])
num=0
for row in csv.DictReader((p/'calibration-summary.csv').open()):
    a,b,c=(float(row[k]) for k in ['span_factor','linear_density_factor','frequency_factor'])
    arr=np.array(ratios[float(row['base_noise'])]); num+=len(arr)
    err=abs(arr[:,:2]*[a*a*b*c*c,a**4*b*c*c]-1)
    alerts=arr[:,2]>.01
    for k,v in [('T_median_abs_error',np.median(err[:,0])),('EI_median_abs_error',np.median(err[:,1])),('calibrated_T_median_abs_error',np.median(abs(arr[:,0]-1))),('calibrated_EI_median_abs_error',np.median(abs(arr[:,1]-1))),('residual_alert_count',sum(alerts)),('T_error_over_10pct_without_alert',sum((err[:,0]>.1)&~alerts)),('EI_error_over_10pct_without_alert',sum((err[:,1]>.1)&~alerts))]:
        assert abs(v-float(row[k]))<1e-12,(row,k,v)
print(num,'paired fits independently checked against exact calibration scaling (54 cells)')
```

</details>
