# RootBox · 把近似实根交给别人复验

给定有理系数的二元或三元方形多项式系统及候选坐标，RootBox 给出一个闭有理箱，证明其中恰有一个实根。拿到方程和证书的人只需要独立的 `replay.py` 与 Python 标准库。对重根、粗网格或无法证实的候选，记录保留未判定状态。

## 运行与结果

适用 Python 3.10+；实测 CPython 3.12.14、Linux。工作目录为本项目。

```sh
python3 -B propose.py examples/published.json published.proof.json
python3 -B replay.py examples/published.json published.proof.json
python3 -B replay.py examples/singular.json evidence/singular.proof.json
python3 -B -m unittest discover -s tests -v
python3 -B experiment.py measured
```

首例是 HomotopyContinuation.jl 文档的一组六次、三次曲线。输入中四个候选分别在 A (−1.67142, 0.65521)、B (−0.93690, 0.31228)、C (0.82098, −0.69713)、D (0.89992, −1.24418) 附近。验证器检查四个局部证明，输出 `verified_boxes=4`、`distinct_lower_bound=4`。文档记录该系统有 18 个复解（含四个实解）；此处的四个箱只证明实根数至少为四。两个箱相交时，输出所有相交标签对，并按输入顺序选择一组互不相交的闭箱作为下界。相交本身不能证明两个箱含同一根。

## 输入、证书与退出码

在 `examples/translated.json` 中，每个单项式数组为“系数、变量一指数、变量二指数”，三个变量时追加第三个指数。允许重复项、零多项式、负系数及总次数至 12。系数和候选坐标可用 JSON 整数、带引号的小数、带引号的分数。候选有唯一的 `label` 和与变量顺序相同的 `point`。可选 `neighborhood` 是最大无穷范数距离，默认 1/4，验证器保证整个证明箱都落在该邻域内。修改输入（包括重排候选）后重新生成证书。

`--bits 64` 设 Newton 坐标的二进制定点小数位，范围 2–256。`--steps 8` 允许最多八次 Newton 更新；首个满足条件的箱即保存，因此提高精度不保证箱更窄。全部导数和界均以精确分数计算。证书记录中心、正半径、可逆预条件矩阵、收缩上界 q、映像区间及距离边界的余量。SHA-256 绑定排序键的紧凑 JSON 输入。验证器重算法定字段，不运行搜索。成功重放的退出码 0 也适用于“全部未判定”，自动化应读取 `verified_boxes` 和 `inconclusive`。格式、指纹、矩阵、包含或收缩检验失败时退出码为 2。通过临时文件及重命名保存结果。

## 证明依据

令 B=c+[-r,r]（各坐标半径 rᵢ>0），A 为可逆有理矩阵，T(x)=x−AF(x)。在 B 上逐项区间求导得各 Jᵢⱼ 的包围。记 E 包围 I−AJ(B)，sᵢ=Σⱼ max(|Eᵢⱼ.low|,|Eᵢⱼ.high|)rⱼ。由线段积分，T(B) 包含于以 T(c) 为中心、s 为半径的箱。验证每维 rᵢ−|T(c)ᵢ−cᵢ|−sᵢ>0，再验证 q=maxᵢ sᵢ/rᵢ<1。在半径加权无穷范数下，T 是闭箱到自身的压缩映射。Banach 定理给出唯一不动点，A 可逆使其等价于 F 的零点。闭箱都含有其边界，因此独立计数用严格正间隔。

## 实验、依据与范围

[实验协议](PROTOCOL.md)定义精度、病态族、精确参考根、数值残量基线和失败条件。[逐候选原始数据](evidence/v1/trials.csv)包含所有未判定结果；[汇总](evidence/v1/summary.json)记录位宽和字节数。默认范围限于2、3个实变量，512 项/方程、512 个候选、16 MiB JSON。区间依赖可导致验证失效；固定精度提议器仅在给定邻域中搜索。研究结论局限于列出的确定性条件。

- HomotopyContinuation.jl 能产生复候选并判定实性。这里使用其官方示例的数学方程，并自行通过有限初值网格 Newton 生成四个实候选；只需 Python 即可复验证书。示例无外部软件运行依赖。[官方认证示例](https://www.juliahomotopycontinuation.org/HomotopyContinuation.jl/stable/certification/)
- Breiding、Rose、Timme 的区间算法处理孤立非奇异解。RootBox 采用同类预条件不动点方法，关注小系统的有理证书交换，尚未评估大型复杂系统的吞吐量。[Certifying zeros of polynomial systems using interval arithmetic](https://arxiv.org/abs/2011.05000)
- Hauenstein、Sottile 的 alphaCertified 用 Smale α 理论认证 Newton 收敛和解的性质，支持精确有理数。这里给出几何箱的映像与余量；没有实现 α 理论的判据。[alphaCertified](https://arxiv.org/abs/1011.1091)

所有代码、解析例子、输出和文字均为本项目编写，按 [MIT](LICENSE) 发布；论文、上游文档及软件均仅作引用。负责人为 20261201-7f42d6a9/P14/lead。CLI 无图形界面，数据与重放文件即为演示入口。
