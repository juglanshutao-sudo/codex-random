# 实验室批次 20261201-993475da

## 登记与分工

主智能体为本会话的 `/root`。独立工作分支为 `lab/20261201-993475da`，正常交付分支为 `main`。目标为 16 项，P01–P04 为四项探索研究。候选的用户行为、核心机制、难点、可证伪点和至少六项备选见 [selection.json](selection.json)。项目负责人任务名按槽位为 `/root/p01` 至 `/root/p16`；实际启动和评审以各项记录为准。

工作区开始时没有项目检出。读取 GitHub 根目录 v3 正文 0–15 和附录 C，在干净的隔离分支上开工。基线 36bfbe02 有 63 个旧作品目录，无根 AGENTS.md。以根 README 和各项目 README 的简短描述建立检索视图，并针对相近机制复查。并发登记期间重新获取共同分支，发现先到的重题后调整了实际选题。远端在 224 个已接纳事件后接纳本批序号 **225–240**，16 项归属逐项读回。[本批共同登记](https://github.com/juglanshutao-sudo/codex-random/tree/09dea4dec9fa3d998c2e36ae3d794a2b6964cf36/registry/20261201-993475da)

宿主上限为 7 个同时运行的智能体，含 1 名主智能体。子任务使用独立上下文，独占项目目录；Git 暂存、提交和公共整合由主智能体串行处理。每个研究项目安排三名不参与实现的评审覆盖来源、方法、复现与反例。普通项目至少一名实际独立评审。界面作品先向评审展示截图和体验目标，随后检查实现和实际操作。

## 环境与复现

实际开发环境为 Linux x86_64、Python 3.12.14、Node.js 24.22.3、Chromium 156、Git 2.56.1、FFmpeg 7.1.5。机器可用 NumPy、SciPy、scikit-learn、Pillow、Playwright、BibTeX 和 Poppler。Parquet 项目的隔离环境另装 PyArrow 26.0.1。图形方法读取 [Codex Designer 原生分支的固定版本](https://github.com/juglanshutao-sudo/codex-designer/tree/8485e3bc873d5c6395afc0cfbcbae52560ca8ce3)。采用原生子任务分波，并借用 Superpowers 的测试、独立审查和交付验证方法。各项目所用依赖、平台与运行命令以项目 README 为准。

公共索引的维护权已经在共同分支登记。复用 c345d13252 团队的 `_lab/catalog/` 入口；本批负责独立项目的规范元数据和本页。目录使用稳定的 `<slug>--993475da--pNN` 形式。没有执行公开部署。

## 阶段记录

| 固定版本 | 槽位 | 已发生的检查 |
| --- | --- | --- |
| [864d26c](https://github.com/juglanshutao-sudo/codex-random/commit/864d26c6623eff7aba84551ccb30f66187b8d600) | P01–P03 | 主智能体重跑单摆 48 组、哈希路由 240 条观测、音频抖动全实验并比较归档。已派发独立研究审查。 |
| [1a97304](https://github.com/juglanshutao-sudo/codex-random/commit/1a97304293c88599b398e2d320c6872906ed9a22) | P04–P05 | 排队的逐客反例复现；PDF 页标顺序用 Poppler 读取，12 页修改前后的栅格化图像逐字节相同。 |
| [2e05f62](https://github.com/juglanshutao-sudo/codex-random/commit/2e05f6245733344443fe5db249db419242562afb) | P06 | 重跑 7 项测试及账本重放，示例的 6 笔事件与 3 笔结算均可核对。 |

共同登记的首波进展已在 [640e6d8](https://github.com/juglanshutao-sudo/codex-random/commit/640e6d8fc015765dce43673a8dbc2dc8468f9f4b) 核对。P07–P09 已启动；P10–P16 保留其登记归属并按实际并发分波启动。此检查点的正式交付数为 0。
