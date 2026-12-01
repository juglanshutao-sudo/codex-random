# P01 独立方法与实现评审

评审任务 `/root/research_methods`，轮次 V1，源代码及归档数据版本 `864d26c6623eff7aba84551ccb30f66187b8d600`。审阅了 `clock.py`、`study.py`、`figure.py`、`protocol/preregistration.md`、两个测试模块及 `evidence/sweep/` 的事件和汇总。评审环境为 Linux、Python 3.12.14、NumPy 2.3.5、SciPy 1.17.0。

**判定**　注册矩阵的力计算预算与相位比较通过。自定义小振幅相对能量诊断需修正。负责人为 P01，待独立复验。

**计量与独立对照**　三个求解器的实际力调用位置、Verlet 复用端点、RK4 四个阶段与预算一致。用 Jacobi 椭圆函数的闭式轨道检查一个周期内全部采样点上的最大状态误差。按 256、512、1,024 次力调用递增，三个振幅的误差都下降。在 3.12 rad，误差从 1.90 降至 0.00357，说明接近分界轨道会放大有限步长误差。归档 48 个单元均达到各自规定的预算。在 15 个可比较组上改用线性过零时刻，最佳计时方法均未变化。峰值能量只对各求解器的离散采样点取最大值，时间窗内均值差也只检验了有限时段。

**发现**　`study.py case --amplitude 4e-162 --periods 8 --calls 256` 接受输入，但 `clock.diagnose` 先将能量平方再求比值。初始能量落入浮点次正规区间，三个方法的峰值相对误差均被报告为 1.0。在同样的轨道上，先以初始振幅缩放动量和势能项，再平方，得到 0.01242337、0.0001507454、0.000006359338。建议在相对能量指标内部先无量纲化，或明确阻止无法可靠报告的参数并说明下限。四个注册振幅均远离此范围。

**复验标准**　在同一极小振幅上，误差排名和数值能与无量纲计算对齐，或 CLI 给出明确且有说明的范围错误。保留注册数据的结论。

## 实际检查命令与输出

以下命令在上述提交的项目目录运行，输出随后保留。

```bash
OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 python - <<'PY'
import csv
import math
import numpy as np
from scipy.special import ellipj, ellipk
from clock import METHODS, diagnose, integrate, crossings

for a in (0.3, 2.5, 3.12):
    k = math.sin(a/2)
    errors = []
    for c in (256, 512, 1024):
        t = integrate("rk4", a, 1, c)
        sn, cn, _, _ = ellipj(ellipk(k*k)-t.t, k*k)
        errors.append(max(np.max(abs(t.q-2*np.arcsin(k*sn))), np.max(abs(t.p+2*k*cn))))
    print("Jacobi max state error", a, *[f"{x:.8g}" for x in errors])
    assert errors[2] < errors[1] < errors[0]
rows = list(csv.DictReader(open("evidence/sweep/runs.csv")))
v = {}
linear_differences = 0
for a in (0.3, 1.5, 2.5, 3.12):
    for c in (32, 64, 128, 256):
        group = [r for r in rows if float(r['amplitude'])==a and int(r['calls_per_period'])==c]
        for r in group:
            assert int(r['force_calls']) == 80*c
        if any(r['crossed_barrier']=='True' for r in group):
            continue
        err = {}
        for r in group:
            tr=integrate(r['method'],a,80,c)
            j=np.flatnonzero((tr.q[:-1]>0) & (tr.q[1:]<=0))
            ix = j[int(r['common_crossing_ordinal'])-1]
            lin=tr.t[ix]+(tr.t[ix+1]-tr.t[ix])*tr.q[ix]/(tr.q[ix]-tr.q[ix+1])
            err[r['method']] = abs(lin/float(r['exact_period'])-(int(r['common_crossing_ordinal'])-.75))
        lin_best=min(err,key=err.get)
        hermite_best=min(group,key=lambda r: abs(float(r['common_phase_error_cycles'])))['method']
        linear_differences+=lin_best!=hermite_best
print("eligible groups with a different linear/Hermite timing winner",linear_differences,"of 15")
a = 4e-162
for m in METHODS:
    tr = integrate(m,a,8,256)
    scale=math.sin(a/2)
    stable=(tr.p/(2*scale))**2+(np.sin(tr.q/2)/scale)**2-1
    print("subnormal",m, diagnose(tr,a,8)[0]["max_rel_energy_error"], np.max(abs(stable)))
PY
```

```text
Jacobi max state error 0.3 1.4166302e-06 8.8896948e-08 5.5637122e-09
Jacobi max state error 2.5 2.0781353e-05 1.3760528e-06 1.3527439e-07
Jacobi max state error 3.12 1.902671 0.10999534 0.003574051
eligible groups with a different linear/Hermite timing winner 0 of 15
subnormal euler 1.0 0.012423373459007792
subnormal verlet 1.0 0.0001507453566819139
subnormal rk4 1.0 6.359337956673983e-06
```
