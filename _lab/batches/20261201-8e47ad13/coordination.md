# 工作空间与登记回执

| 项目 | 依据 |
|---|---|
| 说明书 | 读取 main 初始提交 36bfbe02b95d71303c9b3cf0722eaac99f820d70 的根目录 Markdown，执行正文 0–15，查阅附录 C 的阶段、登记和审查模板。 |
| 环境 | 隔离的 Linux 云工作区。编译/运行环境包含 Python、Node、GCC、FFmpeg、Chromium。研究用 Python、SQLite、NumPy 等的具体版本见各实验记录。 |
| 仓库边界 | 初始独立 checkout 工作树与暂存区均干净；当时目录内无适用于本批的根 AGENTS.md。公共索引复用交付期间在先整合的 _lab/catalog/build.py。 |
| 分支 | lab/coordination 独立 worktree，仅写 registry/20261201-8e47ad13；lab/20261201-8e47ad13 保存作者源码与证据；另用整合 worktree 基于最新 main 合入、重新生成全部项目索引。 |
| 并发冲突 | 本地登记尝试 404924c 推送时被远端的先行事务拒绝，未作为有效登记。随后重新读取新增记录，改选 GTFS/AIFF/GHCN 等碰撞课题并重算事件序号。 |
| 唯一事务 | 基线 f29746685b1db2eae748337470ead722441ac367；事务 98c739bd7b424dddb73f2a20a236f8eb；序号 962–977；接纳提交 8804b674be2a11279cc50d47afd3b5829dd894b3。成功后 fetch 核对全部 16 项的目录树对象。 |
| 设计依据 | 实际读取 codex-designer 的 feat/codex-wish-native 分支，检出 8485e3bc873d5c6395afc0cfbcbae52560ca8ce3；有视觉作品的负责人按类型提供图像和真实审查。 |
| 独立评审 | 四项研究均已派发 /root/research_l（文献与范围）、/root/research_m（实现与公平基线）、/root/research_r（反例与独立复现）。每项报告记录实际检查版本和输出。普通作品由其他实际子任务独立执行检查。 |
| 实现协作 | 根智能体负责登记、版本绑定、整合及独立运行，并参与 P02 的输入验证、八种检查点设置及 P03 的单箱精确概率扩展。相关项目的独立结论由未参加实现的评审者给出。 |

执行日期与登记 ID 使用 UTC。打开 [批次项目表](report.md) 查看实际状态。针对任何一项可在仓库根目录运行 `python3 _lab/batches/20261201-8e47ad13/verify_batch.py P02`，程序把项目复制到临时目录后重跑其验收入口，返回退出状态和精确文件摘要。各项目自己的 README 另有体验或重新生成原始数据的命令。
