# 方法与实现独立初审

评审人 /root/research_methods，2026-12-02 UTC。版本 f8637cbe2dc1930c0a4065cb5dd2dfa02cf599bc，项目 23 个冻结文件的 blob 哈希已核对；在 /tmp/c42-method-frozen 独立运行。Linux x86_64、CPython 3.12.14、NumPy 2.3.5、SciPy 1.17.0、OPENBLAS_NUM_THREADS=1。未参与项目研发。

## 结论与复算

模型比较的是排序后的两个最低模态在两组矩阵上的平面。七个扰动方向谱范数相同，遍历全部 δ、g、方向组合；域内结果无需抽样显著性。转角和投影差交叉检查、可交换标签消融、确切重根识别与已登记命题一致。ScaLAPACK 的外隙思想和 Bindel 的残差分隔界有明确的 3×3 表达式；SciPy 的角度与投影范数检查是合适的数值参照。扫描结果可复现，自定义量纲尺度上的残差界需修正。

```sh
export OPENBLAS_NUM_THREADS=1
python -B controls.py
python -B experiment.py sweep ../p04-run
cmp results/scan/grid.csv ../p04-run/grid.csv
```

2,268 行逐字节一致，最大投影恒等残差 9.992007221626409e−16，未屏蔽样点。降序谱 [1,0,2] 经 case 入口返回 2 及 `spectrum must be nondecreasing`。

## V2 应验收的修正

用公开 case 入口对同一正交旋转改变量纲：

```sh
python -c 'import json;open("../tiny.json","w").write(json.dumps({"spectrum":[1e-200,2e-200,3e-200],"rotation":{"plane":"23","degrees":30}}))'
python -B experiment.py case ../tiny.json
```

实际输出 plane_deg=29.999999999999996、projector_norm=.4999999999999999、separation=9.999999999999997e−201，但 base_residual_fro=0 且 sin_bound=0。此时角度满足可分辨掩码且 d>0；给出的上界小于实测正弦。尺度取 1 时，同一实验残差 .5、分隔 1、上界 .5。尺度取 1e−160 时上界已变为 .49999721678792447，低于实际 .5000000000000002。原因是 Frobenius 范数直接对很小的元素求平方后求和。建议安全缩放后求范数或使用稳定的 scaled-sum-of-squares；对极小谱使用缩放前后及 `sin_bound + tolerance >= projector_norm` 的回归检验。验收包括比例 1、1e−160、1e−200 的旋转，保持标准 2,268 行的结论，允许正常舍入差。

## V3 深化

对项目报告首个 5° 超限的网格区间，在方向端点用已给的 2/tan(10°) 作对照，在中间方向用独立求根或特征多项式自适应定位。保持平面不可识别和不发生超限的样本可见，以免将阈值看成任意矩阵方向下的全局最早边界。
