# 证据、参照及验收约定

立项 P14 面向学习无向图算法的人。教学价值来自判定之后仍可检查的数学证据。2026-12-02 读过以下原始材料，没有开展用户访谈。

| 参照及查看范围 | 观察 | 本项目的比较点 |
| --- | --- | --- |
| [Tarjan 与 Yannakakis，1984，论文摘要](https://doi.org/10.1137/0213035) | 最大基数搜索可用于线性时间弦图判定。 | 逐步公开 MCS 分数、清楚标示消除方向，单独分析生成负证书及复核的额外成本。 |
| [NetworkX 3.5，is_chordal API](https://networkx.org/documentation/networkx-3.5/reference/algorithms/generated/networkx.algorithms.chordal.is_chordal.html) | API 给出布尔值；文档公布一个六顶点正例及 MCS 的团条件。 | 用文档示例作外部输入，以可保存和检验的排列解释同一个判断。 |
| [SageMath，is_chordal 证书文档及示例](https://doc.sagemath.org/html/en/reference/graphs/sage/graphs/generic_graph.html#sage.graphs.generic_graph.GenericGraph.is_chordal) | 正例可依序删除顶点核对其邻域是否为团，Petersen 图示例取到五点诱导环。 | 以独立程序读回两种证书，记录 Petersen 图的实测环长；加入弦图与非弦图并存的分量。 |

**核心风险。** 判断消除序失败的位置可能只给出三点与一条缺边。输出必须扩展为完整无弦环，并能在含弦的长环和多个分量上排除假反例。V0 用独立的子集枚举作判定基线。若试探声称存在环却含相邻边缺失或非相邻弦，或与枚举相悖，即判失败。V1 规定检查 0 到 6 点全部有标号简单图，并用混合分量、外部图例、损坏证书及错误输入跑通 CLI。追赶方向包括稠密图验证开销与大图说明的可读性。
