# P04 研究初审 · 问题、文献与结论

独立评审甲，2026-12-02。在 `f8637cbe2dc1930c0a4065cb5dd2dfa02cf599bc` 项目树 `98c507e4dc00bfb898c337c950c46ba7d7a6fd44` 的已校验 /tmp 副本检验。Python 3.12.14、NumPy 2.3.5、SciPy 1.17.0，单 BLAS 线程。

ScaLAPACK 指南解释了单个特征向量的邻近谱隙和子空间簇外隙。Bindel 讲义第 3 页以主角、残差、隔离给出扰动分析。SciPy 的返回值按列空间主角从大到小排列，读取 [0] 合适。本项目的正分母 d 使用 A 的第三根与 B 的第二根，直接左乘 A 的第三特征向量即可证所用界。宜保持此处具体的跨谱 d。Weyl 条件可证扰动路径有隙，条件失败只表示此充分判据无法做保证。[ScaLAPACK](https://netlib.org/scalapack/slug/node141.html) · [Bindel](https://www.cs.cornell.edu/courses/cs6210/2019fa/lec/2019-11-04.pdf#page=3) · [SciPy](https://docs.scipy.org/doc/scipy/reference/generated/scipy.linalg.subspace_angles.html)

`python -B experiment.py case examples/mixed.json` 输出第一轴 45.0099259793°、第二轴 45.0099403186°、平面 0.0405142376°，B 求解残差 1.11022514e-16，支持主张。阈值设 90 的 sweep 返回 `invalid experiment: threshold must lie strictly between 0 and 90 degrees`。

## V2 可识别的第一轴被隐藏

```python
from experiment import analyze
m=analyze({'spectrum':[0,2,2],'E':[[0,0,0],[0,0,0],[0,0,0]]})['metrics']
print(m['axis1_deg'],m['axis2_deg'],m['plane_deg'])
```

输出 `None None None`。最低特征值简单，最近邻间距为 2，它的轴在两端唯一且相同，夹角应可读为 0°。第二轴和最低二平面确实不唯一。`eiglab.metrics` 把所有轴绑定给相同的 `axes_ok`，与“有关间隙”的文案及单轴／平面对照的教育目的不符。V2 验收建议分别判定两端各根的最近邻隙，单列簇内指派所需的完整性。此例应为 0°、空、空；精确内重根仍应保留唯一平面。

## V3 区分界的质量与子空间真实变化

令 A=diag(0,1,10)、E=5I，使用同一 analyze 传入对角 E，得到平面 0°、base_residual_fro=7.0710678118654755、sin_bound=1.7677669529663689、weyl_isolated=False。这条界数学上正确但无信息。原因是平移改变所有特征值而保持子空间，当前残差沿簇内方向也可很大。可用此例演示充分界局限，或与 Ritz 残差 AV−V(VᵀAV) 及相应正隔离条件比较；不得替换分子而沿用不相容的分母。验收可在已隔离混合例、纯平移、名次穿越三例列出角、界及可用性，保持现有穿越解释。主结论适用范围限定在三维实对称、按序最低两根及已扫描方向。
