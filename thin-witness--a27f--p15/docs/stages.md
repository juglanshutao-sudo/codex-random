# 开发与复验记录

以下四个阶段均含实质改动。作者 /root/p15 在本地 Linux、Python 3.12 执行。/root/method 独立核查源文件、命令、参考库及记录篡改。阶段清单记录当时的文件摘要。

| 阶段 | 目标、改动与版本 | 实际运行与结果 | 后续处理 |
| --- | --- | --- | --- |
| V0 | 用独立小脚本检验并行删点是否会丢失整个连通分量，以孤立 2×2 为反例。 | `python evidence/spike.py`。朴素 Zhang–Suen 第一阶段删除全部 4 点，Guo–Hall 留 1 点。[原始输出](../evidence/v0.txt) | 选用 Guo–Hall，后续逐阶段计数。 |
| V1 | 实现 P1/P4、完整二阶段细化、外部白背景、行区间见证与成对落盘。 | `python thinwitness.py examples/typeproof.pbm NEW_DIR`。21×11 夹具由 93 点细化为 38 点。9 项单测通过，涵盖全部 3×3 图以及既定几何形状。[原始见证](../evidence/typeproof/witness.json) · [测试](../evidence/v1-tests.txt) | 审查员针对输入摘要口径提出可复现的问题。V1 初审提交为 `1f687d780981fb8bcc80d6e56646ce4d72c462fc`。 |
| V2 | 复现审查发现，区分规范像素摘要与实际文件字节摘要，见证升级为 schema 2。 | `python -B -m unittest -v`。10 项通过，内容等价的 P1/P4 具有不同文件摘要、相同规范像素摘要与逐轮删除。[测试](../evidence/v2-tests.txt) · [独立复验](review.md) | 将文件关联验证扩展到逐阶段删除顺序与已保存的骨架。 |
| V3 | 加入重放与帧检查。重放器从源图重算候选，验证区间、计数、固定点及落盘字节。以 scikit-image 对几何结果做方向对齐实验，并用独立库核对拓扑与 PBM 解码。 | `python -B -m unittest -v` 共 14 项通过。样例、512 个 3×3 图和 64 个随机图与方向对齐的参考逐点相等。独立审查员在保持全部计数和最终骨架的条件下交换两次删除，重放器定位首个错误子阶段。[测试](../evidence/v3-tests.txt) · [实验](../evidence/comparison.txt) · [帧](../evidence/demo.txt) | 核心验收已通过。方向优先级影响骨架像素坐标，适用条件及独立实测范围写入 README。 |

V0 至 V2 的摘要清单反映历史阶段；`evidence/typeproof/` 留存 V1 schema 1 输出。当前可直接重放的包位于 `evidence/result/`，其摘要由 V3 清单记录。
