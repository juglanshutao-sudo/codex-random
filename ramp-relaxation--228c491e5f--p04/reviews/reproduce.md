# P04 复现与反例评审

评审人：独立复现实验员 B，2026-12-01。对象为 V1 冻结提交 `75eb7217f83e69b0000564e9fb673804d0bdc9c3` 下的 `ramp-relaxation--228c491e5f--p04/`。环境为 Linux、CPython 3.12.14、NumPy 2.3.5，OpenBLAS 单线程。

**裁决。** 四个登记条件的调整后区间上界均低于 0.80，结论获得支持。仅推迟首帧、更晚开始观察，就足以让修正法的支路恢复误差超过阶跃法。

## 实际重跑与独立核算

```sh
cd /workspace/review-b/ramp-relaxation--228c491e5f--p04
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
python3 -m unittest -q
python3 study.py --out /tmp/repro-b-75eb7217-p04
diff -rq evidence/formal /tmp/repro-b-75eb7217-p04
python3 relax.py fit examples/hold.csv --strain .01 --duration 1.26 --taus .3 2 > /tmp/repro-b-75eb7217-p04-fit.json
cmp examples/fit.json /tmp/repro-b-75eb7217-p04-fit.json
python3 discovery/probe_p04.py > /tmp/repro-b-75eb7217-p04-v0.json
cmp discovery/probe_p04.json /tmp/repro-b-75eb7217-p04-v0.json
```

七项测试通过，两个正式压缩 CSV、汇总 JSON、单曲线结果及 V0 探查逐字节一致。我从 4,000 条曲线的 32 列应力直接除以 10,000，构建理想阶跃矩阵后作 QR 分解，用三角方程恢复阶跃系数，再除以各支路的报告斜坡衰减得到修正系数。与两法的存档系数相比，最大绝对差 1.43×10⁻¹⁴ MPa。再用新算的每条曲线支路损失和公开的独立种子配对重抽，8,000 个比值的最大绝对差 1.73×10⁻¹⁵。

四格的 RMSE 比依次为 0.43629549、0.44728973、0.29568526、0.32640345。重算的区间上界依次为 0.45609233、0.47225157、0.31134973、0.34417454，最大值为 0.47225157。

## 首帧延迟的解析反例

固定真实斜坡 1.2 s、报告斜坡 1.26 s、32 帧、末帧 12 s、噪声标准差 0.03 MPa。只改变几何等距采样的首帧时刻。对线性估计，系数均方误差是偏差平方加方差，阶跃系数方差可由噪声方差乘 X⁺(X⁺)ᵀ 得到。以下是基于解析生成均值的总体结果，可避开另一次蒙特卡洛抽样误差。

```sh
OPENBLAS_NUM_THREADS=1 python3 -B - <<'PY'
import numpy as np
tau = np.array([.3, 2.])
truth = np.array([1.2, .6])
def factors(T):
    return -np.expm1(-T/tau)/(T/tau)
for first in [.25, .50, 1.]:
    t = np.geomspace(first,12,32)
    X = np.column_stack((np.ones(32),np.exp(-t[:,None]/tau)))
    P = np.linalg.pinv(X)
    variance = np.diag(P@P.T)[1:]*.03**2/truth**2
    def rmse(c):
        return np.sqrt(np.mean((factors(1.2)/c-1)**2+variance/c**2))
    step, ramp = rmse(1), rmse(factors(1.26))
    print(first, step, ramp, ramp/step)
PY
```

首帧为 0.25、0.50、1.00 s 时，总体 RMSE 比依次为 0.317964、0.742099、3.002248。最后一组阶跃 RMSE 为 0.793422，修正 RMSE 为 2.382049。建议对延迟首帧做事后敏感性曲线，标明由改善转为退化的时间，并与噪声或快支路时间常数一起解释。该反例仍假设时间常数已知、应力噪声独立同方差，其结论限于给定采样窗与二支路模型。
