# 方程分块 · Equation Blocks

冷却回路有六条方程和六个未知量。压力的两条方程都只涉及同一变量，旁路和回流两个流量却共用一条分流约束。运行一次命令即可看到这两个局部失衡，再沿方块顺序查温度、流量和功耗之间的依赖。

## 在本目录运行

使用 Python 3.10+ 标准库。仓库中保留了 UTF-8 文本、JSON 样例与完整输出。

```sh
python -B run.py examples/cooling-loop.json
python -B run.py examples/coupled-loop.json
python -B run.py examples/cooling-loop.json --json
python -B run.py examples/flow-reference.json
python -B run.py examples/assembled.mtx
python -B run.py examples/assembled.mtx --incidence stored
python -B research/v0.py
python -B verify.py
python -B check_market.py
```

[基础模型输出](evidence/demo.txt) 中，O 有两条压力方程和一个未知量。U 有一条分流方程和两个未知量。B1 给出温度、B2 用温度求流量、B3 同时依赖二者。改动模型为热负荷方程添加流量反馈后，温度和流量合为 2×2 方块，功耗仍然处于下游。查看[改动后输出](evidence/coupled.txt)和[可复核证书](evidence/certificate.json)。

## 输入一套方程

```json
{
  "equations": ["进流", "压差"],
  "unknowns": ["Q", "P"],
  "incidence": [["进流", "Q"], ["压差", "Q"], ["压差", "P"]]
}
```

每一对值表示该方程直接使用该未知量。在两组声明中保留未使用的名字，可诊断孤立量或空方程。一个名称可以在等式与未知量两个命名空间各出现一次。名称为非空可显示字符串。各组内重名、未知字段、重复关联或引用未声明的成员将导致退出码 2。成功退出码为 0。

## 读取 Matrix Market 稀疏矩阵

传入扩展名为 `.mtx` 或 `.mtx.gz` 的 coordinate 文件即可导入。名字 r1、r2 和 c1、c2 直接对应文件的一基行列号。坐标按行列和上下三角约定展开，保留孤立行列。无需先用其他软件转成 JSON。

| 导入口径 | 适用问题 | 原创装配样例实测 |
| --- | --- | --- |
| 默认 `--incidence nonzero` | 当前装配好的矩阵有哪些有效关联？整数和实部、虚部以十进制输入的精确有理数相加，删除恰为零的坐标。 | 8 条记录产生 4 个关联，结构秩 2。 |
| `--incidence stored` | 若已有存储位置未来可取非零，当前稀疏模板能支持怎样的结构？每个列出的位置保留一次。 | 同样 8 条记录产生 6 个关联，结构秩 4。 |

[样例](examples/assembled.mtx)中，第 (2,2) 项的三次贡献恰好相消，第 (4,4) 项存储了负零。第 (4,3) 项的非零量 1e-800 仍计为关联。实际结果见[有效非零](evidence/assembled-nonzero.txt)与[存储位置](evidence/assembled-stored.txt)。JSON 报告的 `matrix_market` 记录记录数、重复数、显式零数、发生非零抵消的坐标数和展开关联数。

支持 general、symmetric、skew-symmetric 和 complex hermitian 的 coordinate 格式。字段可取 pattern、integer、real 或 complex；pattern 仅支持 general 和 symmetric。仅接收压缩存储的下三角部分，斜对称必须省略对角，Hermitian 对角必须为实数。general 可为矩形。重复 pattern 坐标视为同一个位置。注释行以 % 开头。稠密 array 格式、非有限浮点文字和畸形输入均返回退出码 2。精确十进制标量的内部指数支持 ±10000；输入矩阵和显式报告必须能装入内存。

### 与公开稀疏矩阵逐项对照

