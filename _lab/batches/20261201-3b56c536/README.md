# 自主研发实验室 · 批次 20261201-3b56c536

本批共交付 16 个独立项目，覆盖四项探索研究、四项有直接需求证据的工具，以及八项游戏、创作、机器学习和基础系统作品。每项都有源码、运行入口、可核对的成品或数据，以及独立初审和修订版复验。15 项以 V3 交付，P13 在手机视口仿真复测后推进到 V4。

**建议起点**　想直接试玩，可从 P15 的暗镜谜题开始。想看研究结论，可复现 P03 的同样本对照。P11 的交互读本可以在离线浏览器中逐次检查沉积；P05 的波兰语样本展示了一个真实发布工作流怎样避免译文回退。

| 槽位 | 作品 | 类别 | 独特机制与实际结果 | 状态 | 交付与验证 |
|---|---|---|---|---|---|
| P01 | **Panel Rank Weighting**<br>分组排名 | 工程与科研 | 精确枚举等损失的共识排名，比较按选票或按组加权。480 个配对实例；组内共享与独立情形下，加权对首选恢复率的影响方向相反。 | 已完成 | [源码与运行](../../../projects/panel-rank-weighting--3b56c536--p01/) · [样例](../../../projects/panel-rank-weighting--3b56c536--p01/examples/analysis.json) · [独评](../../../projects/panel-rank-weighting--3b56c536--p01/reviews/) · [重跑](verification/P01.json) |
| P02 | **Burst or Step**<br>尖峰与阶跃 | 工程与科研 | 在同一条已知真值的波形上比较普通与截断平方损失。主试验 816 条记录；敏感性试验 5,184 条，在 18 组条件下比较检测门槛。 | 已完成 | [源码与运行](../../../projects/burst-or-step--3b56c536--p02/) · [样例](../../../projects/burst-or-step--3b56c536--p02/results/duration-response.png) · [独评](../../../projects/burst-or-step--3b56c536--p02/reviews/) · [重跑](verification/P02.json) |
| P03 | **Rounded Bootstrap Coverage**<br>取整后的区间覆盖 | 工程与科研 | 用秩统计量和离散化后的总体概率，区分仪器中位数与潜在中位数。同一组 1,000 个样本，指定条件下潜在中位数被覆盖的次数由 948 降至 81。 | 已完成 | [源码与运行](../../../projects/rounded-bootstrap-coverage--3b56c536--p03/) · [样例](../../../projects/rounded-bootstrap-coverage--3b56c536--p03/evidence/coverage.png) · [独评](../../../projects/rounded-bootstrap-coverage--3b56c536--p03/reviews/) · [重跑](verification/P03.json) |
| P04 | **Tree Route Stretch**<br>生成树绕行 | 工程与科研 | 比较相同端点在 Wilson 均匀树和广度优先树中的绕行。两种 10×10 掩模上尾部中位数为 19 对 15 跳；另穷举 4×3 网格的 2,415 棵树。 | 已完成 | [源码与运行](../../../projects/tree-route-stretch--3b56c536--p04/) · [样例](../../../projects/tree-route-stretch--3b56c536--p04/evidence/results.png) · [独评](../../../projects/tree-route-stretch--3b56c536--p04/reviews/) · [重跑](verification/P04.json) |
| P05 | **Plural Bridge**<br>复数译文迁移 | 实用独立软件 | 求新旧 gettext 复数选择器之间可证明的映射，并生成复核清单。波兰语样例中，仅改表头就在前 200 个计数里改变了六次实际查词结果。 | 已完成 | [源码与运行](../../../projects/plural-bridge--3b56c536--p05/) · [样例](../../../projects/plural-bridge--3b56c536--p05/samples/polish-upgrade/triage.txt) · [独评](../../../projects/plural-bridge--3b56c536--p05/reviews/) · [重跑](verification/P05.json) |
| P06 | **Calframe Match**<br>天文校准帧配对 | 实用独立软件 | 从 FITS 头与采集配置判断能否配对，逐项解释缺失和冲突。四张同尺寸暗场过去全部并列；启用裁切原点和读出模式后仅一张匹配。 | 已完成 | [源码与运行](../../../projects/calframe-match--3b56c536--p06/) · [样例](../../../projects/calframe-match--3b56c536--p06/evidence/windowed.json) · [独评](../../../projects/calframe-match--3b56c536--p06/reviews/) · [重跑](verification/P06.json) |
| P07 | **Caption Clearance**<br>字幕避让 | 实用独立软件 | 按时间和受保护区域排布 WebVTT，并可用原生播放器测量实际绘制范围。Chromium 中 104 字符长句和 39 个宽字形在上下位置都逐像素保全。 | 已完成 | [源码与运行](../../../projects/caption-clearance--3b56c536--p07/) · [样例](../../../projects/caption-clearance--3b56c536--p07/evidence/wrapping/comparison.json) · [独评](../../../projects/caption-clearance--3b56c536--p07/reviews/) · [重跑](verification/P07.json) |
| P08 | **Batch Balance**<br>批量入账核销 | 实用独立软件 | 求一笔到账与多笔明细的最优分配，保留歧义并导出可验证的人工锁定。节庆样本锁定两条售货亭分配，重放后八条到账中七条匹配，歧义归零。 | 已完成 | [源码与运行](../../../projects/batch-balance--3b56c536--p08/) · [样例](../../../projects/batch-balance--3b56c536--p08/evidence/witness-decision/receipt.json) · [独评](../../../projects/batch-balance--3b56c536--p08/reviews/) · [重跑](verification/P08.json) |
| P09 | **Domino Scorebook**<br>环形骨牌 | 完整游戏 | 向牌链一端落子会烧掉环形牌架上的相邻牌，可比较每步的终局代价。86 条终局路线；末章拿到最大即时奖励的开局最高 19 分，另一开局可得 28 分。 | 已完成 | [源码与运行](../../../projects/domino-scorebook--3b56c536--p09/) · [样例](../../../projects/domino-scorebook--3b56c536--p09/evidence/comparison.png) · [独评](../../../projects/domino-scorebook--3b56c536--p09/reviews/) · [重跑](verification/P09.json) |
| P10 | **Pinch Recorder**<br>声槽间距 | 创作工具 | 把 PCM 音频映射为相邻盘圈，比较保守间隙和同一相位下的有符号间隙。在原创 PCM 样本选定位置，对 112 个同时有效的采样区间求出了最小间隙。 | 已完成 | [源码与运行](../../../projects/pinch-recorder--3b56c536--p10/) · [样例](../../../projects/pinch-recorder--3b56c536--p10/examples/signed-cue.png) · [独评](../../../projects/pinch-recorder--3b56c536--p10/reviews/) · [重跑](verification/P10.json) |
| P11 | **Salt Negative / 盐影三联**<br>盐影三联 | 视觉与交互作品 | 用四邻扩散附着生成三幅版画，可以按原始投放与沉积记录回放。2,520 次沉积、8,109 次投放结局；离线交互读本和整套 15 个文件可复现。 | 已完成 | [源码与运行](../../../projects/salt-negative--3b56c536--p11/) · [样例](../../../projects/salt-negative--3b56c536--p11/edition-0073/triptych.png) · [独评](../../../projects/salt-negative--3b56c536--p11/reviews/) · [重跑](verification/P11.json) |
| P12 | **Pigment Tutor**<br>印花分色 | AI 工作流 | 用稀疏笔触训练前景分类器，定位不确定区域并在另一幅图上修正。六次引导查询找出三个原错点；两种修正策略在三张未参与修正的图上均降低了前景 IoU。 | 已完成 | [源码与运行](../../../projects/pigment-tutor--3b56c536--p12/) · [样例](../../../projects/pigment-tutor--3b56c536--p12/evidence/uncertainty.png) · [独评](../../../projects/pigment-tutor--3b56c536--p12/reviews/) · [重跑](verification/P12.json) |
| P13 | **Sprigtrace**<br>枝谱追踪 | 基础系统 | 从生成枝条的屏幕坐标回查文法产生式，保留交点处的全部并列笔画。桌面和模拟触屏都定位到笔画 128、源码第 7 行第 12 列。320 像素手机视口的坐标读数放大至 16 像素。 | 已完成 | [源码与运行](../../../projects/sprigtrace--3b56c536--p13/) · [样例](../../../projects/sprigtrace--3b56c536--p13/evidence/picker-desktop.png) · [独评](../../../projects/sprigtrace--3b56c536--p13/reviews/) · [重跑](verification/P13.json) |
| P14 | **Detentbench**<br>旋钮采样 | 工程与科研 | 对比正交编码器的逐边沿、定期采样和单待处理中断解码。100–500 微秒内的五次变化合并为一次读取，八个真值边沿最终只计入四个。 | 已完成 | [源码与运行](../../../projects/detentbench--3b56c536--p14/) · [样例](../../../projects/detentbench--3b56c536--p14/evidence/blackout.json) · [独评](../../../projects/detentbench--3b56c536--p14/reviews/) · [重跑](verification/P14.json) |
| P15 | **Portglass**<br>暗镜推理 | 完整游戏 | 从边界探测推断隐镜方向，计算最坏情况下信息量最大的下一次探测。独立枚举 312 种布局和 2,629 组可达的候选集合；奖励关接受五种光学等价解。 | 已完成 | [源码与运行](../../../projects/portglass--3b56c536--p15/) · [样例](../../../projects/portglass--3b56c536--p15/evidence/hypothesis.png) · [独评](../../../projects/portglass--3b56c536--p15/reviews/) · [重跑](verification/P15.json) |
| P16 | **Typecase Census**<br>字体最小覆盖 | 基础系统 | 从实际字体 cmap 求语料所需的最小字体集合，提供逐字符覆盖证据和可选签名。24 种候选顺序中有 14 种比最优解多保留一个字体；失败签名导出可重试。 | 已完成 | [源码与运行](../../../projects/typecase-census--3b56c536--p16/) · [样例](../../../projects/typecase-census--3b56c536--p16/examples/ranked.json) · [独评](../../../projects/typecase-census--3b56c536--p16/reviews/) · [重跑](verification/P16.json) |

