# Node Verdict · 复现与反例

批次 20261201-43268cd3，审查快照 `a2e229d`，评审者 /root/p06，未参与 P01 实现。本次审查读取协议、README、权重/网格生成、统计口径及点级材料。在 Linux x86_64、CPython 3.12.14 运行 `python -m unittest -v`，5 项通过。运行 `python experiment.py /tmp/r9-p06/review/p01` 与 `diff -qr evidence /tmp/r9-p06/review/p01`，退出码 0，包含压缩点表和环境文件在内逐字节一致。

另从数学定义直接生成 longdouble 节点，普通拉格朗日基函数乘积（不调用项目布局、权重、插值或评估代码），独立计算固定网格 H1 两个次数、H2 峰值和同号方向、H3 常量偏置。等距 d=24 的最坏放大超过 13 万，三次函数的最大绝对误差仅 5.5e-15，常量方向增益约 1；这直接构造了“高条件数必定产生大实际误差”的反例。三项有限网格结论均获支持，未发现阻断问题。未以固定网格证明连续区间最大值或随机噪声的分布。

独立核算输出

```text
uniform 8: edge=1.045170617, L=10.94561344, aligned=10.94561344, constant=1, cubic=4.3e-19
uniform 24: edge=257.1380558, L=137811.4844, aligned=137811.4844, constant=1, cubic=5.5e-15
lobatto 8: edge=0.05450178258, L=2.274730635, aligned=2.274730635, constant=1, cubic=4.3e-19
lobatto 24: edge=0.002111879075, L=2.984445491, aligned=2.984445491, constant=1, cubic=8.7e-19
```

将以下代码保存至临时文件，从指定快照的项目目录执行 `python /path/to/check.py`。核算使用 NumPy 2.3.5。

```python
import csv
import math
import numpy as np

rows = list(csv.DictReader(open("evidence/summary.csv")))
x = np.linspace(-1, 1, 2049, dtype=np.longdouble)
for family in ("uniform", "lobatto"):
    for degree in (8, 24):
        row = next(r for r in rows if (r["layout"],r["degree"],r["function"]) == (family,str(degree),"runge"))
        j = np.arange(degree+1, dtype=np.longdouble)
        nodes = 2*j/degree-1 if family == "uniform" else -np.cos(j*np.arccos(np.longdouble(-1))/degree)
        L = np.column_stack([np.prod((x[:,None]-np.delete(nodes,k))/(nk-np.delete(nodes,k)),
                                   axis=1) for k,nk in enumerate(nodes)])
        runge = lambda z: 1/(1+25*z**2)
        error = abs(L @ runge(nodes)-runge(x))[abs(x)>=0.8].max()
        condition = abs(L).sum(axis=1)
        peak = int(condition.argmax())
        aligned = abs(L[peak] @ np.sign(L[peak]))
        unity = abs(L.sum(axis=1)).max()
        cubic = abs(L @ (nodes**3-2*nodes)-(x**3-2*x)).max()
        print(f"{family} {degree}: edge={float(error):.10g}, L={float(condition.max()):.10g},"
              f" aligned={float(aligned):.10g}, constant={float(unity):.12g}, cubic={float(cubic):.2g}")
        assert np.isclose(error,float(row['error_edge']),rtol=1e-8)
        assert np.isclose(condition.max(),float(row['lambda']),rtol=1e-8)
        assert abs(unity-1) < 1e-7 and abs(aligned/condition.max()-1) < 1e-7
```