V2 需先手工生成命名关联 JSON；V3 直接接收 NIST 发布的 BCSSTK01 压缩文件。[公开格式说明](https://math.nist.gov/MatrixMarket/formats.html)规定坐标基数和对称存储约定。本批实际下载校验，48×48 对称矩阵的 224 条存储记录展开为 400 个位置。所有位置与 SciPy 1.17.0 的独立解码逐一相同，两个实现所得结构秩均为 48。本作输出一个 48×48 良定块。[实测日志](evidence/v3-market.txt)

本仓库提供原创装配样例。公开基准文件从原站获取。以下额外核验需要网络以及安装 SciPy 的 Python，常规产品入口和离线验证仅需要标准库。

```sh
curl -fLsS https://math.nist.gov/pub/MatrixMarket2/Harwell-Boeing/bcsstruc1/bcsstk01.mtx.gz -o /tmp/bcsstk01.mtx.gz
python -B check_market.py /tmp/bcsstk01.mtx.gz
python -B run.py /tmp/bcsstk01.mtx.gz --json
```

校验脚本检查解压后的固定 SHA256，再与 SciPy 比较。压缩容器可以重打包。图算法分析的是按所选口径展开的零型，具有相同位置的不同系数会得到相同的结构分块；对称或反对称系数内部的代数约束仍需数值分析。

## 怎样复核

- O 中方程数大于这组方程的全部邻居数。U 中未知量数大于这些未知量的全部邻居方程数。两者给出各自的 Hall 缺陷；具体某一条方程被当前匹配漏掉，只是一种可能配对。
- JSON 的 matching 是互不争用顶点的实际非零位置。minimum_vertex_cover 覆盖每条关联，大小等于 matching 的长度。每条匹配边都消耗一个不同的覆盖顶点。因此任何匹配的大小至多为覆盖的大小，当前两者相等，即同时达到最大匹配和最小覆盖。
- B1、B2 等方块内存在完美匹配。关联的生产者在前、消费者在后；dependencies 保留直接跨块关联的每个原始名字。O 和 U 为结构区域，实际求解良定方块仍以其外部依赖已给定为前提。
- row_order、column_order 给出矩形矩阵行列置换。原输入即可恢复每一个矩阵元素。每个 B 块按配对顺序列出未知量，文本表用 ◆ 标出匹配，× 为其余关联。较大输入默认仅打印分区与依赖。
- 原始建模可能包含代数抵消、不可微点或约束的物理矛盾。结构分析无法确定具体系数下的秩或给出数值解。读者若要修订设备方程，需要知道实际约束或物理守恒关系。

## 可复现实验

V0 的输入和程序在 [research/v0.py](research/v0.py)。一个含三种区域的小图有八个最大匹配。每个匹配的交替可达区域都与穷举得到的可空行列一致，见 [V0 原始输出](evidence/v0.txt)。

V1 增加命名数据入口、矩形分区、良定区匹配收缩与强连通分量、顶点覆盖证书和命令行报告。配套验证穷举涵盖 0 至 3 行、0 至 3 列的全部 689 个模式和 1,344 个最大匹配。另跑两次顺序扰动、七种损坏输入和机器输出读回，见 [V1 运行结果](evidence/v1.txt)。[Pyomo 对照模型](evidence/flow-reference.txt)复现公开的矩形子系统成员。立项难点、参照使用位置、实测差距见[设计承诺](research/intent.md)与[参照记录](research/references.md)。

代码使用增广路径寻找最大匹配，最坏时间为 O(R(E+V))，V 为方程与变量总数。其后图遍历和 SCC 扫描为线性；名称排序、拓扑平局排序和完整证书构造另计。完整报告存放所有非零关联的相关证据。未对超大规模场景作性能承诺。源码、冷却回路数据与可运行脚本由本批独立编写。第三方资料以链接引用；运行不需下载依赖或取得外部许可证。


### V2 局部诊断

在过定与欠定区域内部继续沿关联边找无向连通分量，分别给出该子系统的方程、未知量和差额。孤立行或列会单独出现。列出的一侧及其完整邻集构成可检查的 Hall 缺陷见证。子区属于同一粗区时，用户也能定位两个互不连通的故障。终端用 JSON 数组显示名称，因此空集、名为 `∅` 的变量和含逗号的单个名称都有唯一读法。运行 `python -B check_regions.py` 可复现[独立评审](reviews/p07-v1.md)的分支与显示案例。完整的 689 个小模式也逐个核对了每项局部差额和邻集。[复算记录](evidence/v2-checks.txt)
