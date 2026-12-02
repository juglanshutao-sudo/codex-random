# 执行环境与调度

批次 `20261201-68f0cdf3` 在独立 Git clone 上执行。初始 main 为 `36bfbe02b95d71303c9b3cf0722eaac99f820d70`，工作区及暂存区干净。共同登记分支最初读到 `f5cb816e8870627a5ab1d28a53dbbf7b78515d86`。历史树的 63 个根目录均有 README；`history-snapshot.json` 绑定来源提交和每份说明的 blob。旧作品目录内的局部规则只适用于其自身，此批不修改它们。

源码、登记和历史抽样各有独立目录。主智能体是本批唯一 Git 写入者；子任务只写项目专属目录。协作工具当前容纳主智能体与最多六个同时活动的子任务。首波真实任务为 `/root/p01` 至 `/root/p06`。四项研究分别需要问题与已有工作、方法与实现、复现与反例三方检查。每次评审只读取目标、固定源码版本与必要证据；作者接收问题并修改，再交独立复验。

环境为 Linux x86-64、Python 3.12.14、Chromium 156、FFmpeg 7.1.5，有 NumPy、SciPy、Pillow、scikit-learn、fontTools、Playwright、Git、GCC、Go 及约 30 GiB 空间。按命令授权访问网络。Python 中未检测到 pytest，单元验证可用 unittest。未使用付费模型或实体实验仪器。交互设计参照 codex-designer 的 `feat/codex-wish-native`，源版本 `8485e3bc873d5c6395afc0cfbcbae52560ca8ce3`。
