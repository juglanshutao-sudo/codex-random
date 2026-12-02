# 远端交付回执

16 个项目均已合入默认分支。全仓索引在本次合入时收录 1,024 个项目，本批占其中 16 个。两个分支均使用普通快进推送，并在推送后重新获取远端对象。

| 记录 | 可核查的对象 |
|---|---|
| 初次占用登记序号 962–977 | [共同登记事务 8804b674](https://github.com/juglanshutao-sudo/codex-random/commit/8804b674be2a11279cc50d47afd3b5829dd894b3) |
| 源码、素材、元数据与独审定版 | [测试提交 c8f5874b](https://github.com/juglanshutao-sudo/codex-random/commit/c8f5874bf3e9a3806f45cfa6985bc3ae45c50e39) |
| 固定源码的测试结果及项目表 | [工作分支提交 0432cc47](https://github.com/juglanshutao-sudo/codex-random/commit/0432cc47d8fee1137943ad87d1aa6093c20b8ba2) |
| 全部成品和完整索引的主分支版本 | [主分支提交 6f40cb3c](https://github.com/juglanshutao-sudo/codex-random/commit/6f40cb3cab9993491a087ec821aa1299ae896d67) |
| 16 份 completed 状态、项目归属与测试摘要 | [登记快照 120c4a83](https://github.com/juglanshutao-sudo/codex-random/tree/120c4a83b365091d55de3d9d3f0ee4dc52420477/registry/20261201-8e47ad13) |

检验使用 Linux 云环境。从测试提交导出 Git 归档，在每个项目独享的临时目录中运行验收入口，并记录退出码及输入文件摘要。摘要按相对路径依次加入路径的 UTF-8 字节、一个零字节和文件内容的 SHA-256 原始字节，再对总串计算 SHA-256。路径按各级名称排序。本地浏览器验收使用环回 HTTP。

远端回读对照了源码快照、主分支中全部 16 棵项目目录树、每项索引和评审入口。312 个项目文件均参与摘要复核。登记中的所有者、槽位、事件序号、交付提交和成品目录逐项相符。每个项目可分别从独立目录运行；依赖、适用条件和命令见其 README。

[项目与体验入口](report.md) · [逐项原始回执](verification.json)
