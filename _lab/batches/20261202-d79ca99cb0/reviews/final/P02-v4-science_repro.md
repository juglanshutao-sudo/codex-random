# P02 V4 最终复验 · 极弱信号与两轮实验排序

独立内部评审 C，2026-12-03 UTC。**判定：通过。** 此前 15 点近仿射反例已按原参数收敛，所得解与 55 位精度独立参照的最大差约 6.36×10⁻¹⁸ 吸光度。V4 与 V3 的主表和敏感性实验没有出现方法排序翻转。改变科学实验参数本身产生的排序翻转仍能复现。

冻结提交 `b725d03af589298e81cd3f30316ee006ad3b3f53`，与上一轮 `a85a4303a732997a87ec83274b98c4311bfe7030` 比较。将文件按该提交的 Git blob 哈希校验后复制到新的临时目录。Python 3.12.14，NumPy 2.3.5，SciPy 1.17.0，mpmath 1.3.0，Linux x86_64。

## 实际运行

以下命令从临时 V4 项目根目录运行。

```sh
python -B -m unittest -v
python -B band_area.py --out ../main && diff -rq results ../main
python -B sensitivity.py --out ../sens && diff -rq sensitivity ../sens
python -B /tmp/d79-reviews/final-repro/p02-extra.py
python -B ../independent.py
```

11 项测试通过，包括强制权重振荡仍应报错的回归。288 条主实验输出及三份 CSV、1,728 条敏感度配对及四份 CSV 均与 V4 归档逐字节相同。再次运行 V3 的审查脚本，三个此前达到 50 次上限的输入均收敛。每个输入均为 `0.1 + a*sin(linspace(0,2π,n))`，λ=10⁵，p=.01；用原始浮点观测逐值转成 55 位精度，直接对原始量级的完整稠密方程独立求解。

|n|a|V4 与高精度参照最大绝对差|V4 基线与输入的最大距离|
|---:|---:|---:|---:|
|15|10⁻¹⁰|6.3571×10⁻¹⁸ 以内|1.31979×10⁻¹⁰|
|51|10⁻¹²|6.5004×10⁻¹⁸ 以内|1.33406×10⁻¹²|
|15|10⁻¹⁴|6.4937×10⁻¹⁸ 以内|1.32117×10⁻¹⁴|

## 结果是否翻转

按两个冻结版本各自的十位有效数字 CSV，以十进制比较。主实验 288 行的绝对面积变化最大 1×10⁻⁸ 吸光度·cm⁻¹，有符号面积误差变化最大 3×10⁻⁸ 个百分点。按谱形、网格分组后，以 10⁻⁶ 个百分点作数值平手界线，4 种方法共 36 次两两中位误差比较，翻转 0 次。

对 1,728 条 V3 敏感性配对逐条重新计算面积绝对百分误差，用既定的 10⁻⁶ 个百分点平手阈值分类。从 V3 到 V4，1,728 条胜负平分类中变化 0 条，27 个设置中变化 0 组。面积最大差 2.2×10⁻⁷ 吸光度·cm⁻¹，各组中位绝对百分误差的最大差 5.6×10⁻⁷ 个百分点。实验内左密分离峰在 λ 为 10⁴/10⁵ 时等波数法仍为 0/64、63/64 胜；边缘峰固定 λ=10⁵，左密/右密网格仍为 64/64、0/64 胜。

## 原 15 点反例的独立复核命令

```sh
python -B - <<'PY'
import mpmath as mp
import numpy as np
from band_area import asls
mp.mp.dps = 55
n = 15
x = 0.1 + 1e-10 * np.sin(np.linspace(0, 2*np.pi, n))
y = mp.matrix([mp.mpf(float(t)) for t in x])
d = mp.matrix(n-2, n)
for i in range(n-2):
    d[i,i], d[i,i+1], d[i,i+2] = 1, -2, 1
K = 100000*d.T*d
w = [mp.mpf(1)]*n
for _ in range(50):
    W = mp.diag(w)
    z = mp.lu_solve(K+W, W*y)
    new = [mp.mpf('0.01') if a>b else mp.mpf('0.99') for a,b in zip(y,z)]
    if w == new:
        break
    w = new
else:
    raise RuntimeError('reference did not converge')
v = asls(x, 1e5, .01)
print(max(abs(mp.mpf(float(a))-b) for a,b in zip(v,z)))
PY
```
