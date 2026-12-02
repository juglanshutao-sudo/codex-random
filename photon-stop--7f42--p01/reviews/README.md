# Photon Stop 独立评审

匹配核宽条件下的预定降误差假设被反驳；宽度失配两组在预定容差内。

此项目负责人为 `/root/p01`。评审者只读实现，修正由批次团队完成。

| 独立任务 | 检查范围 | 记录 |
|---|---|---|
| `/root/review_literature` | 问题、文献和适用范围 | [复现与结论](P01-literature.md) |
| `/root/review_methods` | 方法、实现、对照公平性 | [复现与结论](P01-methods.md) |
| `/root/review_replication` | 独立复现、输入边界与反例 | [复现与结论](P01-replication.md) |

## 修正与复验

有限大权重 PSF 的归一化与超过有符号 64 位范围的总光子计数均可复现错误，修正后原反例通过。拆分稳定性入口核对了主实验边界条件。

归档代码对应提交 [2b2e51fe](https://github.com/juglanshutao-sudo/codex-random/commit/2b2e51fe0de57c4a7e241f453fa7fd253eacadc7)。每份报告另列首次检查及复验的具体版本。
