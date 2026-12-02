# 三个参照如何影响实现

2026-12-02 UTC 查阅公开课程、教材和求解器官方文档。只引用文字和方法，算例数值、拓扑输入、脚本和图均为本项目编写。

| 参照 | 可核对的机制 | 本项目采用的设计与差距 |
|---|---|---|
| [Hans Welleman, TU Delft, Slender Structures, slides 7–9](https://icozct.tudelft.nl/TUD_CT/CM5/collegestof/files/part5-matrix-method-element.pdf#page=7) | 从两端轴向位移差得到伸长，用 EA/L 得到轴力，再投影回整体坐标 | 将各杆方向余弦作为相容矩阵的行，同一矩阵可检查零伸长的自由运动。课堂讲义还讨论梁与转角，本项目仅有两个平移自由度。 |
| [F. A. Udoeyo, Structural Analysis, §8.1.2](https://temple.manifoldapp.org/read/structural-analysis/section/936c1221-e29a-431c-99ec-a4c25dc7b700) | 在待测位移处施单位力，通过实载与虚载的杆力积求位移 | 用独立节点平衡公式重算偏心三角形的实载、水平虚载、竖向虚载，逐成员按各自 EA 积分。本项目将该检查自动化到参数扫描。 |
| [OpenSees, Truss Element](https://opensees.github.io/OpenSeesDocumentation/user/manual/model/elements/Truss.html) | 两个节点、截面积、轴向材料；文档明确几何线性并提供 axialForce 与 deformations 记录量 | 本项目直接输入 E、A，同时输出杆力、伸长与反力，保留单位和符号。OpenSees 支持材料对象、动力质量和更多记录方式，此处聚焦线弹性静力。比较依据为文档，未运行 OpenSees 数值对算。 |

Python 和 NumPy 用于求解与实验，Matplotlib 仅用于生成图示。依赖使用各自发布许可证，项目未打包依赖或外部图像。
