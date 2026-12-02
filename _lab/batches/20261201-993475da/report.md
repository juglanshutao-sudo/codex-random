# 实验室批次 20261201-993475da

**交付结果：16/16 项完成独立终验。** 其中 4 项探索研究、8 项有公开需求依据。各项运行方法、成品及审查见[分项结果](#批次终验)。[GitHub 远端核对回执](remote-receipt.json)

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

## 批次终验

16/16 个项目通过。探索研究为 P01–P04，共 4 项；按可追溯需求计入 P05–P08、P11、P12、P15、P16，共 8 项。七个 A–G 类别均有交付。每项登记与参照资料保存在选题记录和项目说明。实际分工共有 16 名负责人、7 名评审和 1 名主智能体，按最多六个同时运行的子任务分波执行。研究有 12 份分工审查，其他作品有 12 份功能验收，三款界面作品另存 3 份截图审查。主智能体也参与部分修正，独立结论由相应评审签发。

三个适合先体验的入口是 **Knot Cabinet** 的拖动、定格与独立 SVG，**Museum of Loans** 的跨月策展取舍，以及 **Quiet Lattice** 的原始试听和假设检验。各目录 README 给出依赖、启动方式、参照、限制与复现步骤。每行均已完成独立终验。

| 槽位 | 源码与说明 | 类别 | 独特机制与实测结果 | 成果与审查 |
| --- | --- | --- | --- | --- |
| P01 | [Pendulum Clock](../../../pendulum-clock--993475da--p01/) | 工程科研 | 120 次等预算积分组成 60 对；改变同一能量轨道的起始相位，有 20 对改变了是否越过分界的判定。 | [成果](../../../pendulum-clock--993475da--p01/evidence/clock-errors.png) · [复验](../../../pendulum-clock--993475da--p01/reviews/) |
| P02 | [Rendezvous Rings](../../../rendezvous-rings--993475da--p02/) | 基础系统 | 均匀键下 HRW 在 8/8 种子赢过 128 令牌环；改按请求负载衡量，4/8 次反转。能容纳热点的份额甚至可以是内区间。 | [成果](../../../rendezvous-rings--993475da--p02/evidence/capacity.png) · [复验](../../../rendezvous-rings--993475da--p02/reviews/) |
| P03 | [Quiet Lattice](../../../quiet-lattice--993475da--p03/) | 工程科研 | 同一低电平音频可以直接试听。有限记录上非减法 TPDF 的抑制为 18.10 dB，减法抖动为 23.15 dB，前者推翻了预设的联合门槛。 | [成果](../../../quiet-lattice--993475da--p03/evidence/four-ways.wav) · [复验](../../../quiet-lattice--993475da--p03/reviews/) |
| P04 | [双列观察站 · Lotline](../../../lotline--993475da--p04/) | 工程科研 | 混合篮子、80% 负荷下，合用一队使等待时间 P95 减少 1.649 分钟；同一批顾客仍有 32.44% 等得更久。 | [成果](../../../lotline--993475da--p04/evidence/p95.png) · [复验](../../../lotline--993475da--p04/reviews/) |
| P05 | [页标簿 · Folio Map](../../../folio-map--993475da--p05/) | 创作工具 | 可反查重复印页号并再次写回已经增量保存的 PDF；独立阅读器复核页标与链接，逐页比对渲染。 | [成果](../../../folio-map--993475da--p05/examples/north-inlet-labelled.pdf) · [复验](../../../folio-map--993475da--p05/reviews/) |
| P06 | [Settle Sheet](../../../settle-sheet--993475da--p06/) | 实用软件 | 从欠款、退款到分币和结算都可追溯；十分钱反例由 4 笔缩到 3 笔，255 个小账本与穷举对照。 | [成果](../../../settle-sheet--993475da--p06/evidence/ten-cents.report.json) · [复验](../../../settle-sheet--993475da--p06/reviews/) |
| P07 | [引文行囊 · Bib Portage](../../../bib-portage--993475da--p07/) | 实用软件 | 从实际 LaTeX 工程提取引用闭包，迁移后核对原库、重建子库，再用 BibTeX 排版比对。 | [成果](../../../bib-portage--993475da--p07/evidence/demo/transfer/references.bib) · [复验](../../../bib-portage--993475da--p07/reviews/) |
| P08 | [Parquet Sieve](../../../parquet-sieve--993475da--p08/) | 实用软件 | 无统计信息时，矛盾整数条件也能排除 8/8 个行组；NaN 对照保留全部 10 条真匹配。 | [成果](../../../parquet-sieve--993475da--p08/evidence/v3-contradiction.json) · [复验](../../../parquet-sieve--993475da--p08/reviews/) |
| P09 | [Museum of Loans · 借展博物馆](../../../museum-of-loans--993475da--p09/) | 完整游戏 | 策展的取舍可以提前推演。替换一件展品，本月少 2 分，三个月合计多 2 分；648 条分支核对预报。 | [成果](../../../museum-of-loans--993475da--p09/evidence/v3/comparison.png) · [复验](../../../museum-of-loans--993475da--p09/reviews/) |
| P10 | [Knot Cabinet](../../../knot-cabinet--993475da--p10/) | 视觉交互 | 拖动立体纽结后导出可印 SVG；576 个组合里核对 3,696 个实际交叉中心，最大偏差 0.00519 个视图单位。 | [成果](../../../knot-cabinet--993475da--p10/evidence/trefoil-final.svg) · [复验](../../../knot-cabinet--993475da--p10/reviews/) |
| P11 | [Margin Compass](../../../margin-compass--993475da--p11/) | AI 工作流 | 批量复核可拦下换源与混排误接收。40 张留出页上，未训练抛物线基线 0.0367°，优于回归 0.0523°。 | [成果](../../../margin-compass--993475da--p11/example/review/preview.png) · [复验](../../../margin-compass--993475da--p11/reviews/) |
| P12 | [Table Reed](../../../table-reed--993475da--p12/) | 创作工具 | 将 157 样本周期转换为 2048 样本，误差不超过 0.499 个 PCM24 最低有效位；自动九帧保留了固定五帧遗漏的簧片短音。 | [成果](../../../table-reed--993475da--p12/examples/key-stop-comparison.wav) · [复验](../../../table-reed--993475da--p12/reviews/) |
| P13 | [Page Vault](../../../page-vault--993475da--p13/) | 基础系统 | 有序存储可在保留两个可恢复代的同时压缩；26 代库存由 5,615,616 字节缩至 462,848 字节，破坏最新根后仍能取回上一代 195 条记录。 | [成果](../../../page-vault--993475da--p13/evidence/demo.json) · [复验](../../../page-vault--993475da--p13/reviews/) |
| P14 | [Palace of Sums](../../../palace-of-sums--993475da--p14/) | 完整游戏 | 七个进位谜室各有唯一解，可试填一列、重开、撤销。1,198 种局部列状态及 320 像素手机流程经过检查。 | [成果](../../../palace-of-sums--993475da--p14/evidence/column-study.png) · [复验](../../../palace-of-sums--993475da--p14/reviews/) |
| P15 | [Fog Mixer](../../../fog-mixer--993475da--p15/) | 工程科研 | 可直接输入实际体积流量与湿球读数；手册工况复算为干球 19.628 °C、湿球 14.561 °C，另有 242 组物性对照。 | [成果](../../../fog-mixer--993475da--p15/evidence/fog-window.png) · [复验](../../../fog-mixer--993475da--p15/reviews/) |
| P16 | [Patch Parlor](../../../patch-parlor--993475da--p16/) | 创作工具 | 16 位样片导出回读保留 144 级灰度；五个砖纹种子的平均接缝跳变从 6.44 降为 5.94，保留了反例。 | [成果](../../../patch-parlor--993475da--p16/evidence/brick-comparison.png) · [复验](../../../patch-parlor--993475da--p16/reviews/) |

## 研究结论与边界

单摆的预注册结论在测试矩阵内获支持；同能量的初始相位可改变粗步长积分是否出现假越界。哈希在均匀键场景达到预注册阈值，请求权重可反转排序。音频抖动的联合谱线衰减假设被反驳，条件均值与方差假设在声明网格内获支持。排队的 15 秒门槛在指定混合篮子、80% 负荷情境中获支持，逐顾客结果与总体分位数有别。

网页游戏采用真实 Chromium 和手机触摸仿真。音频经过波形、频谱与播放器解码校验；物理扬声器及商业 DAW 未测。SVG 有实际导出和重开，未实物打印。存储验证针对 POSIX 文件、进程退出及写入故障注入。工程模型采用手册与数值对照，未在真实空调或断电硬件上试验。实图倾斜角的绝对真值和真实馆藏总体精度仍未知。各项适用边界见对应评审。

[逐项目命令、输出与退出状态](verification.json) · [交付结构检查脚本](check_delivery.py) · [共同选题登记](https://github.com/juglanshutao-sudo/codex-random/tree/lab/coordination/registry/20261201-993475da) · [全仓按类别索引](../../catalog/README.md)

## GitHub 交付回执

源码、独立终验和复现记录的工作分支提交为 [ec77adf](https://github.com/juglanshutao-sudo/codex-random/commit/ec77adf71d535a4167c0d48b82f80016c28e10df)。成果已通过普通推送合入 [main 的 9acb86a](https://github.com/juglanshutao-sudo/codex-random/commit/9acb86a170fbe75bf3f380e280b146df185547d9)。该次整合从 564 项记录生成并校验了索引。共同登记中序号 225–240 均已转为 `integrated`，每条包含被审代码、主分支提交、成果及评审路径。[登记更新](https://github.com/juglanshutao-sudo/codex-random/commit/1613adc327b83e54d9ad48b11c85d5d178c6bb30)

重新获取远端后，仅使用远端引用逐项核对。16 个目录共 540 个受版本控制的文件。每个目录的完整 Git 树与工作分支相同，索引记录的元数据 SHA-256 均正确；验收提交相对被审代码的变化仅限说明、规范元数据和审查材料。此时 `main` 已由同期团队推进，索引共有 679 项，本批 16 项及启动时的 63 个历史作品仍在。[完整对象编号与文件数](remote-receipt.json) · [回读时的主分支](https://github.com/juglanshutao-sudo/codex-random/commit/de1508ef5a90ddebcb1170147715953b12082170)

要从交付点复现，取上列主分支合入提交，进入相应项目 README 安装依赖并运行其中的命令。在仓库根运行 `python _lab/batches/20261201-993475da/check_delivery.py` 可核对 16 项的证据、版本、责任及配额。
