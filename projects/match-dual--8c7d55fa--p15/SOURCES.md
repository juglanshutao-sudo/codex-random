# 外部参照、用途与权利

以下四项于 2026-12-02 查阅。运行数据中仅公开 4×4 矩阵来自外部。两个实验室班次、成本和故障记录皆为演示创作。

| 实际查阅内容 | 采用与差异 |
| --- | --- |
| Google OR-Tools 的成本表、结果段和不兼容任务章节 | 将原文的 16 个数及行列次序转录成 JSON，资源与任务用字符串命名，公开目标 265 作固定验收值。本项目另外提供可独立验算的对偶势或 Hall 集。[Linear Sum Assignment Solver](https://developers.google.com/optimization/assignment/linear_assignment) |
| SciPy 手册的返回值、矩形语义与算法说明 | 以 `scipy.optimize.linear_sum_assignment` 的独立 Jonker–Volgenant 实现作对照。它在高矩阵可只覆盖列，故对照脚本另核对每行均获配。在对照的有限整数范围内，转成浮点可精确表示。大整数另用排列基线核对。[linear_sum_assignment](https://docs.scipy.org/doc/scipy/reference/generated/scipy.optimize.linear_sum_assignment.html) |
| 《Algorithms for Competitive Programming》的势、紧边和逐行增广推导 | 以可行势提供下界，树外最小松弛决定势更新。实现直接用原矩阵的缺边，树无法扩展就输出原图 Hall 缺集，并用行最小值处理负成本。本文档、代码与证明表述由项目自行编写。[Hungarian algorithm](https://cp-algorithms.com/graph/hungarian-algorithm.html) |
| 莱斯布里奇大学开放教材 §16.3，定理 16.3.3 | 采用集合并集的严格基数缺额作为不可行见证。教材讨论不同代表系统。本检查器从任务名映射回原成本矩阵，重算整个并集再核对集合大小。[Systems of distinct representatives](https://opentext.uleth.ca/Combinatorics/sect_Latin-squares-SDR.html) |

本项目自行编写的程序、文档及创作示例采用 [MIT 许可证](LICENSE)。Google Developers 的成本表与公开目标在其页面内容的 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 授权下引用。改动为 JSON 序列化与增加行列名称。Google 发布的代码示例另有其授权，本项目仅转录表中数据。其他参照作品的权利归各自作者。本项目通过公开算例复现、合成班次实操与可复核计算记录展示用途，目前没有来自实际实验室的部署数据。
