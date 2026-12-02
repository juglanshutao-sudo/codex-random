# Ink Neighbor 独立验收

给手写数字加拒答阈值，逐格查看像素贡献。相同门槛下两种模型均回答 319 张干净图，线性模型错 6 张、1-NN 错 1 张。 [下载可操作版本](https://github.com/juglanshutao-sudo/codex-random/raw/refs/heads/main/_lab/batches/20261201-a93e6c/downloads/ink-neighbor.zip) · [实际运行截图](../../evidence/v3/desktop.png)

验收范围与复验命令见[项目首页](../../README.md)。V3 实现与证据固定于 [3767496048](https://github.com/juglanshutao-sudo/codex-random/commit/3767496048182aa7f4aa88e3e286e2ca3dd2beb7)。批次另从该代码快照解包执行了[发布回归](../../../_lab/batches/20261201-a93e6c/verification/P12.txt)。

| 职责 | 独立评审者 | 首次发现 | 最终回归 | 原始输出 |
|---|---|---|---|---|
| 使用与实现 | /root/visual_b | [初审](independent-v1.md) | [终审](independent-final.md) · [3767496048](https://github.com/juglanshutao-sudo/codex-random/commit/3767496048182aa7f4aa88e3e286e2ca3dd2beb7) | [初审](independent-v1.txt) · [终审](independent-final.txt) |

[V1 独立截图盲审](blind-v1.md)

[批次交付报告](../../../_lab/batches/20261201-a93e6c/report.md)