## 选题与验收

P01–P04 各有预设假设、基线、原始数据、反例和三名独立评审。P04 在两种预定网格上否定了均匀树会缩短尾部绕行的假设。P05–P08 的四份立项卡分别保存了 4、5、5、5 项公开需求或工作流程证据，含查阅日期、直接观察和推断边界。其余项目按各自的体验、表达和工程目标验收。[立项卡与参照](briefs/) · [候选与备选调研](discovery/) · [目录与需求来源独立核查](catalog-audit.md) · [探索试验首轮阅读指南](research-preview.md)

## 团队与版本

宿主上限为主智能体加六个同时活动的子智能体。主智能体负责共同登记、合并、部分修订和最终复现，16 名项目负责人从 `/root/p01` 至 `/root/p16` 各自负责一个槽位。前期分波调研历史作品与候选机制，再分波开发；独立评审在已冻结首版上运行。负责人或主智能体修订后，评审在指定提交重复原失败场景并检查新增功能。四项探索各分配三项独立责任，其余十二项各分配一项，共 24 项独立评审责任。每份初审、复验与实际代理身份均见表中独评链接。[八位原负责人对主智能体修订的复核](owner-handoffs.md)

| 槽位 | 评审代理及分工 |
|---|---|
| P01–P04 | `research_literature` 核对问题与已有证据；`research_methods` 检查方法与实现；`research_reproduction` 独立复现与反例 |
| P05–P08 | `review_tools`，编译查词、FITS、原生字幕和核销决策 |
| P09–P11 | `review_creative`，实际游戏、音频几何和版画回放 |
| P12–P14 | `review_studio`，笔触工作流、文法源位置和输入时序 |
| P15–P16 | `review_game_fonts`，暗镜推理和字体覆盖证明 |

