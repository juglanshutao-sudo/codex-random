# CF Lens 独立验收

先在 NetCDF 原码域判断缺测，再缩放并签出可复查的样点报告。独立扫描实际 3,869,000 个气温格点，篡改报告可检出。

验收范围与复验命令见[项目首页](../../README.md)。V3 实现与证据固定于 [f3acc51b60](https://github.com/juglanshutao-sudo/codex-random/commit/f3acc51b6072461c028a220166e521252b306ae3)。批次另从该代码快照解包执行了[发布回归](../../../_lab/batches/20261201-a93e6c/verification/P08.txt)。

| 职责 | 独立评审者 | 首次发现 | 最终回归 | 原始输出 |
|---|---|---|---|---|
| 使用与实现 | /root/review_tools | [初审](independent-v1.md) | [终审](independent-final.md) · [8eee21612d](https://github.com/juglanshutao-sudo/codex-random/commit/8eee21612d80bb1057ba4fe1d1b66f6faa219474) | [初审](independent-v1.txt) · [终审](independent-final.txt) |

[批次交付报告](../../../_lab/batches/20261201-a93e6c/report.md)
