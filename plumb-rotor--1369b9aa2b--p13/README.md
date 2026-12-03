# 校准转台 · Plumb Rotor

桌面夹具转过约四分之一周后，五根标线里哪一根最值得重测？输入转动前后的成对方向，可以得到把参考方向变为实测方向的右手旋转、每条标线的残差，以及剔除该标线对结果的影响。以其余标线拟合的矩阵，还可预测被留出的标线，检查它与台架模型是否一致。随附台架是合成数据，保留了斜杆、铅垂线和不同测量权重。

## 三分钟复现

使用 Python 3.10 或更新版本及 NumPy。进入本目录执行：

```sh
python -m pip install -r requirements.txt
python -B rotor.py examples/fixture.json --leave-one-out
python -B rotor.py examples/collinear.json --json
python -B test_rotor.py
```

[台架输出](evidence/fixture-v3.txt)中，偏置光条残差为 7.05483°，剔除它使拟合姿态移动 0.81589°，为五项中最大。前者度量观测与拟合的偏差，后者度量这一条观测对结果的影响。共线例中两个方向相差 180° 的旋转都能重放标线读数。[共线见证](evidence/ambiguity.json)

## 自己的观测

复制 [台架输入](examples/fixture.json)。每行填唯一字符串 `id`、三维 `reference`、同一条标线在第二坐标系中的 `measured`，以及可选的正 `weight`（默认 1）。向量应具有确定正向，程序逐条单位化，避免标线长短改变测量权重。未知朝向的轴线需要先确定符号。两种坐标系应同为右手系。这里的转动围绕原点，位置、平移和长度都不参与拟合。支持从标准输入读取，使用 `-` 作文件名。错误输入向标准错误输出问题字段，进程退出码为 2。

输出矩阵左乘列向量，即 `measured ≈ R @ reference`。若自己使用行向量，写 `reference @ R.T`。四元数的标量在末尾，顺序为 x、y、z、w；q 与 −q 表示同一旋转。JSON 的 `predicted` 是实测坐标系里的拟合单位方向，`angle_deg` 用度，`weighted_loss` 是每行对总平均损失的贡献。镜像测量只能以正行列式的旋转近似；[镜像样本](examples/mirror.json)恰有多个等价最优旋转。[半周样本](examples/half-turn.json)可以核对近 180° 的约定。[错误样本](examples/invalid.json)可验证零向量提示。

## 如何读谱

设归一化权重为 f，参考单位方向为 r，实测单位方向为 m。损失为 `Σ f·||Rr−m||²/2`。将 `Σ f·m·rᵀ` 写成对称 4×4 四元数矩阵 K 后，损失等于 `1−qᵀKq`。因此数值全局最小值是 `1−λmax(K)`。结果同时用方向残差重新计算实际损失。两个结果可以独立比较，浮点减法可能使理论零值出现约 10⁻¹⁶ 的偏差。

最大与次大特征值之差是 `normalized_gap`。程序使用归一化权重，所以整体乘上相同权值因子保持结果。间隙小于 10⁻⁶ 时标为 `weakly_constrained`。在 64 倍双精度机器 epsilon 范围内归入同一最优子空间（`numerically_tied`），给出第二个旋转及其实际损失。在此阈值下可能包含数学上极接近却不相等的特征值。其余为 `resolved`。阈值用于描述数值几何，没有角度误差概率含义。若任一删前或删后解数值并列，JSON 中角度位移为 null。单条观测剔除后没有剩余方向，JSON 会给出 no_remaining_observations 并保留空结果数组。输入 JSON 的每一层均要求字段名唯一；重复的 measured 等字段会使整份输入被拒绝。

## 验收与边界

[版本记录](iterations.md)给出原型假设和结果。测试覆盖正向旋转约定、单轴歧义见证、弱约束、镜像正行列式约束、与独立 SVD 解的噪声对拍和错误输入。默认拟合与逐条剔除均随样本数线性增加。剔除时按最多 256 个矩阵一组分解。程序对每条标线报告删后拟合对其预测的误差 held_out_angle_deg；删后解数值并列时返回 null。若删去的观测占一半以上权重，使用其余原始权重重建矩阵，避免直接相减时损失全部剩余信息。程序接受成对且已正确对应的方向，不估计观测对应关系或测量协方差。

### 留一诊断的独立对拍

从本目录运行 `OPENBLAS_NUM_THREADS=1 python -B evidence/verify_omissions.py --bench`，输出固定种子下的逐例 SVD 核验及四种规模的三次实际计时。覆盖跨 256 条分组边界、共线、极弱几何、镜像和相差 295 个数量级的权重。[原始结果](evidence/v3-study.json) · [完整台架 JSON](evidence/fixture-v3.json)

## 参考、来源与许可

- SciPy 的 `align_vectors` 文档用含噪向量演示目标函数、权重和最小残差，说明未单位化向量的长度会影响拟合。这里采用单位方向及明确的相对权重，另外报告两条最优解的回代结果。SciPy 的无限权重与协方差估计属于更广的问题。[SciPy Rotation.align_vectors](https://docs.scipy.org/doc/scipy/reference/generated/scipy.spatial.transform.Rotation.align_vectors.html)
- Markley 的两向量研究使用已知参考方向和观测方向确定姿态，并讨论双观测的几何条件。原型用两根接近平行的标线定量检验绕轴扭转灵敏度。本文例子使用桌面台架和合成读数。[Fast Quaternion Attitude Estimation From Two Vector Measurements](https://ntrs.nasa.gov/api/citations/20010068636/downloads/20010068636.pdf)
- Markley 的矩阵法论文描述最优矩阵解和四元数法的联系。主程序用对称特征分解，测试另以带行列式校正的矩阵 SVD 为参照。程序只支持有限且严格为正的观测权重。[Attitude Determination Using Vector Observations](https://www.malcolmdshuster.com/FC_Markley_1993_J_FOAM_JAS_MDSscan.pdf)

本目录的原创程序、文档和台架样例由权利人保留全部依法享有的权利。参考论文、其图表及外部软件遵循各自许可。依赖 NumPy 使用 BSD-3-Clause。
