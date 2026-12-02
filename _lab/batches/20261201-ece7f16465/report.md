# 自主研发实验室 · 20261201-ece7f16465

本批的 16 个项目包括四项可复现实验、五件文件与资料核查工具、两款游戏，以及影像、机器学习、约束求解、几何与制版作品。每项都有独立目录、运行入口和可检查的样例。逐项的受审代码版本、评审任务以及证据文件可从同一份回执查到。[批次回执](receipt.json) · [选题与登记沿革](discovery.md)

**交付核对**　16/16 项通过研发验收，覆盖七类作品。4 项探索研发、7 项有实际需求证据，24 项独立评审职责均有记录。首轮资格核对提交为 [89d534f](https://github.com/juglanshutao-sudo/codex-random/commit/89d534f236e4589264b188b33cdbde64d4d47e7a)。[全仓作品索引](../../catalog/README.md) · [共同登记及各项目保存回执](https://github.com/juglanshutao-sudo/codex-random/tree/lab/coordination/registry/20261201-ece7f16465)

## 从这三件开始

| 想先体验什么 | 打开作品或原图 |
| --- | --- |
| **玩一手会改变结局的牌。** 《纸牌钉板》的八张残局里，首出 3♣ 或 2♣ 当手都得 0 分，随后能取得的最高总分却分别是 16 和 21。先试自己的走法，再打开反事实复盘查看分歧。[本地启动与残局](../../../peg-table--ece7--p13/README.md) | <a href="../../../peg-table--ece7--p13/evidence/comparison.png"><img src="../../../peg-table--ece7--p13/evidence/comparison.png" alt="纸牌钉板的残局反事实复盘界面" width="300"></a> |
| **看一段舞如何变成一张照片。** 《狭缝舞谱》把 7.2 秒原创独舞洗印成横向作品。先看衣翼在动，再对照《穿针》的成片，CSV 能追到每一列取自哪一帧。[播放原创舞谱](../../../slit-ballet--ece7--p10/works/the-pleated-hour.gif) · [逐列取样表](../../../slit-ballet--ece7--p10/works/needle/map.csv) | <a href="../../../slit-ballet--ece7--p10/works/needle/print.png"><img src="../../../slit-ballet--ece7--p10/works/needle/print.png" alt="原创独舞沿斜向狭缝洗印所得的《穿针》" width="300"></a> |
| **找出近似算法真正改判的像素。** 《斜向距离》把整数路径与欧氏距离画在一起。一个距源约 5.099 像素的点，在 5–7–11 掩模中要走 5.2 像素，用 5.15 作半径便会改变判定。[实验说明与复现命令](../../../chamfer-compass--ece7--p04/README.md) | <a href="../../../chamfer-compass--ece7--p04/evidence/directions-and-owners.png"><img src="../../../chamfer-compass--ece7--p04/evidence/directions-and-owners.png" alt="倒角距离的方向误差与最近源归属图" width="300"></a> |

## 16 个项目

项目名链接到各自的运行说明和源码目录。证据列选用可以重算的原始数据、能打开的成品或真实软件的互读结果。状态列对应本批验收，远端保存情况见页首。

| 槽位、项目 | 类别 | 可操作的机制与结果 | 状态 | 主要证据与独立评审 |
| --- | --- | --- | --- | --- |
| P01 [收敛折镜](../../../delta-fold--ece7--p01/README.md) | F · 工程科研 | 用三个迭代值外推极限，分开检查模型、输入及运算舍入。12 个无噪单模窗口全部还原极限，一个收敛双模窗口却把末项误差放大到约 2.56×10¹⁷ 倍。 | 研发及独立复验通过 | [420 个窗口](../../../delta-fold--ece7--p01/evidence/cases.csv) · [三项共同受扰的精确值域](../../../delta-fold--ece7--p01/evidence/envelope.json) · [三方审查](../../../delta-fold--ece7--p01/REVIEW.md) |
| P02 [平移面积台](../../../area-origin--ece7--p02/README.md) | F · 工程科研 | 同一块一平方米正方形平移到 2³⁰ 后，直接鞋带公式算出 0，先减首点可恢复 1。移到 2⁵³ 时，输入顶点本身已经重合。两套精确基线定位这两个现象。 | 研发及独立复验通过 | [352 行对照](../../../area-origin--ece7--p02/results/rows.csv) · [更换起点的结果](../../../area-origin--ece7--p02/results/starting-points.csv) · [三方审查](../../../area-origin--ece7--p02/REVIEW.md) |
| P03 [字节班次](../../../byte-turn--ece7--p03/README.md) | F · 工程科研 | 更换有到达时间和大小的队列记录，逐次对照按包轮转与按字节额度轮转。窗口内服务份额、最大滞后、稀疏记录等待可以给出不同判断。 | 研发及独立复验通过 | [24 次调度结果](../../../byte-turn--ece7--p03/evidence/study/trials.json) · [108 行异长负载](../../../byte-turn--ece7--p03/evidence/heterogeneous.csv) · [三方审查](../../../byte-turn--ece7--p03/REVIEW.md) |
| P04 [斜向距离](../../../chamfer-compass--ece7--p04/README.md) | F · 工程科研 | 调整源点和格网，检查距离偏差、阈值与最近源归属。附加布局里 1,408 个原有欧氏平局产生了保持、缩小、扩大和改换四种结果。 | 研发及独立复验通过 | [逐布局计数](../../../chamfer-compass--ece7--p04/evidence/layouts.csv) · [可重放的平局反例](../../../chamfer-compass--ece7--p04/evidence/tie-witness.json) · [三方审查](../../../chamfer-compass--ece7--p04/REVIEW.md) |
| P05 [叠画验版](../../../ora-proof--ece7--p05/README.md) | C · 实用软件 | 重建 OpenRaster 图层并与内嵌预览对拍。样图移位后有 146 个差异像素，可从峰值坐标检查六个图层或组的渲染路径。 | 研发及独立复验通过 | [差异探针](../../../ora-proof--ece7--p05/evidence/peak.json) · [GIMP 往返](../../../ora-proof--ece7--p05/evidence/legacy-gimp.txt) · [格式审查](reviews/formats.md) |
| P06 [瓦片验界](../../../tile-pier--ece7--p06/README.md) | C · 实用软件 | 按范围与缩放级从 MBTiles 提取 XYZ 瓦片，核对原始字节和缺瓦。跨日界线样例应有八张，实际提取七张，缺口精确到 2/3/2。 | 研发及独立复验通过 | [覆盖与缺瓦](../../../tile-pier--ece7--p06/examples/output/summary.json) · [导出复核](../../../tile-pier--ece7--p06/evidence/export-verify.json) · [格式审查](reviews/formats.md) |
| P07 [语层对照](../../../tier-relay--ece7--p07/README.md) | C · 实用软件 | 从 ELAN 的词义等引用层追溯时槽与同父顺序。公开语料六层共 8,778 行，质量报告将 1,965 个受影响行定位到相应层和问题。 | 研发及独立复验通过 | [逐行继承样例](../../../tier-relay--ece7--p07/examples/gloss.json) · [公开语料诊断](../../../tier-relay--ece7--p07/evidence/public-quality.json) · [结构审查](reviews/structures.md) |
| P08 [选区覆片](../../../roi-overlap--ece7--p08/README.md) | C · 实用软件 | 把同一平面的 ImageJ 选区映射为 16 位组合标签，按像素找回全部原选区。可比较像素中心规则与 ImageJ 整数边缘规则。 | 研发及独立复验通过 | [可在 Fiji 打开的 TIFF](../../../roi-overlap--ece7--p08/examples/result/labels.tif) · [边界差异](../../../roi-overlap--ece7--p08/evidence/boundary-comparison.json) · [50 份原生掩模对拍](reviews/formats.md) |
| P09 [炉班](../../../oven-tide--ece7--p09/README.md) | B · 游戏 | 每步五分钟，安排两处炉位、发酵窗口与炉温滞后。独立试玩分别在三个班次完成 4、5、6 张订单，早班全程等待则会提前失败。 | 研发及独立复验通过 | [早班回放](../../../oven-tide--ece7--p09/examples/morning.json) · [暂停实况](../../../oven-tide--ece7--p09/evidence/paused.png) · [视觉与试玩评审](reviews/play.md) |
| P10 [狭缝舞谱](../../../slit-ballet--ece7--p10/README.md) | A · 视觉作品 | 对舞蹈源帧和倾斜狭缝做取样，将整段动作洗印为静态图。固定、倾斜与停帧三种扫描谱都有逐列坐标可追。 | 研发及独立复验通过 | [三联印样](../../../slit-ballet--ece7--p10/works/contact-print.jpg) · [按实际曝光时间采样](../../../slit-ballet--ece7--p10/works/hold/recipe.json) · [作品与复现审查](reviews/creation.md) |
| P11 [断句抄手](../../../period-clerk--ece7--p11/README.md) | E · AI 工作流 | 本地训练句界模型，按不确定性复核，再将确认标签回灌。扩展结构候选后，在另取的同源六篇英文文档上 F1 从 0.9792 升至 0.9897，人工复核队列由 253 增至 281。 | 研发及独立复验通过 | [留出文本逐候选结果](../../../period-clerk--ece7--p11/evidence/v3.json) · [可加载的模型](../../../period-clerk--ece7--p11/examples/model-v3.json) · [训练和泄漏审查](reviews/creation.md) |
| P12 [时段语法](../../../interval-verdict--ece7--p12/README.md) | G · 基础系统 | 用 Allen 十三种关系描述未知时间戳。程序传播约束后构造整数端点见证，或穷尽分支说明无解。四区间反例在预算 36 时尚待判断，访问 37 个节点后可判无解。 | 研发及独立复验通过 | [可满足见证](../../../interval-verdict--ece7--p12/evidence/broadcast.json) · [反例搜索树](../../../interval-verdict--ece7--p12/evidence/pc-trap.json) · [组合表与独立穷举](reviews/intervals.md) |
| P13 [纸牌钉板](../../../peg-table--ece7--p13/README.md) | B · 游戏 | 从四列公开牌顶出牌，在 31 点内凑对子和顺子。整局可存档和回放，八张残局可以枚举合法后续，比较某一手牺牲或保留的分数。 | 研发及独立复验通过 | [残局牌谱](../../../peg-table--ece7--p13/examples/end-08.json) · [反事实复盘截图](../../../peg-table--ece7--p13/evidence/comparison.png) · [视觉与试玩评审](reviews/play.md) |
| P14 [直带几何](../../../span-foundry--ece7--p14/README.md) | G · 基础系统 | 用水平条带做整数矩形区域布尔运算，同时算含孔洞的周长。1,200 个深嵌套矩形的独立计时由 192.63 降至 16.94 ms；窄交错布局由 10.00 升至 15.48 ms。 | 研发及独立复验通过 | [实际帧差](../../../span-foundry--ece7--p14/examples/toggle.result.json) · [不同扫描实现的计时](../../../span-foundry--ece7--p14/evidence/v3-benchmark.jsonl) · [500 次 Cairo 对照](reviews/structures.md) |
| P15 [阶上字](../../../riser-type--ece7--p15/README.md) | D · 创作工具 | 用阶梯尺寸、眼点和矢量原稿制成逐级实尺寸模板，再由落盘模板重建视图。《汐门》提供七张卷材页、42 张 A4 拼页和站位校样。 | 研发及独立复验通过 | [卷材 PDF](../../../riser-type--ece7--p15/examples/tide-gate/roll-1to1.pdf) · [站位指南](../../../riser-type--ece7--p15/examples/tide-gate/standing-guide.pdf) · [数字制版审查](reviews/creation.md) |
| P16 [谱牒年界](../../../kin-chronicle--ece7--p16/README.md) | C · 实用软件 | 读取 GEDCOM 的公历日期主张和出生时家庭关系，展示上下界、祖辈路径、页码与行号。两份互斥出生记录各自违反不同约束，程序逐一列出淘汰原因；另以 150 份四人谱系的穷举真值复验。 | 研发及独立复验通过 | [原创谱系](../../../kin-chronicle--ece7--p16/examples/river-register.ged) · [见证与来源](../../../kin-chronicle--ece7--p16/evidence/demo.json) · [标准与反例审查](reviews/structures.md) |

## 需求、实验与使用边界

四项探索各有预先写明的问题、基线、原始结果和独立复现。P01 的值域约束三点外推结果，有限输入无法证明整个序列收敛。P02 区分坐标读入和面积运算中的信息损失。P03 假设发送每字节耗一 tick、调度本身不耗时，记录的访问次数不能换算为 CPU 延时。P04 的覆盖率取决于无障碍规则网格与源点布局。[文献与来源审查](reviews/sources.md) · [方法审查](reviews/methods.md) · [独立重放与反例](reviews/replay.md)

P05 至 P08 分别有分层文件交换请求、大型地图包局部提取实例、语言研究者按时间整理注释的论坛讨论、显微成像平台测量重叠选区的工作流程。P11、P15、P16 的需求依据来自句界工具及真实错例、楼梯装置及现场制版说明、家谱服务的校错流程。各项目区分了文献或使用者提出的问题，以及作者为解决问题加入的功能。尚无现场节时、市场规模或用户满意度测量。[图层交换](../../../ora-proof--ece7--p05/evidence/research.md) · [地图提取](../../../tile-pier--ece7--p06/evidence/references.md) · [ELAN 讨论](../../../tier-relay--ece7--p07/README.md) · [显微工作流](../../../roi-overlap--ece7--p08/evidence/references.md) · [语料](../../../period-clerk--ece7--p11/SOURCES.md) · [制版](../../../riser-type--ece7--p15/evidence/references.md) · [校谱](../../../kin-chronicle--ece7--p16/REFERENCES.md)

使用自己的资料时，先核对格式范围。P05 支持声明的三种混合模式，旧 ORA 的组语义需要指定。P08 的原生像素比较覆盖 ImageJ 1.54p 的整点矩形和闭合整点多边形。P11 的 F1 限于三个英文体裁的小规模文档留出，模型分数未经概率校准。P12 的搜索预算只计分支节点，预算耗尽返回未知。P15 的校样已做数字渲染和尺寸核对，现场贴装和实际打印仍需用实物测量。P16 的关系结论附带明确的家庭模型，遇到不支持的历法或近似日期，保留原文待核。

## 启动和复现

从仓库根目录选择一组命令。Python 的科研与 CLI 项目随附输入数据，各 README 列出实际依赖。两款游戏使用本机浏览器。

~~~sh
# 一分钟查看预注册三点外推实验的汇总
(cd delta-fold--ece7--p01 && python3 -B cli.py scan --summary)

# 复核地图覆盖。输出写入项目内新目录 survey
(cd tile-pier--ece7--p06 && python3 tilepier.py extract examples/dateline.mbtiles survey -z 2 -z 3 --bbox 170 -10 -170 10)

# 本机试玩牌桌。在同一台机器的浏览器打开 http://127.0.0.1:8013/
python3 -m http.server 8013 --bind 127.0.0.1 --directory peg-table--ece7--p13
~~~

## 执行与复核

主智能体负责立项避重、整合和 Git 保存，16 个项目按 P01 至 P16 各设一名负责人。在一名主智能体与最多六个子任务的真实并发上限内分波开发和评审。四项研究分别接受来源、方法与独立重放三个角色的检查。其余作品按格式互操作、数据结构、游戏体验、创作工具、区间求解分组审查。两款游戏先进行了桌面与手机视图的截图盲审，再用 Chromium 实际操作。手机操作证据来自浏览器触控模拟。逐项初审、修订和复验的版本以回执与评审正文为准。[分工与环境](discovery.md) · [受审版本与证据清单](receipt.json)

开发环境为 Linux x86-64、CPython 3.12.14。浏览器项目使用系统 Chromium 156，格式互操作按需调用 GIMP 3.0.4、GDAL 3.10.3、ImageJ 1.54p 和 Cairo 1.18.4。在包含受审提交历史的检出中，运行 `python3 _lab/batches/20261201-ece7f16465/check.py --complete` 可核对槽位、配额、评审身份、受审后改动和证据文件。[核对脚本](check.py)

在临时目录逐一复制各项目并运行其回归套件的命令为 `python3 _lab/batches/20261201-ece7f16465/retest.py`。运行依赖见各项目 README。两款游戏另有单独的浏览器操作记录。[本次全批回归结果](retest.txt) · [批量复验脚本](retest.py) · [浏览器操作与盲审](reviews/play.md)

## GitHub 保存回执

完整源码与批次材料保存于 [工作分支提交 11f8b3d](https://github.com/juglanshutao-sudo/codex-random/commit/11f8b3dc69175d599fcb6543b07c8d13c5b60af9)。[默认分支整合提交 7e18c8d](https://github.com/juglanshutao-sudo/codex-random/commit/7e18c8dc7e7239ce4f5ced2ba075718a6411acde) 保留了当时全部 695 个既有索引条目并加入本批 16 项，整合时共 711 项。随后从远端重新获取两条分支，在默认分支后继提交 `6c359ba8` 上逐项比对了 16 个完整项目目录的 Git 树对象、元数据、审查入口和索引记录。16 条完成记录与其受审版本、源码和默认分支整合版本均已写入[共同登记提交 e85b543](https://github.com/juglanshutao-sudo/codex-random/tree/e85b54338e0b930415def0b9f97ba80fa703d71c/registry/20261201-ece7f16465)。
