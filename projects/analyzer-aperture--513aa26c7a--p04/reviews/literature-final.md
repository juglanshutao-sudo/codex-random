# P04 文献与问题终审

20261202-513aa26c7a/P04，独立审查 /root/lit，冻结提交 `82e4d3744c63ada289196be8ae8d328a8f681f84`。37 个冻结文件经 blob ID 校验。Debian 13 x86-64、CPython 3.12.14、NumPy 2.3.5。

**终审通过。** 在理想线检偏器与已知、独立同方差高斯噪声假设下，新增模型适配检验、二维椭圆零信号检验与方向区间能回答不同的问题。检测出非零分量仍可能观察到显著模型失配，或有很宽的方位区间。README 已明确这些量的解释条件。

- 重跑 V1：旋转等间隔设计 18° 后，平均配对损失差为 5.50×10⁻¹⁶；两个物理轴重复曝光得到秩 2、空 Stokes 估计。零真值的 12000 个复本中，原圆门限分别通过 600 次与 153 次，方向 MAE 均留空。
- 独立使用标准四角，读数 [40,25,10,25]、σ=1，得 Q=30、U=0、协方差 2I。95% 圆到原点的切线半宽用 arcsin 求得 3.3130°；程序的轴向区间从 176.6870° 跨零到 3.3130°，总宽 6.6260°。加正交扰动 [+8,−8,+8,−8] 后，保持拟合分量，残差平方和为 256。σ=1 时 χ²₁=256、上尾约 1.28×10⁻⁵⁷，同时椭圆仍排除零；σ=0 时报告精确模型不相容、方向区间为空。再用四次同角及读数 [1,3,1,3]，检出秩 1、χ²₃=4、p=0.261464，与独立闭式尾概率一致。
- 换种子 905、每个方案 15,000 组、真偏振度零，从 `noise.csv` 与设计矩阵独立重建所有估计。均匀角的椭圆／圆均通过 775 次，窄角分别为 778／216 次。两组给出的真实角 MAE 均为空。窄角椭圆检验的假阳性约 5.19%，圆门限在长短轴差大时更保守。

在项目目录依次执行 `python -B reviews/literature-probe.py .`、`python -B reviews/literature-final-probe.py`、`python -B -m unittest -q`。独立断言及作者 12 项回归均通过。这里使用模拟读数与代数检验，未测真实台架、检偏角定位误差、曝光相关噪声或仪器消光比。[原始输出](literature-final-output.txt) · [新增探针](literature-final-probe.py)

pypolar 的理想 Mueller 矩阵首行支持所用算子，S3 在四次观测中不可辨；polanalyser 的四方向通道与 Stokes 变量说明了实际测量背景。椭圆覆盖率需要正确的噪声模型及满秩设计。[pypolar](https://pypolar.readthedocs.io/en/latest/06-Mueller-Matrices.html) · [polanalyser](https://github.com/elerac/polanalyser) · [NumPy 最小二乘](https://numpy.org/doc/stable/reference/generated/numpy.linalg.lstsq.html)
