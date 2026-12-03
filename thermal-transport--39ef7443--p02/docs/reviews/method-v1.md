# V1 方法独立审查 · 熵温航线

对象为批次 20261202-39ef7443 的 P02，源码基线 `411453a5ce37f385124c8db0397bcd473cbce85f`。评审人为独立方法审查代理 `/root/method_review`。2026-12-02 UTC。核对了 V0 协议、README、数学方法、二码头样本、算法/统计代码、测试及 6,480 行 terms。

**评定**　固定迭代预算下直接法和 log 法的数值表现存在初始化混杂。需要统一起点、明确计时边界，并刷新结果。log 单方法的预注册温度比较不依赖直接法初始化。

1. **直接域和 log 域使用不同起点。** `transport.py:151` 设 v=1；log 法以 g=0 开始。采用相对 a⊗b 的对偶记号时，v=b·exp(g/ε)，两者只在等质量（差一个全局缩放）情形等价。在正式格 unequal、2D、种子 29、ε/s=.01、B=32，直接核中有 0 个下溢元素，归一化可行线性代价为 1.9077700691885666，log 法为 1.9051608111211766。把直接法改用 v=b 起算得到 1.9051608111211769。该差异约 0.00261 倍尺度，不能解释为浮点稳定性的不同。请匹配初始对偶势，在非均匀质量且无下溢时测试两个算法有限步结果一致。保留失败数据，并刷新所有受影响的表与图。
2. **公布计时包含直接法的离线对偶审计。** `transport.py:166–173` 先为全部方法构造 exp(log a + log b + (f+g−C)/ε) 并求和，然后直接法另建其实际截断核计划，最后才停表。METHOD 说直接法的全核对偶指数和属预算及墙钟之外的审计。另有 `count_nonzero(k == 0)` 的矩阵诊断也在计时区间。请按同一口径只计求解及返回原始计划，分列诊断用时或明确计入的诊断。现有整矩阵预算表示算法级构造/归约次数，不能解释成内部浮点指令数。

**方法核查。** `python -m unittest -q` 实际运行 7 项通过。检查了 6,480 行原始求解，已成功求解中的最小尺度归一化 gap 为 −2.89×10⁻¹⁵，与双精度舍入相符。二点样本中 B=8 的原始核方案可行化将实际代价恢复至解析真值 0.8。核、log 初始化问题也出现在正式 fork 1D 种子 47、ε/s=.01（0.7057429554 对 0.7037270937）。

**可复算的起点对照**（在项目目录执行）。

```python
import numpy as np
from transport import make_clouds, solve, rounded
z = make_clouds("unequal", 2, 29)
costs, scale = z.costs()
c, a, b, e = costs[0]/scale, z.a, z.b, .01
for m in ("kernel","log"):
    result = solve(c,a,b,e,32,m)
    print(m,result["feasible_linear"],result["zeros"])
K = np.exp(-c/e)
v = b.copy()
for step in range(32):
    u = a/(K@v)
    v = b/(K.T@u)
print("same physical start",np.sum(c*rounded((u[:,None]*K)*v,a,b)))
```
