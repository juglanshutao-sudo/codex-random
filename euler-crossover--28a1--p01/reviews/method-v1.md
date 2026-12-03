# 方法评审 · P01

独立评审人 `/root/method`。冻结提交 `20a75a79ecaf9e17b2ddfac7c7a0bdd34035f4d7`。复核环境为 Linux 6.18.64 x86_64、CPython 3.12.14 标准库。以下命令从对应项目目录运行。

**结论：几何闭式和同项数对照通过。对数族的容差判断需修订。** 两族的同一 N 确实使用相同输入系数，Euler 的差分次数为 N(N−1)/2。逐项总误差、截断、输入舍入和累加的账目合理。现有比较以输入项数约束成本；没有实测运行时间，不能据此断言运行更快。

`python3 -B -m unittest -v` 通过 5 项。`python3 -B experiment.py | sha256sum` 输出 `6ccae85c57789fc4498f14e3c9f4f0b97e97dd9c7444f237a4e0983b3f70e77b`，与 60 行登记数据一致。本项目文件自 `7e840ea8` 起内容相同。

**须处理的反例。** 对数族把有限位 Decimal 参考值当作精确分数进行 `<= tolerance` 比较。取 q=1/3、N=1，下面的容差符合公开输入格式。交错级数取偶数项给出严格下界，该下界到 Euler 浮点近似 1/2 的距离已超过容差。

```sh
python3 -B - <<'PY'
from crossover import F, analyse, truth_value
q = F(1,3)
s, precision = truth_value(q,'log',1)
tol = s - F(1,2)
lo = sum((-q)**j/(j+1) for j in range(200))
print(precision, analyse(q,'log',1,tol)['first_within_tolerance']['euler'], lo-F(1,2)>tol, float(lo-s))
PY
```

实测 `83 1 True 7.433269753731585e-83`。裁决返回第 1 项达标，独立下界严格否定这一结论。建议以可外向包围的参考区间对阈值自适应加精度，或在区间跨越阈值时报告未决。回归验收应包括上述容差和普通的 1e-6。现有几何族与固定扫描的发现不依赖这一极限输入。
