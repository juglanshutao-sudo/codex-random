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

首波进展登记在 [640e6d8](https://github.com/juglanshutao-sudo/codex-random/commit/640e6d8fc015765dce43673a8dbc2dc8468f9f4b)，随后六至九号与余下各项分波写入。16 个项目目录首次共同保存于 [0caa01f](https://github.com/juglanshutao-sudo/codex-random/commit/0caa01fee08ed144fcff45197515eb914bddc45a)，并在 [5546d2a](https://github.com/juglanshutao-sudo/codex-random/commit/5546d2a784e4479e21e94b9d263c1c900ce615fc) 合入 main。当时从 272 项元数据重新生成了全局索引，核对到本批 16 项。该合入点保留了在审状态。

研究初审共有十二份，分别由 `/root/research_sources`、`/root/research_methods`、`/root/research_reproduce` 完成；各人均未参与待评代码的实现。P05–P08 由 `/root/practical_review`、P09/P10/P14 由 `/root/visual_review`、P11–P13 由 `/root/systems_review`、P15/P16 由 `/root/engineering_review` 初审。三款有界面作品分别保留先看截图的盲审及后续操作记录。P11 负责人因用量中断短暂停止；恢复了同一目录，主智能体重新运行模型和测试，源码、图像及计算结果已保存。

## 分项入口

下表指向各项成果与独立评审。此处为分波收尾时的入口，是否达标以随后发布的终验回执为准。

| 槽位 | 项目 | 主要操作或机制 | 实际独立观察 |
| --- | --- | --- | --- |
| P01 | [Pendulum Clock](../../../pendulum-clock--993475da--p01/) | 保辛 Euler、速度 Verlet 与 RK4 比较能量漂移及相位，分析分界轨道附近的误差 | [评审](../../../pendulum-clock--993475da--p01/reviews/replication.md) |
| P02 | [Rendezvous Rings](../../../rendezvous-rings--993475da--p02/) | 比较虚拟节点哈希环与最高随机权重选择的重映射、负载与偏斜 | [评审](../../../rendezvous-rings--993475da--p02/reviews/replication.md) |
| P03 | [Quiet Lattice](../../../quiet-lattice--993475da--p03/) | 对比舍入、非减法 TPDF 与减法均匀抖动，量化频谱线、误差和信号依赖性，分析削波反例 | [评审](../../../quiet-lattice--993475da--p03/reviews/replication.md) |
| P04 | [双列观察站 · Lotline](../../../lotline--993475da--p04/) | 共享随机输入的离散事件排队，合线对比最短可见队列 | [评审](../../../lotline--993475da--p04/reviews/replication.md) |
| P05 | [页标簿 · Folio Map](../../../folio-map--993475da--p05/) | 解码 PDF PageLabels 数字树与分段编号，保留重复标签的全部候选 | [评审](../../../folio-map--993475da--p05/reviews/acceptance.md) |
| P06 | [Settle Sheet](../../../settle-sheet--993475da--p06/) | 有理数配额和确定性最大余数分币；净额守恒及债权债务清算 | [评审](../../../settle-sheet--993475da--p06/reviews/acceptance.md) |
| P07 | [引文行囊 · Bib Portage](../../../bib-portage--993475da--p07/) | 引用闭包、crossref 父链及循环与缺失诊断，按原文保留条目 | [评审](../../../bib-portage--993475da--p07/reviews/acceptance.md) |
| P08 | [Parquet Sieve](../../../parquet-sieve--993475da--p08/) | 解释 Parquet 列块统计的范围和空值计数，保守判定行组，独立全扫描检查和量化跳读 | [评审](../../../parquet-sieve--993475da--p08/reviews/acceptance.md) |
| P09 | [Museum of Loans · 借展博物馆](../../../museum-of-loans--993475da--p09/) | 限期借展、相邻陈列组合及滚动归还的选牌放置策略 | [评审](../../../museum-of-loans--993475da--p09/reviews/acceptance.md) |
| P10 | [Knot Cabinet](../../../knot-cabinet--993475da--p10/) | 投影分段空间闭曲线，判定二维投影交叉的深度次序，按弧长切出下穿缺口 | [评审](../../../knot-cabinet--993475da--p10/reviews/acceptance.md) |
| P11 | [Margin Compass](../../../margin-compass--993475da--p11/) | 从已知角度的原创合成文档拟合投影特征回归，隔离留出字体或布局，重新渲染已确认纠偏图 | [评审](../../../margin-compass--993475da--p11/reviews/acceptance.md) |
| P12 | [Table Reed](../../../table-reed--993475da--p12/) | 周期谐波合成、相位连续的跨帧插值与按播放基频带限的离线渲染 | [评审](../../../table-reed--993475da--p12/reviews/acceptance.md) |
| P13 | [Page Vault](../../../page-vault--993475da--p13/) | 按页组织的写时复制有序树及双根槽提交协议，校验、代际选择和故障注入 | [评审](../../../page-vault--993475da--p13/reviews/acceptance.md) |
| P14 | [Palace of Sums](../../../palace-of-sums--993475da--p14/) | 列进位约束搜索生成或验证唯一解，不泄露非请求答案 | [评审](../../../palace-of-sums--993475da--p14/reviews/acceptance.md) |
| P15 | [Fog Mixer](../../../fog-mixer--993475da--p15/) | 以干空气质量流为基准混合含湿量和焓，若过饱和则求解带凝结水的平衡温度 | [评审](../../../fog-mixer--993475da--p15/reviews/acceptance.md) |
| P16 | [Patch Parlor](../../../patch-parlor--993475da--p16/) | 以重叠误差选择源图斑块，动态规划最小误差切缝合成 | [评审](../../../patch-parlor--993475da--p16/reviews/acceptance.md) |
