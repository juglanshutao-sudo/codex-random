# 半边验面台 · Hemisphere Topology

给网格处理学习者、建模导出流程维护者的离线检查器。把一个 OBJ 或索引面表交给它，可以找到漏面留下的边界、共边过多的面和错误焊接的顶点。合法曲面会得到定向证书或一条可逐边验证的冲突回路。

## 用一个真实模型开始

需要 Python 3.10+ 标准库，实测 CPython 3.12.14。从本目录执行：

```sh
python -B hemisphere.py examples/szilassi.obj --require closed-orientable
python -B hemisphere.py examples/pinched.obj
python -B hemisphere.py examples/mobius.json
python -B hemisphere.py examples/szilassi.obj --json -o my-audit.json
```

Inkscape 自带的 Szilassi 多面体由七个六边形组成。第一条命令得到一个无边界的可定向分量，14 顶点、21 边、7 面，χ = 0，亏格 1。运行下面的实操会复制这个模型，删除第 18 行的一片面，然后在另一副本中反转同一面。前者出现一圈六条边；后者给出唯一需要反转的面 0 和 OBJ 第 18 行。脚本还会保存、重开夹点诊断，验证原文件摘要。

```sh
python -B evidence/workflow.py
```

[完整命令与实测输出](evidence/cli-v1.txt) · [真实模型报告](evidence/szilassi-report.json)

## 怎么看报告

- 所有面和顶点 ID 都从 0 开始。对于 OBJ，顶点 ID 加 1 是文件内的绝对顶点序号，`face_lines[面ID]` 是可直接跳转的文件行号。面不作三角剖分。
- 用顶点相连定义表面的连通分量；`edge_connected_sheets` 另列经公共边相连的面组。两片面共用一个角时可以同时看见它们的接触和分离的局部扇。
- `bad_edges` 给出关联三片及以上面的边与全部面 ID。`bad_vertices` 给出顶点、link 连通块所属面、度 1 的邻点和分支处的邻点与度。路径和环都是合法扇。平行的两条 link 弧可构成一个环。
- `duplicate_face_groups` 按循环移位和反向后相同的面环分组。本工具约定每种面环只能录入一次，这类组需要先消歧。`manifold` 表示分量通过边、顶点及重复面检查。
- `boundary_edges` 保存仅出现一次的边。合法曲面的 `boundary_loops` 逐圈列出有序顶点，末项重复起点；每圈从最小顶点向两个邻点中较小的方向出发。这个方向只用于稳定复核。
- `flip_faces` 是可重播的定向证书。反转列出的每片面后，每条内部边上的两条半边方向相反。连通可定向分量有两套整体相反的解，输出翻转数较少者，同数时保留最小面 ID 的输入绕序。整面绕序都已一致时返回空表。
- `conflict_cycle` 的每步包含相邻两面的 ID、公共边及所需异或值。沿闭路把这些值异或，1 意味着起点不得不同时取两个方向。Möbius 示例返回这样的五步闭路，同时仍有可遍历的一圈边界。
- `chi` 始终是当前录入细胞的 V−E+F，可用于核对计数。合格、连通、可定向分量上 `genus=(2−边界圈数−chi)/2`。非流形分量的 `orientable`、`boundary_loops` 和 `genus` 为 null；不可定向曲面的 `genus` 为 null。孤立顶点单列为含两端的区间，不参与分量计数或亏格。

## 复验一份现成的报告

```sh
python -B hemisphere.py examples/szilassi.obj --verify evidence/szilassi-report.json
python -B hemisphere.py examples/szilassi.obj --verify my-audit.json --require closed-orientable
python -B evidence/verify_workflow.py
```

`--verify` 接受 V1 及以后写出的 `hemisphere/1` JSON。核验器独立读取输入面环：用面间并查集还原连通分量、依据共享径向边还原顶点扇、用面环的无向边集找副本。它逐边应用报告给出的翻转，或检查闭路的相邻面、端点及每步异或值，并核对每条边界边是否恰好出现一次。计数、χ、亏格、坏点面组、孤立顶点区间和 OBJ 行号也会检查。核验器不调用分析器和奇偶求解器；等效的整分量反向或边界圈反向仍能通过。

在真实模型旧报告中虚报「仅反转面 2」，核验会指出内部边 (3, 9) 两侧方向重复。在 Möbius 带报告中改掉闭路奇偶值或漏掉整圈边界，核验分别报告错误步骤或缺失的 10 条边。通过时可加 `--json` 得到机读摘要。这里验证的是原输入的拓扑声明。坐标移动但组合关系及行号不变时，同一证书仍适用。[修改前后的实录](evidence/verify-v3.txt)

## 输入与退出状态

JSON 接受面环数组或对象，例如：

```json
{"vertices":[[0,0],[1,0],[1,1],[0,1]],"faces":[[0,1,2],[2,0,3]]}
```

