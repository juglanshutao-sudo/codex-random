# Graft Table 独立验收

选骰、转枝和每季签约共同决定果园收益。40 个同种对局的两条路线取得 28 胜、10 负、2 平；同一 IndexedDB 事务比较并保存版本，两个标签同时落子只写入一手。 [下载可操作版本](https://github.com/juglanshutao-sudo/codex-random/raw/refs/heads/main/_lab/batches/20261201-a93e6c/downloads/graft-table.zip) · [实际运行截图](../../evidence/v3/desktop.png)

验收范围与复验命令见[项目首页](../../README.md)。V3.1 实现与证据固定于 [bf8320526e](https://github.com/juglanshutao-sudo/codex-random/commit/bf8320526e6711fcfdca7a6f999106e547afa811)。批次另从该代码快照解包执行了[发布回归](../../../_lab/batches/20261201-a93e6c/verification/P16.txt)。

| 职责 | 独立评审者 | 首次发现 | 最终回归 | 原始输出 |
|---|---|---|---|---|
| 使用与实现 | /root/visual_c | [初审](independent-v1.md) | [终审](independent-final.md) · [bf8320526e](https://github.com/juglanshutao-sudo/codex-random/commit/bf8320526e6711fcfdca7a6f999106e547afa811) | [初审](independent-v1.txt) · [终审](independent-final.txt) |

[V1 独立截图盲审](blind-v1.md)

V3 的短程对局通过，后来的双标签压力实验推翻了当时对并发保存的判断。最终结果以新版回归为准。[V3 首次终审和实玩](independent-v3.md) · [原对局终局截图](independent-orchard.png) · [新版实玩终局](independent-final-orchard.png) · [独立持续写入实验](storage-study/README.md)

[批次交付报告](../../../_lab/batches/20261201-a93e6c/report.md)
