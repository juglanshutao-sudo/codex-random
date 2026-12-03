# P02 独立复现终审

**通过。** `/root/reproduce` 未参与实现。冻结 `3a6dd83d337805d1ad8734632852b12f24bc6387`，项目树 `449a56e1fa04625fc03d8b62f41ecca6e566167f`。在 Linux x86_64、CPython 3.12.14 下，将 19 个经过 Git blob 校验的文件复制到 `/tmp/b2cf-independent-v3/pps-circuit--b2cf--p02`。

从本评审目录运行 `python -B independent.py P02 /tmp/b2cf-independent-v3/pps-circuit--b2cf--p02`。完整研究四份数据逐字节一致，4 项测试通过；独立圆弧重叠法核对三个清册共 360 个顺序的方差及零概率单位对。原始清册范围 [50,842]，等规模 [0,676]，比例负对照均为零。V1 输入 `python -B pps.py --start 1/0` 已以 2 退出，提示分母非零，无 traceback。

在项目副本运行 `python -B pps.py --shuffle --json ../shuffle.json`，独立穷举六个 ID 的全部 720 个全排列，用规模把每行 ID 展开为 12 个票位。每个排列的整数起点 u=0、1、2、3 分别读取 `tickets[u::4]`，恰有 2,880 个等质量事件。按无序样本汇总后与 JSON 中全部 20 个样本概率相符；按单位对再汇总，15 个联合概率均相符，最小为 1/20。将 20 个样本的 `(HT−54)²` 按质量求和，精确得到 4004/15。该混合设计与仅随机起点的固定顺序设计的区分条件充分。本职责未发现尚待修正项。