计算环境为 Linux、CPython 3.12.14、Node 24.22.3、Chromium 156。数值、绘图、音频、字体签名及浏览器项目所用的附加依赖及复现方法，在各自 README 中列明。手机测试使用 Chromium 的触屏与视口仿真。声槽与编码器结果来自软件模型；颜料模型对馆藏图的处理缺少人工真值遮罩。字体签名的两文件发布验证覆盖普通失败与协作进程，并保留突然断电时的边界。

批次以 `36bfbe02b95d71303c9b3cf0722eaac99f820d70` 的主分支为基线，在共同登记分支核对既有登记，追加序号 465–480。集成时从最新主分支重新生成公共目录。每项代码版本取自独立导出复测记录；个别修正的复验提交与整批复现提交可以不同，两处源码逐文件核对。展示与评审记录的整理不计入作品数量。[共同登记回执](registration.json) · [远端共同登记](https://github.com/juglanshutao-sudo/codex-random/tree/lab/coordination/registry/20261201-3b56c536) · [批次开发分支](https://github.com/juglanshutao-sudo/codex-random/tree/batch/20261201-3b56c536) · [全仓作品索引](https://github.com/juglanshutao-sudo/codex-random/blob/main/_lab/catalog/README.md)

## 远端交付核对

16 个项目的完整目录树、项目状态、全部评审入口、示例和运行链接均已从远端主分支重新读取。共同登记分支的 16 条记录均已回读为 `completed`，保留序号 465–480。[逐项回执](delivery.json) · [成品合入提交](https://github.com/juglanshutao-sudo/codex-random/commit/e7c6403a6932d6028d85cd72332c58f2cf2e037f) · [共同登记完成提交](https://github.com/juglanshutao-sudo/codex-random/commit/e90480068b43f1e798315c28ec1790ec187f66ad)
