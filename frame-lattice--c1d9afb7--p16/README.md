# Frame Lattice · 桁架力学实验台

给结构力学学习者的平面铰接桁架求解器。用 JSON 描述杆件、支座和节点载荷，检查每根杆的拉压、每个支点的反力，以及结构何时成为机构。附一项可复现的实验，比较均匀改变材料刚度和压低顶点高度对稳定性诊断的影响。

![偏心三角桁架的杆力图与高度扫描](evidence/v1/load-path.png)

## 第一次运行

在本目录执行以下命令。运行环境为 Python 3.12、NumPy 2.3.5；生成图示另需 Matplotlib。安装依赖可运行 `python -m pip install numpy matplotlib`。

```sh
python lattice.py examples/three_joint.json --case gravity
python lattice.py examples/three_joint.json > report.json
python lattice.py examples/four_bar.json
python lattice.py examples/crossed_panel.json --work east west
python lattice.py examples/floating_parts.json
python -m unittest discover -s tests -v
python benchmark.py > sweep.csv
```

第一种载荷在顶点施加向下 3 kN。左、右支点分别承担 2 和 1 kN，底杆受拉 1.333 kN，顶点下移 0.672 mm。第三条命令演示四杆矩形的水平错动，会在标准错误流给出一个零伸长模态并返回状态 2。成功报告写入标准输出，状态 0。将输入文件名换成 `-` 可从标准输入读取。

## 输入与结果

| 字段 | 约定 |
|---|---|
| `units` | 三种整模单位制。 `m-N-Pa` 的面积单位为 m²，`mm-N-MPa` 的面积为 mm²，`m-kN-kPa` 的面积为 m²。 |
| `nodes` | 节点名到 [x,y] 坐标。x 正向朝右，y 正向朝上。 |
| `members` | 每个杆名对应两个端节点 `nodes`、正弹性模量 `E`、正截面积 `A`。共享坐标的不同节点不会自动连接。 |
| `supports` | 将节点的 `x`、`y` 或 `xy` 位移固定为零。省略的方向自由。 |
| `cases` | 工况名到节点力字典，每个节点力为 [Fx,Fy]。省略的节点力为零。默认返回全部工况，`--case 名称` 可选择其一。 |

输出统一换算为 SI。每杆 `axial_N` 正为拉、负为压，`extension_m` 正为伸长。节点位移为 m，反力为 N，自由方向的支座反力记零。逐工况还给出应变能 J、自由自由度的最大不平衡力 N、总外力残差 N、绕第一个输入节点的总外力矩残差 N·m。浮点残差可非零。

## 双对角杆与两个荷载

运行 `python lattice.py examples/crossed_panel.json --work east west`，取得左右上节点分别加载时两份结果，并比较 F₁·u₂、F₂·u₁ 和杆力乘另一工况伸长的总和。基准模型三项交叉功均约为 −0.160890 J。将两个工况名设为同一个，可以核对外力位移点积与两倍应变能。九个矩形模型还用去掉一根多余杆后的独立力法核对了全部杆力。[推导、面积扫描与运行结果](docs/crossed-panel.md)

## 算法与教学范围

每根杆连接 i、j，相容矩阵 C 中的对应四项是 [−c,−s,c,s]，c、s 为方向余弦。伸长为 Cu；对角矩阵 D 存 EA/L；总刚度为 CᵀDC。在自由列上装配刚度、施加节点力后求解位移。杆力 N=DCu，约束处的反力取 CᵀN−F。

先对自由列 C𝒻 作奇异值分解，以最大奇异值乘矩阵最大维数和机器精度确定数值秩。按杆端连通关系分别检查每个部分，孤立节点各成一组。若浮点数值秩不足，在小分量上用原输入坐标做有理消元；确认存在机构时，顶层保留总秩、缺失自由度数及一个归一化运动模态。报错中的 components 同时列出各部分的节点、杆件、固定方向、秩和各自全部独立的一阶机构（含刚体运动）。modes 中每个 displacement 的最大分量绝对值为 1，max_abs_extension 是用此无量纲形状计算的最大投影残差。符号和基的方向可能因实现而异。精确认定满秩但 SVD 判缺秩时返回病态诊断；超出精确消元预算时返回秩未定。数值满秩时检查自由刚度矩阵的特征值比；条件数超过 10⁸ 提示敏感，刚度比低于或等于自由度数乘机器精度时返回 `ill_conditioned`。全部约束时约定条件数为 1，只需恢复反力。小型课堂模型采用稠密矩阵，规模主要受内存及分解时间限制。

模型假定理想平面铰、节点集中力、线弹性轴向杆和小位移。仅用于教学与数值实验。真实结构的稳定承载力、弯曲、屈曲、连接强度、接触或材料失效均超出模型范围。

[远离原点的平移验证](docs/translation.md) · [极浅双杆的精确秩边界](docs/rank-boundary.md) · [实验协议与结论](docs/protocol.md) · [三个工程参照](docs/references.md) · [阶段与复现记录](docs/stages.md) · [演示原始输出](evidence/v1/three-joint.json)

[独立审查、版本与复验结果](REVIEW.md)
