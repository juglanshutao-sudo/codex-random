# Degree Witness · 度数见证

给出两组命名顶点各自所需的度数，找出一份同时满足全部度数的简单二部图。不可实现时，可以把矛盾连同原题交给另一个人，用独立校验器复算。

打开[染料与织法的关联矩阵](examples/loom.html)查看 8 条边以及零度的 Undyed。打开[资源不足的反例](examples/bottleneck.html)查看为什么两边总数都是 6，却连不成图。图中一个点表示一条边。

## 运行

需要 Python 3.9+ 标准库。在本目录中运行以下命令。JSON 默认写到终端，使用 `-o` 和 `--sheet` 可分别指定证书与可打印的离线图表文件。

```sh
python3 witness.py examples/loom.json -o my-proof.json --sheet my-sheet.html
python3 verify.py examples/loom.json my-proof.json
python3 witness.py examples/bottleneck.json
python3 verify_all.py
```

成功和不可行都属于有效数学结论，生成器均返回 0。校验器通过时输出 Verified 并返回 0；非法输入或不成立的证书会打印错误，返回非零。

## 编辑和交换题目

```json
{"left":[{"id":"A","degree":1}],"right":[{"id":"A","degree":1}]}
```

两侧的名称各自构成独立命名空间。同一侧的标识必须唯一且由可打印字符组成。数组可空，度数可为零，须为 JSON 非负整数。可使用中文名称。构造器按度数降序、同度按标识的 Unicode 顺序选择，所以调整输入行顺序仍会产生相同的边集。检验器接受其他合法边集及不同的边顺序。

## 为何成立

每条边在两侧各贡献一次，因此总度必须相等。把左侧按度数降序排列，考察前 k 个顶点。右侧度数为 d 的顶点只能向它们贡献 min(k,d) 条边。左侧前 k 项度数和超过这些贡献之和时，输出具体顶点、所需边数与容量。总度相等且全部不等式成立时，Gale–Ryser 定理保证可实现。

构造一行时先取出剩余度数最大的若干个不同右顶点，整行完成后才把仍有余量者放回堆。交换论证保证这样选择可行：若某个可行实现将当前行连到低余量列 b 却漏了更高或相等余量列 a，必有另一行连 a 而未连 b。交换这四格即可保持度数，并让当前行多符合一项贪心选择。

独立校验器只依赖输入格式模块。它读回边集，核对简单性、端点与每个顶点的精确度；对失败证书直接逐项计算容量。构造使用增量直方图检查前缀，再用堆输出边，时间为 O(L log(L+1) + R + E log(R+1))，其中 L、R、E 分别为两侧规模与输出边数。

## 技术参照

- Keller 与 Trotter 的定理 16.12 将零一矩阵可实现性写成分拆的支配关系。这里把每个前缀的容量差展示出来，允许复算第一个矛盾。[Applied Combinatorics §16.5](https://appliedcombinatorics.org/book/s_kitchensink_zero-one-matrices.html)
- Sage 的示例从构造结果再算行列和。我们的独立程序额外核实每条边的名称、唯一性和失败证书。[Sage 整数向量手册](https://doc.sagemath.org/html/en/reference/combinat/sage/combinat/integer_vector.html)
- NetworkX 的二部 Havel–Hakimi 生成器展示了按余度连接的办法，也指出默认图类型允许平行边。本程序以零一关联和精确度数为契约，逐行延迟回堆，先判定再构造。[NetworkX 实现与说明](https://networkx.org/documentation/stable/_modules/networkx/algorithms/bipartite/generators.html)
