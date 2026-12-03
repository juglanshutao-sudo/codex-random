# 闭圈乘法

两叠图都留下相同的三条连线，为什么只有左边要乘 δ？沿红圈走一圈，它从未接触上端或下端。这个小型 Temperley–Lieb 图代数引擎把每次叠放拆成可复走的边序列。

![两词的完整叠图，左式的接缝标出一个闭圈](examples/first.svg)

## 试算

从项目目录运行，Python 3.10+，仅用标准库。第一条命令复现上图，第二条交换两个生成元，可看到外部配对也会变化。

```sh
python -B loop.py --n 3 --left 'e1 e1' --right 'e1 e2 e1'
python -B loop.py --n 3 --left 'e1 e2' --right 'e2 e1'
```

每个生成元 eᵢ 把顶行 i、i+1 两点连起来，底行同样连接，其余点垂直贯穿。第一个因子放在最上方，随后依次往下叠。空词用 `--left ''` 输入。省略 `--right` 即可只计算一个乘积。

第一题中，左式第 2 步的记录是 `M1 —U3→ M2 —L1→ M1`。U3 是上图的第三条弧，L1 是下图的第一条弧，虽然端点相同，仍是两条独立的边。右式第 2 步的一条通路从 T3 沿 M3、M2、M1 走到 B1；下一步重新接到 B3。两词的系数分别为 δ 和 1。[完整终端输出](evidence/first.txt)

## 自选因子和接缝

JSON 对象含整数 `n`、因子数组 `left`，另可含 `right`。每个因子可用字符串 `"e1"` 或恰好 n 对端点的数组表示，二者可混排。T1、T2…和 B1、B2…均从纸面左边开始编号。沿外框检查交错时，顺序是 T1…Tn、Bn…B1。每点必须恰用一次。

```json
{"n":2,"left":["e1",[["T2","T1"],["B1","B2"]]],"right":["e1"]}
```

```sh
python -B loop.py --input examples/two-loops.json
python -B loop.py --input examples/long-loop.json
python -B loop.py --input examples/first.json --json > certificate.json
python -m json.tool certificate.json
python -B loop.py --input examples/crossing.json
```

| 可更改的例题 | 可复核的观察 |
|---|---|
| [第一题](examples/first.json) | 两词的 δ 指数差 1，配对相同 |
| [双圈](examples/two-loops.json) | 同一接缝产生两圈，各含两条边 |
| [长圈](examples/long-loop.json) | 四个接缝点围成一圈，贡献一个 δ |
| [交叉](examples/crossing.json) | 两条贯穿线交换位置，程序指明左式第 1 个因子交叉，以状态 2 退出 |

JSON 证书按每个词的 `steps` 记录规整后的上下图、通路、闭圈和逐步结果。`upper` 与 `lower` 的数组位置从 1 起分别对应 U 和 L 的边号。T/M/B 是这一步的上外边界、接缝及下外边界。上图为上一步化简的基图，初值为单位图。重走第 j 条边时，查看 `vertices[j]` 和 `vertices[j+1]`；其端点应与 `edges[j]` 指向的弧一致（JSON 数组下标从 0 起）。上图的 B 和下图的 T 在粘合后均读作 M。

## 算法与适用边界

矩形边界沿顺时针展开，成对弧在该顺序中必须满足括号嵌套。叠放把两层变为一个含 3n 个点、2n 条带编号边的多重图。外端度数为一，接缝点度数为二。因此每个分量或者是两外端间的路径，或者是完全在接缝内的圈。先走外端路径，再扫描接缝上未用的边，逐步计入圈数。最终单项为 δᵏ 乘规范基图。ℤ[δ] 上，两式相等恰好要求基图和 k 都相同。

