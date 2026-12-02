# 迭代与实验记录

## V0 · 旋转下标与空表

2026-12-02。先在 `solver.py` 实现双向删边。核心风险是把暴露环的尾部当成环，或边删边读导致第 i 人次选的末选错一位。先在完整旧表上收集所有接收方的劣后无向边，再统一删除。

用 `PYTHONDONTWRITEBYTECODE=1 python3 experiment.py` 对照 `oracle.py`。独立基线枚举每一种完美配对，逐人列出排在现搭档前的位置，用双向愿望检查稳定性；不导入求解器或复核器。对每个有解输入，具体返回值须在基线全部稳定解中。四人每个成员有 6 种排序，所有 1,296 个输入都测试三种分组，其中 216 个触发旋转，150 个有多解，48 个无解。六人 200 份排序每份枚举 15 个分组，八人 80 份每份枚举 105 个分组。三组均零差异。保留固定种子、计数和 [原始报告](evidence/oracle.json)。结果支持保留此索引约定；较大样本不构成普遍正确性的数学证明。

## V1 · CLI 与独立证书复核

2026-12-02。在 V0 基础上增加 `roomrotor.py` 的三个命令、完整严格偏好与分组校验、开放的 JSON 证书格式。复核器保留原始邻接集合，自行验证每个提议的被拒人以及每次旋转的后继关系、待删边集和终止条件。候选配对检查输出每个阻塞对双方的两个可比较名次。

`examples/two-rotations.json` 与 `examples/no-solution.json` 分别由 `oracle.random_profile(8, 0)`、`oracle.random_profile(8, 36)` 产生，均经历两个旋转。第二份末次删去 0–5、0–7、5–7 三条边，三人同时空表。运行 `python3 roomrotor.py verify examples/no-solution.json evidence/no-solution.certificate.json` 得到 `verified=true, steps_checked=12`。运行 `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -v`，9 项测试全过，其中包括上述 1,576 份排序的证书复核、拒绝篡改、五个阻塞对演示、标准输入和坏输入退出码。环境为 CPython 3.12.14、Linux、标准库。

当前无解验证面向熟悉两阶段算法的读者。对小组提供不依赖 Irving 规则的、逐个配对列反例的解释，将使空表更容易人工交叉复核。大组的运行时限与实际使用延迟还未做基准。
