# 工作环境与版本约定

启动基线 main 为 36bfbe02b95d71303c9b3cf0722eaac99f820d70。使用 /workspace 下的新稀疏克隆，登记工作树隔离。初次填充索引后工作分支与基线一致。唯一历史 AGENTS.md 位于 paimon-star-cruise 内，本批不写该目录。历史基线有 63 个顶层作品目录，附 research/history.json 的逐项 README blob 可重查来源。根 README 含手工介绍，整合时保留。

Linux 云端，Python 3.12.14、Node 24.22.3、Git 2.56.1、GNU C、Go、Chromium、Playwright、NumPy、SciPy、Pillow、FFmpeg 可用；未使用实体实验设备。实际并发预算为主智能体和六名子智能体。子任务在不同目录使用同一工作区，负责人和评审可读取同一版本。主智能体单独处理 Git 写入。

规范为根目录 v3.0 正文 0–15，登记按第 3 节在 lab/coordination 分支的本批目录中写入。项目元数据与批次表分开记录阶段、审查与远端版本。视觉方法来源为 codex-designer 的 feat/codex-wish-native 分支，使用的设计分支提交为 `8485e3bc873d5c6395afc0cfbcbae52560ca8ce3`。两项游戏的盲评、浏览器操作序列和运行截图，可从各自的独立审查入口查阅。