面的首尾隐式闭合。每片面至少三个不同的非负整数索引，所有顶点在该环只出现一次。对象可用 `vertex_count` 替换坐标表。两者同时指定时数量须一致。两者均省略时按最大索引加一推断顶点总数。坐标支持 2、3、4 维有限数，仅用于输入验证。JSON 整数保持精确类型，小数按十进制读取，超出二进制双精度范围的有限坐标也可审计；解析范围受 Python 的整数字面量长度及 Decimal 指数范围约束。先创建新的报告名；`-o` 会拒绝覆盖已有文件。可用 `--format obj|json` 覆盖后缀，配合输入名 `-` 从标准输入读取。

OBJ 支持 `v x y z [w]`、`vt`、`vn`、四种常见 `f` 引用形式、负相对索引、注释和分组/材质声明。坐标使用 ASCII 有符号十进制，可带小数点或 e/E 指数；数字下划线、NaN、Infinity 均会报错。索引基于当前行前已声明的对应条目。未知指令、点线几何、续行和扩展顶点色会给出错误。在编辑器中修正报告所指的行后可重跑。没有几何焊接、相交或面积检查；重复坐标的不同索引表示不同顶点。本报告不能判定三维模型是否可打印或外法线朝向。

|返回码|含义|
|---|---|
|0|报告已生成；若指定条件，所有面分量通过|
|1|证书与输入不符，或报告已生成但`--require manifold\|orientable\|closed-orientable` 未满足（含没有任何面）|
|2|输入、选项或输出路径有误，参看标准错误|

默认只报告。存在孤立顶点时，条件针对有面的支撑集判定，可在 JSON 中另行检查 `unused_vertex_count`。人读摘要可能缩短长序列，JSON 保留完整证书。

## 机制、验收与复现

`surface.py` 为每个面建立有向半边，每个顶点的每个角贡献一条 link 弧。每条双关联边在对偶图上生成一个翻转异或约束。广度优先搜索保存父边，遇到矛盾时用两条树路径与冲突边构造证书。坏分量保留原始诊断，与它无接触的好分量仍可算亏格。总半边数 H 下，建立关联和主要遍历在字典均摊条件下为 O(H)，确定性排序合计可到 O(H log H)，内存 O(H)（含输出）。JSON 的未使用顶点区间支持稀疏索引。

```sh
python -B -m unittest discover -s tests -v
python -B tests/oracle.py
python -B tests/scale.py
python -B evidence/v0_probe.py
```

测试有磁盘、圆柱、四面体、环面、穿孔环面、Möbius 带、夹点、三面共边、重复面和局部平行弧。重标顶点、调换面顺序和绕序后重新核对不变量，并直接从输入边复算证书。独立小规模判据用有理数相对边界矩阵的核维数判定可定向性，穷举五个有标签顶点上 1,023 种非空三角形子集，另测闭射影平面。规模脚本构造 12,288 个四边形的环面。耗时随机器和解释器变化。[判据输出](evidence/oracle-v1.txt) · [规模运行](evidence/scale-v1.txt) · [V3 全部 18 项用例](evidence/tests-v3.txt) · [1,024 份证书复验](evidence/oracle-v3.txt)

## 参照与取舍

1. Geometry Central 将边界圈表示为配有外侧半边的独立元素，不增加实际面数。本程序同样分开记录边界圈与面数，利用无向边界遍历支持 Möbius 带。[Boundaries](https://geometry-central.net/surface/surface_mesh/boundaries/)
2. CGAL 的 polygon soup 修复流程可以复制点以解开非流形，提供非流形顶点与顶点 link 的连通块回调。本程序保留输入索引与全部涉及的面，让学习者在编辑源文件前逐处验证。[Polygon Mesh Repair](https://doc.cgal.org/latest/PMP_Mesh_repair/)
3. libigl 的 Mesh Statistics 用三角形/四边形的邻点数评估网格规则程度。Szilassi 模型的三个相邻面依然能形成合法顶点，本程序检查 link 的路径/环结构。面积、角度质量属于几何度量。[libigl Tutorial](https://libigl.github.io/tutorial/#mesh-statistics)

原始模型 `examples/szilassi.obj` 来自 Debian Inkscape 1.4-6 的 `/usr/share/inkscape/extensions/Poly3DObjects/szilassi.obj`，保留原字节，SHA-256 见 CLI 记录。同目录保留该包的版权通知和 GPL 正文。其余示例、工具和检验脚本为本项目原创，使用系统 Python、unittest 及标准库，无外部服务。[版权通知](examples/INKSCAPE-COPYRIGHT.txt) · [GPL](examples/INKSCAPE-GPL.txt)

负责人 `/root/p16`，目录 `hemisphere-topology--60acf055--p16`。V1 的两项输入审查问题已修正，V3 已通过[独立复验](REVIEW.md)。[阶段记录](iterations.md)
