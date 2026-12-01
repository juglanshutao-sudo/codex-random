# 交付回执 · 20261201-2791e7e3

| 核对对象 | 实测结果 |
| --- | --- |
| 已发布代码及评审 | [工作分支交付提交 `7751ca30`](https://github.com/juglanshutao-sudo/codex-random/commit/7751ca306840acb895b819e48ce9e5ea3defad77)，16 个项目各有 V1 与 V3 冻结版本 |
| 正常交付分支 | [main 整合提交 `27d5fef2`](https://github.com/juglanshutao-sudo/codex-random/commit/27d5fef245faa22c92a719f310d7469838282495)，从远端重新获取后，逐项目树与工作分支相同 |
| 全库展示 | 该版本共有 304 项，本批 16 项均显示「已完成」；逐项核对项目元数据 SHA-256、展示、源码、核验及评审入口。[该版索引](https://github.com/juglanshutao-sudo/codex-random/blob/27d5fef245faa22c92a719f310d7469838282495/_lab/catalog/README.md) |
| 共同登记 | [完成回执 `7ec05999`](https://github.com/juglanshutao-sudo/codex-random/tree/7ec05999adb81d5e698dedfab0493d196cd150ec/registry/20261201-2791e7e3)，重新读取 16 份登记，序号 161—176、状态 `completed`、交付提交及各自源码提交相符 |
| 最终打包核验 | 从发布工作树分别拷贝 16 项到临时目录，执行 `python3 _lab/batches/20261201-2791e7e3/verify.py --run`，退出 0。[逐项目命令与输出](acceptance/packaged.log) |

两份可选官方家谱样本已从当前交付树移除。包含原件的 V1 中间提交 `7be6a525` 早于本次来源复核，仍可从既有 Git 历史访问。发布时保留公共分支历史。当前版本的固定上游链接、完整哈希和可选复核方式见[样本说明](../../../kinship-trail--2791--p08/examples/SOURCES.md)。

本批在此结项。需要复查某项时，由其 `project.json` 的 `verified_source_commit` 与 `verified_source_tree` 定位实测内容；每项的 `final_recheck` 保留独立复核命令、问题闭环与适用边界。
