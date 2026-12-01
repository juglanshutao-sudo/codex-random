# 实验记录

## V0：两个结构指标能否给出相反判断

运行 `python mesh.py check`。单链的自然序 B=1、profile=n−1。17 点中心编号星图的 RCM 把最大边跨度从 8 拉大到 15，却把每行左包络累积距离从 44 减到 16。校验也覆盖孤点、多个分量和全序反转下的带宽不变性。可回放输出在 evidence/check.txt。

## V1：预注册实验及摊销测量

运行 `python mesh.py demo --out evidence/demo --save-orders`、`python mesh.py full --out evidence/full`，随后 `python report.py evidence/full`。65 个案例、195 行指标、1365 个计时块。硬件报告 AMD EPYC 9V74，3 MiB 总 L2、32 MiB 共享 L3，未绑定核心、未控制其他任务负载。512² 点向量本身约 2 MiB，不能将该试验解释成单个向量超过 L3 的证据。H1 的六个单元全数达到阈值；H2 在两个尺寸均成立。结果边界包括端点策略、每次都要转回旧坐标的工作流和多次准备的变动。待独立复查。

## 与针对性参照的差距

SciPy 提供通用输入和高效排序，本项目调用指定版本，只涵盖自生成结构。NetworkX 与 Boost 可替换初始点；本实验固定 SciPy 算法，尚未量化起点敏感性。Boost 示例区分正逆置换，本项目保存新至旧索引，并执行逐案例乘积校验。我们直接量化这三份参考均未给出的固定工作负载回本条件。
