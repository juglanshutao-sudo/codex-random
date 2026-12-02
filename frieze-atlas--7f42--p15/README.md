# Frieze Atlas · 整数饰带图册

给离散数学课、自学者与数学社团的一套离线命令行工具。输入带有顶点标签的凸多边形三角剖分、顶点三角形计数（quiddity），或一整周期的数字饰带，即可得到另外两种表示。每张图册带有可反向拼合的耳消去证书。打印一页文字就能跟着每一步还原原图。

## 试一张六边形

在本目录运行，需要 Python 3.9 或以上，仅用标准库。下列命令用 Python 3.12.14 环境验证，具体解释器版本见实验记录。

```sh
python3 atlas.py solve examples/hexagon.json -o my-atlas.json
python3 atlas.py verify my-atlas.json
python3 atlas.py show my-atlas.json
python3 atlas.py solve examples/hexagon-quiddity.json -o from-row.json
```

顶点 A 到 F 按顺序连边，最后由 F–A 闭合为六边形。内弦 A–C、C–F、C–E 导出 `[2,1,4,1,2,2]`。B 只属于三角形 ABC，删去 B 后，A 与 C 的计数各减一；下一步才轮到 A。证书倒读时，从 CEF 开始，依次把 D、A、B 接回暴露的边。终端会报告 3 次接耳、30 个行列式均通过。样例 [输入](examples/hexagon.json)、[输出图册](examples/hexagon.atlas.json) 和 [可印文本](examples/hexagon.txt) 均可直接打开。

## 在三角形中找出 34

```sh
python3 atlas.py trace examples/decagon.json F A
```

从 F 看向 A，先标 F 为 0，跟 F 有边相连的 E、G 为 1。三角形 EGH 给出 H=2；沿三角形向前接力，D、I、C、J、B 得到 3、5、8、13、21，最终 A=34。相同的数字在菱形里可由 (13×21−1)/8 算出。换成任意两个原始标签，就能得到这条弦在两个方向上的下标、所需的三角形和数值。[十边形原始数据](examples/decagon.json) · [完整数字推导](examples/decagon-proof.txt)

## 文件和定位

最外层给出 `vertices` 和以下三个字段中的一个。标签是按边界顺序排列的 3–256 个唯一可打印字符串，索引从 0 起。多边形视作凸且按列出的方向绕行。起始顶点固定，保留旋转及镜像引起的标签差异。

| 字段 | 意义 |
| --- | --- |
| `diagonals` | 内弦端点标签对。须有 n−3 条，不可相交、重复、含边界边。三角形输入空表。 |
| `quiddity` | 按顶点顺序列出每点接触的三角形数，须为正整数。 |
| `rows` | 包括上下零边界的 n+1 行，每行 n 个整数。用未错位的储存顺序，详见下节。 |

`solve` 生成版本为 `frieze-atlas/1` 的完整 JSON。`verify` 独立回拼证书并检查对角线、次数、每一个菱形与边界。若证书存在多种合法消去顺序，验证器都可接受。`show` 打印一整周期和按标签列出的耳。每个命令均支持输入 `-` 、输出 `-o PATH`，默认输出至终端。验证失败返回 2，标准错误输出含位置的 JSON；输出文件在全部通过后写入。

```sh
python3 atlas.py solve examples/crossed.json
python3 atlas.py solve examples/broken-quiddity.json
```

前例定位 A–D 和 C–E 交叉。后例虽满足总和 12，在删 A 后遇到相邻的耳，报告无法扣减的邻顶点。修正原始输入后重复运行即可。完整文件实例在 [examples](examples/)。

## 菱形怎么读

设正向跨越 d 条边的弦值为 F[d,i]，弦从 `vertices[i−1]` 出发，结束于 `vertices[i−1+d]`，顶点索引循环。F[0] 是一行 0，F[1] 是一行 1，F[2,i] 恰是第 i 个顶点的次数。三角形的 F[2] 同时也是下边界的一行 1。文件中第 i 列固定，打印时平移单独的行使相邻四数排成菱形。每行的 `[i=…]` 给出最左边的存储列。

```text
                 F[d−1,i+1]
    F[d,i]                     F[d,i+1]
                 F[d+1,i]
```

左右相乘减去上下相乘恒等于 1。已知上方数字，以下方等于“左右积减一”除以上方逐行精确整除。n−1 层回到 1，n 层回到 0。最后一列的右邻绕到第零列，故外边界之间每一层都有 n 个菱形。六边形样例中 d=2、i=1，左右为 1 和 4，上方为 1，求得下方 3。输出全程使用 Python 任意精度整数。

凸多边形的 n−3 条互不相交内弦给出完整剖分，每点三角形数等于关联内弦数加一。有耳时，删掉次数为 1 的点，给两邻点各扣一次，得到小一个顶点的同类问题。终点须为次数均为 1 的三角形。倒读证书时仅允许在当前有向边上添加尚未出现的标签。因此证书同时说明剖分存在并还原其原始标签顺序。

## 对照与验收

| 参照 | 落实到本工具的能力与差距 |
| --- | --- |
| [Conway 与 Coxeter，1973](https://doi.org/10.2307/3615344) | 沿用正整数饰带与剖分的对应。此工具附证书复核具体实例，论文提供一般结果及更多问题。 |
| [Morier-Genoud，2015](https://arxiv.org/abs/1503.05049) | 用相邻行列式复核完整周期；范围限定于经典正整数型，综述还讨论代数、几何和表示理论中的推广。 |
| [Polygon triangulations and frieze patterns](https://karinmja.github.io/integer-friezes/) | 该演示支持点选、扇形和折线剖分。这里以可交换的文件、从一行数字反推和证书回放服务纸笔习题，操作入口为命令行。 |
| [Berkeley Math Circle 讲义](https://mathcircle.berkeley.edu/sites/default/files/archivedocs/2012_2013/lectures/1213lecturespdf/BMC_Adv_Nov6_2012_TriangulationFriezePatterns.pdf) | 讲义把菱形和多边形放进课堂习题；本项目把每个数绑定标签与弦距离，适合核对不同错位方式的答案。 |

验收条件是三入口双向还原、合法相异证书可重放、一个周期的全部菱形与独立三角形加法算法相符、损坏证书或行能定位。测试枚举 n=3…10 的全部 **2,055** 个带标签剖分，其中有 1,430 个十边形，另穷举 n≤8 下所有满足必要次数总和的正整数组合。明细与说明见 [阶段记录](evidence/STAGES.md)。

```sh
python3 -B -m unittest discover -s tests -v
python3 -B evidence/census.py --trials reproduced.csv
```

大图册 JSON 输入限 8 MB，终端每个整数至少占三列，宽多边形宜用文件读取。工具处理一个有固定起点的完整周期，支持范围内的组合逐例验证；穷举只及所列区间。项目目录为 `frieze-atlas--7f42--p15`，负责人为批次 20261201-7f42d6a9 的 P15。实现、样例、文字与测试均为本项目原创，参考作品保留各自版权，使用条款见 [LICENSE](LICENSE)。

[独立审查、发现的问题与复验](reviews/README.md)
