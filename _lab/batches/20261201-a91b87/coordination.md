# 登记回执

2026-12-01 UTC 在默认分支 36bfbe02b95d71303c9b3cf0722eaac99f820d70 上建立独立工作分支，另用 worktree 串行写入 lab/coordination。读取 63 个历史作品的目录与总览，查询其他批的登记、机制与公共索引维护声明。多个并发登记先被接纳，首轮在 09dea4d 和后续基线上推送遭遇非快进拒绝。每次重新读取远端，重新检查新增与变更题目，从已接纳最大序号分配。

本批登记事务 63f27772ad4149f9a7a57f8339f032c5；基线 15bf115d05566c5fac4233ae74b35d79c1280163，远端提交 de5bb92c65d7f569d4ace66361596e8025c6cbd0。回读远端、列出 P01—P16 并比对 16 份 JSON 全文，一致。首轮登记序号 417—432。项目变动按新的事件序号记录。

[共同登记](https://github.com/juglanshutao-sudo/codex-random/tree/lab/coordination/registry/20261201-a91b87)

## 登记后的交叉复核

P07 由 /root/p03 对照较早的 shapeledger，确认两者交付有实质区别。P07 从仅存的 SHP 重建可部署的二进制索引，要求 OGR 随机读取、失败保护和原文件不变。P14 由 /root/p04 对照先登记项目 delta-choir，确认两者均使用带重数的双侧联接差量与事务快照。原序号 430 已归档为 replaced；新题弱键堆实验机在最新登记上取得序号 593，复核提交 65b26c1eea4dfba07276fd4fc93ad1bd94adecd2。研究对象改为弱键及条件可达性的最小不动点，须以单遍错误与不可达强环作反例。

## 工作分支交付回执

16 项验收提交为 `9b662f935363d92e4a759ad368bcffe660424b6d`。推送后按远端引用重新获取，逐一核对了 16 个项目的目录树、各自的 README、元数据、展示文件及评审入口，以及批次报告和公共索引。全部一致。

[验收提交](https://github.com/juglanshutao-sudo/codex-random/commit/9b662f935363d92e4a759ad368bcffe660424b6d) · [交付 PR #7](https://github.com/juglanshutao-sudo/codex-random/pull/7) · [当前批次分支](https://github.com/juglanshutao-sudo/codex-random/tree/lab/20261201-a91b87)

创建 PR 后发现另一批次已更新公共目录。本批在工作分支吸收主分支 `82a19a18`，由现行生成器重新生成两份索引。后续整合若再遇到目录冲突，可在最新基线上运行 `python3 -B _lab/catalog/build.py` 和 `python3 -B _lab/catalog/build.py --check`，逐条核对其他团队记录后按正常 PR 流程合入。
