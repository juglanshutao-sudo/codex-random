# P01 独立复现评审

独立评审丙（实际 task ID `/root/science_repro`，未参与该项目实现），2026-12-01 UTC。审查范围为冻结的 V1，commit `bca22cd49d17c11ac9da0f1b8fe5354dbeb9eee3`，项目 tree `95bbe99672d86b2d1fc66d5aab94d573cce5d5c3`。快照同级 diff.patch 的 SHA-256 为 `6eb5083e6a3ac615b536045e7ef629d679cc618871e481b19444c81ec6001f8c`。

运行环境为 Linux x86_64、CPython 3.12.14，NumPy 2.3.5、SciPy 1.17.0。下列命令从 `/workspace/intake-deda/snapshots/P01/bca22cd49d17/slewbound-quadrature--deda--p01` 运行，以 `dest=/tmp/independent-deda/p01` 保存独立输出，并设置 `PYTHONDONTWRITEBYTECODE=1`。

## 实跑与原始数据

```sh
python slewbound.py examples/dropout.csv --floor 0 --ceiling 1 --slew 1 > "$dest/demo.json"
cmp evidence/demo.json "$dest/demo.json"
python -B -m unittest -v
python -B probe.py > "$dest/probe.csv"
cmp evidence/v0-probe.csv "$dest/probe.csv"
python -B experiment.py --out "$dest/reproduction"
cmp evidence/runs.csv "$dest/reproduction/runs.csv"
cmp evidence/summary.json "$dest/reproduction/summary.json"
```

八项测试通过。四处 cmp 均返回 0。示例上下界 3/2、9/2，中点 3。576 行 runs.csv 的 SHA-256 为 `96cadf6ed5ee6d37a5b4578fcb06e5f529847d9b111e27e06ac5f6938d254646`，summary.json 为 `530ebbf613b5e4a975fcc088a5e814f3d763754a730e2ae34bf47c632530bf65`。直接用 csv.DictReader 逐行比较真值与上下界，576/576 覆盖。以真实积分重算中点、梯形、PCHIP 的绝对误差中位数，正弦为 0.27267、0.27267、0.05985，分段线性为 0.20318、0.20367、0.15447，近天花板为 2.01874、0.05453、0.01197。

## 独立极值检验

把 0…T 划成半单位网格，用相邻节点的差分约束和量程建线性规划，直接最大/最小化梯形积分。整数端点、整数斜率上限 1 和整数边界保证包络的转折均在半整数网上。重放以下 Python 片段即可复核。

```python
from random import Random
from scipy.optimize import linprog
from slewbound import solve
rng = Random(94071)
for _ in range(40):
    T = rng.randint(4, 10)
    a, b = rng.randint(-2, 2), rng.randint(-2, 2)
    n = 2*T + 1
    constraints = []
    for j in range(n-1):
        row = [0]*n
        row[j:j+2] = [1, -1]
        constraints.extend([row, [-x for x in row]])
    box = [(a,a)] + [(-2,2)]*(n-2) + [(b,b)]
    weights = [.25] + [.5]*(n-2) + [.25]
    actual = solve([(0,a),(T,b)], -2, 2, 1)
    for sign, key in [(1,'lower'), (-1,'upper')]:
        lp = linprog([sign*x for x in weights], A_ub=constraints,
                     b_ub=[.5]*len(constraints), bounds=box)
        assert lp.success and abs(sign*lp.fun-float(actual[key])) < 1e-9
```

40 段、80 个极值一致。另取读数 (0,−1/2)、(4,1/2)，量程 [−1,1]、L=1，得到上下界 −11/4 和 11/4。上下包络均触及量程，手算最大面积为 4−(1.5²+0.5²)/2=11/4，最小面积由反射得到。

**判断**　支持 H1–H3 在其前提下的覆盖、删除观测后区间不收窄和最坏绝对误差结果。物理量程、变化率上限、读数和时钟误差需要在实际设备上另行验证。点估计在近天花板一族的平均表现不能从最坏误差保证推出。