宽度 1–64，每式最多 256 个因子。模型只处理单项、平面配对和通用参数。比如将 δ 专门取为 1 时，第一题两个值会重合，通用比较仍报告不等。程序保存完整步骤供查看。每次复合扫描 O(n) 条边，规范配对排序 O(n log n)，长度 m 的词所需证书空间 O(mn)。引擎源码见 [algebra.py](algebra.py)，输入输出见 [loop.py](loop.py)。

## 重现校验

```sh
python -B v0_probe.py
python -B -m unittest -v
python -B verify.py --out rebuilt
```

V0 在四个手写接缝预言上保存了边索引及顶点路线，其中两条同端点弧必须完整走一来一回。[V0 原始输出](evidence/v0.jsonl)

V1 的枚举器先产生全部完美配对，再用端点交错测试排除交叉。宽度 1、2、3、4 分别得 1、2、5、14 个基图，与 Catalan 公式一致。全部 226 个二图乘积逐边回放，2,878 个三图乘积分别按两种括号计算，并和一次性连好全部四行点的并查集结果比较。比较同时包含外部配对和总 δ 次数。有限穷举覆盖上述阶数。生成元关系、交叉拒绝、非交换次序、宽度端点和 CLI 证书另有测试。[校验汇总](evidence/checks.json) · [用例运行记录](evidence/tests.txt) · [校验源码](verify.py)

原始索引见 [basis.json](evidence/basis.json)；各宽度内的基图编号从 0 起，端点 0…n−1 为顶行，n…2n−1 为底行。二图表记录输出、圈数及各圈边数，三图表保存三种算法的逐例结果。复现生成的文件可按字节比对。[二图表](evidence/products.csv) · [三图表](evidence/triples.csv)

## 实查参照

- SageMath 的 `TemperleyLiebAlgebra` 文档在整数多项式环上给出二阶基图 b 的平方与五次方，`AbstractPartitionDiagram.compose` 另列出配对及移除圈数。这里以 e₁⁵ 的 δ 次数 4 复核该实例，并为每个圈补全具体边号。[SageMath 图代数手册](https://doc.sagemath.org/html/en/reference/combinat/sage/combinat/diagram_algebras.html#sage.combinat.diagram_algebras.TemperleyLiebAlgebra)
- Boyd 与 Hepworth 在第 2 节将图从左至右连接，并把每个封闭分量换成参数 a。他们图示的通路与闭圈可随纸面转向而保留。本项目选择上下叠放，以生成元次序测试固定阅读方向。[The homology of the Temperley–Lieb algebras](https://msp.org/gt/2024/28-3/gt-v28-n3-p11-s.pdf#page=12)
- Ernst、Hastings 与 Salmon 的图 9–12 给定闭圈值、平方、远距交换及相邻吸收。文中 Aₙ 对应 n+1 股，本项目 n 直接数端点列。验证据此在宽度 4 同时检查 e₁e₃、e₃e₁ 及所有相邻三项。[Factorization of Temperley–Lieb diagrams](https://msp.org/involve/2017/10-1/involve-v10-n1-p07-s.pdf)
- OEIS A000108 把圆周上 2n 点无交叉配对作为 Catalan 数的一种解释。此计数只判定枚举规模，因此另对乘积采用独立连通分量算法。[OEIS A000108](https://oeis.org/A000108)

[立项与验收](DESIGN.md) · [迭代记录](HISTORY.md)

## 重开证书并定位错误

```sh
python -B check_certificate.py examples/first.certificate.json --input examples/first.json
python -B -m unittest -v test_certificate
```

检查器直接读取已保存的路线，核对每步 2n 条具名边是否恰好走一次，检查起止点、累计指数与最终判断。只给证书可检查内部一致性，另给 `--input` 可与手头的原题逐因子核对。试着在证书副本删除左式第二步的闭圈路线，错误会定位到该步漏走的 U3 和 L1。成功状态为 0，校验失败为 2。[示范证书](examples/first.certificate.json) · [验真器](check_certificate.py) · [V2 运行记录](evidence/v2.txt)
