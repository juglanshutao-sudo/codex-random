# P02 方法与实现独立评审

2026-12-01 UTC，评审人 /root/methods。冻结提交 `2d263364d9d8180bbc0638b1cb31cc735fb6f2f2`。项目 `catenary-bias--228c491e5f--p02`，`cable.py` SHA-256 `f789bddb2abcdcfc9aa598f2f3764c7099f467597961cdda04f85de53997e339`。CPython 3.12.14，高精度交叉检查使用 mpmath 1.3.0。

## 裁决与方法

立项预设的四个垂跨比与三个跨度的 12 个不等式均成立。实际索长均布自重对应悬链线，抛物线近似与精确式对同一垂度及水平分力作比较。水平投影均布载荷另设负对照。读数误差是确定性半宽，端点反演取得最坏相对误差，没有抽样或概率覆盖含义。按比例变换跨度后根一致是无量纲相似律，三个跨度检查实现的量纲处理。真力先按设计垂度反解再正演；正反路径共用 `sag_ratio`，投影负对照也以同一抛物公式来回运算。闭环一致本身不能排除两处公式共有的偏差。

独立采用 50 位双曲余弦和另外的割线根算法，在原始顺序每 61 行抽一行，共 59 行，检查真力和扰动端点相对误差最大 7.23×10⁻¹⁶。全部 12 个交点与高精度根之差均小于 5×10⁻¹⁵。四个不同分辨率的交点为 0.04222519570、0.07238243211、0.09139962927、0.11556987786。

## 反例、影响与验收

取 L=100，w=12，δ/L=0.00010559151962712399。r=0.042、0.043、0.044 的真实程序 D 依次为 −0.0001709630499755273、0、+0.00017085160580948902，`crossings_for` 返回空数组。该扫描器只识别相邻两点严格异号，恰好落在格点上的交点会丢失。四个登记分辨率的 12 个交点均位于网格之间，主裁决保持成立。验收应让此反例返回一次根 0.043，并覆盖左右端点，重建正式扫描时保持原来全部数值。另以受力平衡积分或独立标样检验共享公式的风险。

## 已执行命令及证据

在项目目录执行 `PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest -v` 获 4 项通过。`python3 -B cable.py study --out /tmp/methods-228c491e5f/p02` 导出 3552 行扫描、12 组主检验及 12 个交点。`diff -qr evidence/v1 /tmp/methods-228c491e5f/p02` 返回 0。


## 独立计算的实际命令

在冻结项目目录执行以下命令即可复核独立运算。

```sh
python3 -B - <<'PY'
import csv, math, sys
from pathlib import Path
import mpmath as mp
sys.path.insert(0, str(Path.cwd()))
import cable
mp.mp.dps=50
D=mp.mpf
def force(s,L,w):
    # Independent high-precision force inversion using a dimensionless shape root.
    r=s/L
    root=mp.findroot(lambda z: (mp.cosh(z)-1)/(2*z)-r, (3*r,4.2*r))
    return L*w/(2*root)
maxerr=0
sweep=list(csv.DictReader(open('evidence/v1/sweep.csv')))
for row in sweep[::61]:
    L,w,r,delta=(D(row[q]) for q in ('span_m','weight_N_per_m','design_ratio','resolution_ratio'))
    true,up,down=(force((r+j*delta)*L,L,w) for j in (0,-1,1))
    hp=w*L/(8*r)
    dd=abs(hp/true-1)-max(abs(up/true-1),abs(down/true-1))
    for fld,val in [('true_H_N',true),('H_at_low_sag_N',up),('H_at_high_sag_N',down)]:
        maxerr=max(maxerr, abs(D(row[fld])/val-1))
    assert abs(D(row['difference'])-dd)<D('2e-14')
print('grid sample, maximum relative force error',len(sweep[::61]),float(maxerr))
def diff(r,e):
    h=force(r,D(1),D(1)); hp=1/(8*r)
    return abs(hp/h-1)-max(abs(force(r+j*e,D(1),D(1))/h-1) for j in (-1,1))
for row in csv.DictReader(open('evidence/v1/crossings.csv')):
    e=D(row['resolution_ratio'])
    root=mp.findroot(lambda r: diff(r,e), (D(row['grid_lo']),D(row['grid_hi'])))
    assert abs(root-D(row['root']))<D('5e-15')
    if row['span_m']=='100.0': print(float(e),float(root))
e=0.00010559151962712399
rows=[cable.study_case(100,12,k/1000,e) for k in (42,43,44)]
print('grid zero', [v['difference'] for v in rows], cable.crossings_for(rows,100,12,e))
PY
```
