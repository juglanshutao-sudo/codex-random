# 邻域模块树

给出一张最多 16 个顶点的简单无向图，可以询问一组顶点能否缩成一点，读出所有强模块的包含树，并用树中保存的商图恢复每条带标签的边。只需 Python 3.10 或更高版本的标准库。

```bash
python3 -B demo.py
```

演示使用[五院环廊样本](examples/courtyard.json)。图上有三个彼此相通的北楼、两个互不相通的桥端、三个独立命名的院落。北楼整体可以收缩。只取「北一」和「北二」也能收缩，但它与另一个模块「北一」「北三」部分交叠，所以树上只保留三个北楼的整体。跨院选「北一」和「桥甲」时，外部顶点「桥乙」能区分二者。八个顶点收缩成五环后，五环上哪些院落相连仍然决定原图。演示最后调换商边端点，核验器指出多出来的第一条边为「北一」到「东」。[完整运行输出](evidence/v1-demo.txt)

## 在自己的图上操作

图文件用 UTF-8 JSON。显式列出孤立顶点，标签为非空且互异的 Unicode 字符串。每条无向边只写一次。顶点顺序决定商图孩子编号和见证的选择。空图允许，证书根为 null。查询接受非空顶点集。

```json
{"vertices":["1","2","旁"],"edges":[["1","2"]]}
```

```bash
python3 -B canopy.py query examples/courtyard.json 北一 北二
python3 -B canopy.py query examples/courtyard.json 北一 桥甲
python3 -B canopy.py decompose examples/courtyard.json > tree.json
python3 -B canopy.py expand tree.json > restored.json
python3 -B canopy.py verify examples/courtyard.json tree.json
python3 -B canopy.py decompose examples/bad-duplicate.json
```

前三个分析命令在标准输出返回 JSON；读取标准输入时用 `-` 代替文件名。若标签以减号开头，使用 `query graph.json -- -label`。查询的三种结果如下。

|状态|在图上如何核验|
|---|---|
|strong|外部顶点全连这组或全不连；两类名单分别在 outside_all、outside_none。任何其他模块与它皆嵌套或分离。|
|weak|外邻域同样一致。overlapping_module 给出部分交叠的具体模块，可以再次 query 验证。|
|nonmodule|splitter 是外部点，从它到 adjacent 有边，到 nonadjacent 无边。|

证书的 vertices 记录标签顺序；叶节点记录 vertex。每个内部节点的 edges 是孩子下标对，从 0 开始；完整商图取 series（串联），无边商图取 parallel（并联），其余合法强模块节点取 prime（素）。[已生成的证书](examples/courtyard.tree.json) 自带重放所需数据。expand 逐层取两侧孩子叶集的笛卡尔积并添加边，检查标签唯一、编号有效、同型退化节点已合并、素商没有非平凡模块。verify 对标签和全部无序顶点对核对，包括双方都无边的点对，允许记录顺序改变。有差异返回退出码 1 和首个差异；输入有错返回退出码 2，错误写到标准错误。有效的 nonmodule 查询仍为退出码 0。

## 原理和规模

对每个非空子集 M 扫描外部顶点。一个顶点只连接 M 中的一部分便是反例。计算每对顶点的最小模块包时，从两点开始，把能区分当前集合的外部点逐一加入。任何包含当前集合的模块都必须吸收该点；过程停止时集合已是模块，故得到最小包。

若模块 N 与 M 部分交叠，从其交集取 a，从 N 去掉 M 后取 b。这一对的最小包包含 a、b 且包含于 N，所以仍排除 M 去掉 N 中的所有顶点，也与 M 部分交叠。于是只需检查至多 n(n−1)/2 个点对包，就可判定 M 是否强。按包含关系为每个强模块选择最小真超集作为父节点；两个不相交的模块之间只能全连或全不连，从各取一个代表即可提取商边。

核心仍逐个访问 2ⁿ−1 个候选。按 16 位掩码操作计，保守时间上界为 O(n²·2ⁿ+n⁴)，树本身至多 2n−1 个节点。素商验证也可能枚举全部子集。大图应使用可扩展的分解实现。这里给出的速度只描述本机一次边界运行。[边界测量](evidence/v1-stress.csv) · [参考实现与差距](REFERENCES.md)

## 复验

```bash
python3 -B evidence/oracle.py
python3 -B -m unittest -v
python3 -B evidence/run_checks.py > repeat.csv
diff -u evidence/v1-corpus.csv repeat.csv
python3 -B evidence/run_checks.py --stress
```

直接集合枚举 oracle 与主实现分开，不读取点对包或树。0 至 5 阶的全部 1,100 张带标签图共有 32,767 个非空候选，另对 80 张固定种子 6 至 10 阶图检查 31,664 个候选。在这些样本上，强模块集合、弱模块交叠见证、外部点见证及带标签重放全部通过。16 阶的五个边界用例另以已知树根和节点数检查；K₈,₈ 加查两侧划分，交替阈值图逐层核对 15 层嵌套。有限样本的结果只适用于对应样本。[逐图原始记录](evidence/v1-corpus.csv) · [测试输出](evidence/v1-tests.txt) · [迭代记录](ITERATIONS.md)
