# 邻域模块树

给出一张最多 128 个顶点的简单无向图，可以询问一组顶点能否缩成一点，读出所有强模块的包含树，并用树中保存的商图恢复每条带标签的边。只需 Python 3.10 或更高版本的标准库。

```bash
python3 -B demo.py
```

演示使用[五院环廊样本](examples/courtyard.json)。图上有三个彼此相通的北楼、两个互不相通的桥端、三个独立命名的院落。北楼整体可以收缩。只取「北一」和「北二」也能收缩，但它与另一个模块「北一」「北三」部分交叠，所以树上只保留三个北楼的整体。跨院选「北一」和「桥甲」时，外部顶点「桥乙」能区分二者。八个顶点收缩成五环后，五环上哪些院落相连仍然决定原图。演示最后调换商边端点，核验器指出多出来的第一条边为「北一」到「东」。[完整运行输出](evidence/v3-demo.txt)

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

各分析命令在标准输出返回 JSON；读取标准输入时用 `-` 代替文件名。若标签以减号开头，使用 `query graph.json -- -label`。查询的三种结果如下。

|状态|在图上如何核验|
|---|---|
|strong|外部顶点全连这组或全不连；两类名单分别在 outside_all、outside_none。任何其他模块与它皆嵌套或分离。|
|weak|外邻域同样一致。overlapping_module 给出部分交叠的具体模块，可以再次 query 验证。|
|nonmodule|splitter 是外部点，从它到 adjacent 有边，到 nonadjacent 无边。|

证书的 vertices 记录标签顺序；叶节点记录 vertex。每个内部节点的 edges 是孩子下标对，从 0 开始；完整商图取 series（串联），无边商图取 parallel（并联），其余合法强模块节点取 prime（素）。[已生成的证书](examples/courtyard.tree.json) 自带重放所需数据。expand 逐层取两侧孩子叶集的笛卡尔积并添加边，检查标签唯一、编号有效、同型退化节点已合并、素商没有非平凡模块。verify 对标签和全部无序顶点对核对，包括双方都无边的点对，允许记录顺序改变。有差异返回退出码 1 和首个差异；输入有错返回退出码 2，错误写到标准错误。有效的 nonmodule 查询仍为退出码 0。

## 查一次改边影响了哪些模块

删去方环 C4 的 0–3 边会得到四点路径。把下列[方环](examples/square.json)和[路径](examples/path4.json)换成自己的两个版本即可比较。也可以把任一版本替换成保存过的树。

```bash
python3 -B canopy.py impact examples/square.json examples/path4.json > impact.json
python3 -B canopy.py apply examples/square.json impact.json > path-again.json
python3 -B canopy.py apply path-again.json impact.json --reverse > square-again.json
```

[这份改边报告](examples/square-to-path.impact.json)列出全部增删边，及三类结构变化。lost 中的 {0,2} 可由外点 3 区分，{1,3} 可由外点 0 区分。若一组旧叶子在新图里仅变为弱模块，报告给出的证据是另一个与它部分交叠的模块。gained 给出新出现的强模块及其在旧图中的证据。changed 保留仍为强模块、但孩子分组或商图发生变化的节点；在此例中串联根变为四叶素根。每个节点列出孩子的真实标签与每条商边，多个编辑可以组成一份报告。

两张图需有相同标签集合。报告以排序后的 Unicode 标签及无向边计算 SHA-256，使不同输入顺序得到相同的结果。正向或反向 apply 都先核对起点指纹，再重算结构报告并检查每条说明，最后输出规范化的目标图。若有人改了 splitter、商边或指纹，重放会报错；指纹用于确认输入状态，报告没有发布者身份签名。

## 原理和规模

默认 structural 求解器在每个诱导子图先求连通分量，再求补图连通分量。若分出多块，它们就是并联或串联节点的孩子。若图和补图都连通，极大真强模块组成的商图为素图。此时两点属于同一块，当且仅当包含二者的最小模块为当前点集的真子集。固定一个代表点，按此判据吸收整个同类，接着递归分解各块。

最小模块包由两点起步。把当前成员与首个成员的邻接掩码异或，差异处仍在外部的点必须并入；每个新成员只需展开一次。任何包含起点对的模块都必须吸收每个区分点。停止时外点都对整个包邻接一致，故所得是最小模块。若要检查一个商图是否为素图，只需判定是否有点对拥有真包，因为每个非平凡真模块都包含这样的点对。重开证书时使用这条判据。

保留 V1 的 `decompose --solver exact` 作 16 阶以内的穷举对照。它逐一筛除具有外部区分点的集合，对留下的模块再检查与各点对最小包的交叠。如果模块 N 与 M 部分交叠，从交集取 a，从 N 去掉 M 后取 b，这一对的最小包也与 M 部分交叠。因此有限的点对包足以判强。两个求解器导出相同的证书格式。

实现上限为 128 个顶点。在固定宽度的位集操作模型下，结构算法在 k 点节点最多考察 O(k²) 个点对，每个点对至多处理 O(k) 个成员；把各层相加得到保守 O(n⁴) 上界。穷举版仍访问 2ⁿ−1 个子集。边界实例的分解、序列化后重开与展开分别计时；结果来自同一机器单次运行。[逐例规模测量与外部实现对照](evidence/v3-scale.csv) · [参考与差距](REFERENCES.md)

## 复验

```bash
python3 -B evidence/oracle.py
python3 -B -m unittest -v
python3 -B evidence/run_checks.py > repeat.csv
diff -u evidence/v1-corpus.csv repeat.csv
python3 -B evidence/run_checks.py --stress
python3 -B evidence/scaling.py
```

直接集合枚举 oracle 与主实现分开，不读取点对包或树。0 至 5 阶的全部 1,100 张带标签图共有 32,767 个非空候选，另对 80 张固定种子 6 至 10 阶图检查 31,664 个候选。在这些样本上，强模块集合、弱模块交叠见证、外部点见证及带标签重放全部通过。16 阶的五个边界用例另以已知树根和节点数检查；K₈,₈ 加查两侧划分，交替阈值图逐层核对 15 层嵌套。有限样本的结果只适用于对应样本。[逐图原始记录](evidence/v1-corpus.csv) · [13 项测试输出](evidence/v3-tests.txt) · [迭代记录](ITERATIONS.md)

独立系统评审还使用 NetworkX atlas 的 1,253 个小图及固定版本的外部线性算法。改版后，本项目在八张 17 至 128 阶图上另行运行同一外部算法，核对所有具名模块和每个商图。四顶点全部 384 种单边编辑同时通过独立集合 oracle 和双向重放。[独立复核及问题闭环](REVIEW.md)

[发布版本的独立验收与复验命令](ACCEPTANCE.md)
