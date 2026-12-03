# 20261202-0f263ef70aef · 项目与证据

16 项均已通过独立终验。4 项为探索实验，4 项为有工作流证据的实用软件。评审共 24 项次；每项探索研究有 3 位独立评审，其余各有 1 位。登记序号为 1450–1465。

[查看可运行作品目录](index.html) · [逐项受审提交与清单](audit.json) · [测试、运行环境和验证边界](verification.md) · [下载三张 A4 动画盘](print/README.md)

[远端登记](https://github.com/juglanshutao-sudo/codex-random/tree/8bbee2444d2bffff203ac1cacd2194bd6cb5ce56/registry/20261202-0f263ef70aef) · [候选、差异与验证目标](candidates.json) · [按项目负责人执行的验收约定](OWNER.md)

| 槽位 | 类别与作品 | 用户操作与机制 | 研发和审查状态 | 运行、演示和证据 |
|---|---|---|---|---|
| P01 | F · [末班接驳等候窗](../../../pulsehold--0f263e--p01/) | 预测到站分布驱动有界停站，配对运行日同时结算错乘、车内延误和下游班距损失 | V3 · 3 位独立评审终验通过 | [运行说明](../../../pulsehold--0f263e--p01/README.md) · [演示](../../../pulsehold--0f263e--p01/evidence/drift-frontier.png) · [评审](../../../pulsehold--0f263e--p01/reviews/) |
| P02 | F · [逗差归航](../../../comma-return--0f263e--p02/) | 用差分约束负环和二分求共同音保持、首尾回归、五限纯律下的动态误差前沿 | V3 · 3 位独立评审终验通过 | [运行说明](../../../comma-return--0f263e--p02/README.md) · [演示](../../../comma-return--0f263e--p02/evidence/frontier.png) · [评审](../../../comma-return--0f263e--p02/reviews/) |
| P03 | F · [缺货后的第二选择](../../../second-choice--0f263e--p03/) | 由双品可售状态和成交量估计有方向的转购率，枚举有容量限制的订货分配并构造不可识别反例 | V4 · 3 位独立评审终验通过 | [运行说明](../../../second-choice--0f263e--p03/README.md) · [演示](../../../second-choice--0f263e--p03/evidence/v3/service-cost.png) · [评审](../../../second-choice--0f263e--p03/reviews/) |
| P04 | F · [分条印刷的误差记忆](../../../halftone-strip-state--0f263e--p04/) | 蛇形误差扩散的可序列化跨带误差行，精确状态、重置与整图同位比较 | V3 · 3 位独立评审终验通过 | [运行说明](../../../halftone-strip-state--0f263e--p04/README.md) · [演示](../../../halftone-strip-state--0f263e--p04/evidence/study/plate.png) · [评审](../../../halftone-strip-state--0f263e--p04/reviews/) |
| P05 | C · [收割中断回执](../../../harvest-turnback--0f263e--p05/) | 按仓库、集合、格式和时窗重放 ListRecords 序列，以不透明令牌验证续页链；仅在链结束后推进覆盖水位。坏令牌重开原时窗，按记录标识和版本去重，保留删除标记和同时间戳异文冲突 | 4.0 · 1 位独立评审终验通过 | [运行说明](../../../harvest-turnback--0f263e--p05/README.md) · [演示](../../../harvest-turnback--0f263e--p05/demo/interruption/receipt.json) · [评审](../../../harvest-turnback--0f263e--p05/reviews/) |
| P06 | C · [贴装坐标会签](../../../placement-proof--0f263e--p06/) | 按面匹配已命名基准，比较保向刚体与镜像刚体变换，使用独立基准验证；按位号关联两个文件并以明确约定换算方向向量，对每个元件报告坐标残差、侧别及模 360 角差 | V3 · 1 位独立评审终验通过 | [运行说明](../../../placement-proof--0f263e--p06/README.md) · [演示](../../../placement-proof--0f263e--p06/evidence/v3-duplex/overlay.svg) · [评审](../../../placement-proof--0f263e--p06/reviews/) |
| P07 | C · [硅标峰位复核](../../../silicon-zero--0f263e--p07/) | 用立方晶格参数、指定波长和 hkl 计算参考布拉格角；以加权回归拟合常数及 cosθ 项，用测角仪半径换算装高，显示两参数相关性、逐峰残差和留一峰敏感度 | V3 · 1 位独立评审终验通过 | [运行说明](../../../silicon-zero--0f263e--p07/README.md) · [演示](../../../silicon-zero--0f263e--p07/demo/README.md) · [评审](../../../silicon-zero--0f263e--p07/reviews/) |
| P08 | C · [土样液塑限复核](../../../flow-cup--0f263e--p08/) | 以干土质量为分母重算各罐含水率，在 log10(击数) 坐标拟合多点流动曲线求液限，结合重复塑限测试生成塑性指数；保留非塑性实测标记并显式显示错误称量或仅能外推的试验 | V3 · 1 位独立评审终验通过 | [运行说明](../../../flow-cup--0f263e--p08/README.md) · [演示](../../../flow-cup--0f263e--p08/evidence/v3/reversal/curve-001.svg) · [评审](../../../flow-cup--0f263e--p08/reviews/) |
| P09 | B · [底片翻身 · Understory Columns](../../../understory-columns--0f263e--p09/) | 原创紧凑棋规受 Lasca 俘子柱启发。5×5 深色格，柱顶决定控制方，四个斜向单步，强制跳吃且可吃时必须续跳。只把被跳柱顶一片塞入己柱底，余柱留原地、立即改属，连跳中每根敌柱最多访问一次。无升变，全局第三次重复为和。 | V3 · 1 位独立评审终验通过 | [运行说明](../../../understory-columns--0f263e--p09/README.md) · [演示](../../../understory-columns--0f263e--p09/docs/demo.md) · [评审](../../../understory-columns--0f263e--p09/reviews/) |
| P10 | D · [字中的器物 · Inside the Letter](../../../inside-the-letter--0f263e--p10/) | 逐行以多边形奇偶规则求可占线段，按片段宽度、标点避头尾及字宽排原文。编辑轮廓与孔会现场重排，展示未排入的字并保留原文序。 | V3 · 1 位独立评审终验通过 | [运行说明](../../../inside-the-letter--0f263e--p10/README.md) · [演示](../../../inside-the-letter--0f263e--p10/index.html) · [评审](../../../inside-the-letter--0f263e--p10/reviews/) |
| P11 | A · [夜班第三圈 · The Third Shift](../../../third-shift-discs--0f263e--p11/) | 在费纳奇镜的十二个扇区中排入手工设计的循环姿势，以固定镜窗对旋转盘作十二相采样。投信手在最后一格空手、分拣台逐拍误分、最后窗口抛回信件，三圈分别构成完整动作且相互接续。数字展示包含转盘原版、稳定的逐格观看模式与三张纸质盘。 | V3 · 1 位独立评审终验通过 | [运行说明](../../../third-shift-discs--0f263e--p11/README.md) · [演示](../../../third-shift-discs--0f263e--p11/index.html) · [评审](../../../third-shift-discs--0f263e--p11/reviews/) |
| P12 | B · [梯脚末班 · Last Ladder Porter](../../../last-ladder-porter--0f263e--p12/) | 原创记忆梯档受阿弥陀签启发。每档联接相邻两轨，两端有源/目的方向。从源端到达就横越并翻转该档，从反端到达就垂直通过且方向保持。旅客自上而下依次运行，后者继承前者留下的档位；玩家要解整个队列。 | V3 · 1 位独立评审终验通过 | [运行说明](../../../last-ladder-porter--0f263e--p12/README.md) · [演示](../../../last-ladder-porter--0f263e--p12/evidence/v3-desktop.png) · [评审](../../../last-ladder-porter--0f263e--p12/reviews/) |
| P13 | G · [写缓冲显微镜](../../../buffer-litmus--0f263e--p13/) | 在给定有限程序上显式枚举顺序一致与每核 FIFO 写缓冲 TSO，读取转发，导出最短可重放路径 | V3 · 1 位独立评审终验通过 | [运行说明](../../../buffer-litmus--0f263e--p13/README.md) · [演示](../../../buffer-litmus--0f263e--p13/demo/fences.json) · [评审](../../../buffer-litmus--0f263e--p13/reviews/) |
| P14 | G · [双端口算术台](../../../port-redex--0f263e--p14/) | 执行带开放接口的交互网主动对重写，检查端口线性使用、保留外部连线，产生解析后的归约轨迹 | V3 · 1 位独立评审终验通过 | [运行说明](../../../port-redex--0f263e--p14/README.md) · [演示](../../../port-redex--0f263e--p14/demo/circle-before.txt) · [评审](../../../port-redex--0f263e--p14/reviews/) |
| P15 | G · [字典求解轨迹](../../../dictionary-trail--0f263e--p15/) | 带一阶变量的实例头匹配、递归前提与证据字典构造，报告歧义、循环和未满足前提 | V3 · 1 位独立评审终验通过 | [运行说明](../../../dictionary-trail--0f263e--p15/README.md) · [演示](../../../dictionary-trail--0f263e--p15/demo/explain-overlap.txt) · [评审](../../../dictionary-trail--0f263e--p15/reviews/) |
| P16 | F · [分糕见证册](../../../crumb-parity--0f263e--p16/) | 以有理数执行 Selfridge–Conway 三人协议，实现按个人估值切割、并列选择和余料分配，最后独立核对全覆盖与无嫉妒 | V3 · 1 位独立评审终验通过 | [运行说明](../../../crumb-parity--0f263e--p16/README.md) · [演示](../../../crumb-parity--0f263e--p16/evidence/workshop.txt) · [评审](../../../crumb-parity--0f263e--p16/reviews/) |

## 登记和接续

工作分支为 `batch/20261202-0f263ef70aef`。在新检出中进入项目独立目录，按各项目 README 运行。探索实验的协议与 V0 证据提交为 [b1b2665](https://github.com/juglanshutao-sudo/codex-random/commit/b1b26655406de49b93462e7a64397ff65745f539)。

查重使用主分支 `1ae619a` 的 1,183 条索引和登记前协调快照 `a8ebe2c` 的 1,428 条槽位记录。两项在竞争窗口中撞题的候选已保留并标记。首次登记为 [8bbee24](https://github.com/juglanshutao-sudo/codex-random/commit/8bbee2444d2bffff203ac1cacd2194bd6cb5ce56)。

运行环境为 Linux，CPython 3.12.14，Chromium 156，最多同时运行主负责人 1 位和子智能体 6 位。项目的验证依赖和实际运行命令见各自说明。

## 打开作品与复现实验

在仓库根目录执行 `python3 -m http.server 3000 --bind 127.0.0.1`，浏览器打开 `http://127.0.0.1:3000/_lab/batches/20261202-0f263ef70aef/`。网页目录可按类别筛选，展开运行截图或结果图，直接进入四部交互作品。项目表中的运行说明也适用于单独下载的项目目录。

想先玩一局，可以从 P09 的松下初光残局开始，取走柱顶后观察原地余柱的归属。想带走一件自己的作品，可以在 P10 调整诗文和孔洞后导出可选字的 SVG。P11 提供三张印盘及数字镜窗，P12 可逐档检查前后旅客如何改变横档方向。

想先看研究结论，可以从 P02 的九条调律回路或 P04 的断点续印开始。前者仅三条回路通过预设改善幅度，后者逐像素恢复了全部 80 个测试条件，但整图色偏使联合假设未通过。原始输入、测量、独立复现和适用范围见各项目目录。
