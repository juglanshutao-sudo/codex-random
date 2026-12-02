# Facet envelope · 晶面消失在哪个能量比？

在二维 Wulff 构造中，一条能量约束可以切出有限长度的晶面，也可以只接触一个顶点，甚至完全离开边界。本实验把各方向的支撑线、实际出现的晶面和随能量变化的边长放在同一个实验台。适用于已有方向边能数据或学习平衡晶形的材料科学学生。

## 运行和体验

从本目录运行：

```bash
python -m http.server 8000 --bind 127.0.0.1
```

打开 <http://127.0.0.1:8000/>。选择 Diagonal 后把倍率从 0.50 拉到 1.70。开始时橙色四边给出菱形；在约 0.707107 处，四条绿色轴向边开始出现；超过约 1.414214 后只见绿色正方形。下方曲线给出当前所选族占总周长的比例。编辑方向表可换成自己的任意有向法线组，应用无效输入时保留上一幅有效结果。图形会随轮廓自动缩放，图内标尺显示当前单位，数值面积可用于跨输入比较。

![桌面操作后，倍率 1.15 时仍可见八个晶面](evidence/v1/desktop.png)

数值入口需要 Node 18+。输入文件使用 JSON 数组，每项给出度数 angle、正能量 energy 和晶族标签 family。倍率只乘在选定族上。

```bash
node cli.mjs shape examples/square.json
node cli.mjs sweep examples/square.json Diagonal 0.5 1.7 48
node check.mjs
python v0/probe.py
python -m pip install -r requirements.txt
python reproduce.py --out /tmp/facet-results-v1
```

当前示例原始面积为 3.3137085，八边都参与。shape 输出逆时针顶点、各有向约束对应的边长及端点、面积与周长。重复同向等能约束的边长归属输入中第一个，较松约束计零。sweep 对闭区间等距取样，返回每个倍率的面积、边数、活动索引、所选族与总边长，并在活动集合有变化的采样区间内二分定位首次变化。单个区间可能有多个事件，见能力边界。

## 模型与证据

令 λ=1，按正能量 γᵢ 形成支撑半平面 nᵢ·x ≤ γᵢ。程序以每条支撑线为局部坐标轴，将其他约束化为沿切向直线参数的上下界。区间长于相对阈值时即为一个晶面，无须人为添加边界框。由原点和各边构成的三角形累加得到面积 ½ΣγᵢLᵢ。固定面积比较可将所有点和长度乘以 √(目标面积/当前面积)。没有给出能量到长度的物理比例时 u 是模型相对长度单位。

- [预注册问题、条件和反驳阈值](docs/protocol.md)。两个阈值分别检验轴向晶面的出现和对角晶面的退出。
- [解析样本与误差](evidence/v1/analytic.json)、[100 组输入及独立 Qhull 结果](evidence/v1/random-cases.json)、[环境与最大误差](evidence/v1/summary.json)。两临界位置误差均小于 4.1×10⁻¹¹；随机样本最大相对面积误差 1.78×10⁻¹⁵，所有预设指标通过。只对以上样本及其输入分布作此结论。
- [V0 和 V1 记录](docs/stages.md)、[四种视觉方向](docs/design.md)、[移动端实测截图](evidence/v1/mobile.png)、[形态 JSON](evidence/example-shape.json)、[扫描 JSON](evidence/example-sweep.json)。
- 可另装 Python playwright 和系统 Chromium，再运行 `python capture.py --out /tmp/facet-browser` 自动启动本机临时端口，完成键盘滑尺、无效输入和恢复测试并拍摄两种屏宽。网页运行无需网络第三方资源。代码、合成样本与图像均为本项目生成，不包含第三方数据。科学依赖仅用于独立复核，NumPy、SciPy 使用 BSD 许可。

## 参照与差距

三项参照均于 2026-12-02 实际读取。

1. Wang 等在 Fig. 2 与方法部分说明低对称晶体的一对反向边可以有不同能量，某些能量的变更只平移形态。我们保留有向法线，加入 γ′ᵢ=γᵢ+nᵢ·t 的不变量实验。给定支撑能量才是本工具的起点；未实现从带状样品、三角片和 DFT 反求能量。[开放全文](https://pmc.ncbi.nlm.nih.gov/articles/PMC10766541/)
2. WulffPack 论文描述对偶凸包构造与按晶族分析面积。此处转为二维边长及其周长占比，采用逐方向直线区间算法。研究差距是三维粒子、晶体对称展开和原子模型尚未涵盖。[作者团队论文页](https://materialsmodeling.org/publications/2020-WulffPack-A-Python-package-for-Wulff-constructions/)
3. SciPy HalfspaceIntersection 要求 A·x+b≤0 和一个严格内点。γ>0 让原点直接满足条件。独立基线使用 Qhull 半空间交点及 ConvexHull 面积，再按边中点到支撑线的距离归属每条边，可检出本实现约束符号或顶点错误。[SciPy 文档](https://docs.scipy.org/doc/scipy/reference/generated/scipy.spatial.HalfspaceIntersection.html)

## 能力边界

模型采用离散的方向集合和热力学平衡假设。实验未校准真实材料的能量、热涨落或动力学生长。法线最大循环角隙必须比 180° 至少小 1e−9°；方向数为 3–64，能量为 1e−100 到 1e100，组内比值至多 1e10。叉积阈值 1e−12 处理平行约束，长度阈值是局部支撑坐标尺度的 1e−11。极瘦或差异更小的特征可能被当作零长。V1 扫描依赖网格；“未检测到转变”仅表示采样端点的活动集合相同。拟深化方向是对任意单族线性扫描枚举三条支撑共点的候选临界倍率，检验固定网格遗漏的狭窄相区。
