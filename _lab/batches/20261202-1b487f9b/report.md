# 研发批次 20261202-1b487f9b

本批由本次会话独立负责，采用 create_batch。16 个项目在共同登记分支取得序号 1285–1300。每个项目的目标、机制、输入输出和目录见 [选题表](topics.json)。本批在工作分支保留分阶段检查点。[查看已保存的版本与评审进度](versions.md)。

## 立项与运行环境

读取默认分支初始提交 `1ae619a2ca54a976ea9fa0d289d1cafdba5eaf9b` 的 4.1 版说明书，正文第 0–16 节及适用登记和交付模板。文件对象为 `dcbebc77acdb76aee25c3ddecd55c4c16fb619ad`。实际检查 1,183 项索引、登记并发变化和相近记录。工作区为隔离 checkout，登记与合入使用其他工作树。平台为 Linux x86_64、Python、NumPy、SciPy、Chromium、FFmpeg；每波最多主智能体加六个活动子智能体。实际运行条件与测试命令随项目保存。

初次登记时另外团队正在推送。两次非快进拒绝后重新排查新增机制、重定题并重新分配顺序，最终被接纳的事务为 `820875c46f2441c28245bf0b545e63e0`，基线 `661c90f37d8c45c8acb2a61545ff7936d5497216`。[查看已接纳的 16 份登记及不可变首发事件](https://github.com/juglanshutao-sudo/codex-random/tree/194526e53adc78a515f522990687815f3ee9b729/registry/20261202-1b487f9b)

## 选题依据

- [四项实验、备选与反例](research/experiments.md)
- [四项工作流、一手需求与替换依据](research/workflows.md)
- [游戏、听觉作品、书艺与装订工具](research/arts.md)
- [系统、学习控制、装配工程和棋局](research/systems.md)
- [设计参照与截图方法](research/design.md)

研究稿保留拟题时的上下文。最新立项结果以本批选题表及共同登记为准。

## 从哪里开始

在仓库根目录运行 `python3 -m http.server 3000`，浏览器打开 `http://localhost:3000/_lab/batches/20261202-1b487f9b/`。展示页可以按类别、机制或用途搜索，每项都有实际样例、运行命令、源码和独立审查入口。在 GitHub 网页阅读时，可以直接使用下表的文件链接。

想直接玩，先试《潮线最后一枝》的“碎瓷礁”，在落剪前比较两条推演。想听一部作品，打开《六码头换班》第 11 小节，播放同一处的两个版本。想复现实验，先看《听不见的样方》的两组构造数据，同样的首访计数在复访后得出不同的占域估计。想看可打印成果，《一针一站》的 520 mm 样板把一条书脊分到三页上。

## 项目及复验

16 项均已通过独立复验。P04 达到 V5，P05 达到 V4，其余达到 V3。四项探索各有三位评审，十二项普通项目各有至少一位评审；下表链接到各自的审查历史。

| 项目 | 方向 | 核心体验 | 复验中的一项实测 | 运行与材料 |
|---|---|---|---|---|
| P01 [双桩视距台](../../../sightline-balance--1b487f9b--p01/) | 工程与科研 | 用双桩观测估计视准轴斜率，比较逐站、全程平衡在漂移下的偏差。 | 8 组各 2,048 次试验，模拟标准差与解析预算最大相对差 2.49%。 | [示例](../../../sightline-balance--1b487f9b--p01/results/study/calibration.svg) · [运行](../../../sightline-balance--1b487f9b--p01/README.md) · [复验](../../../sightline-balance--1b487f9b--p01/reviews/README.md) |
| P02 [等周期的两个陷阱](../../../conjugate-pivots--1b487f9b--p02/) | 工程与科研 | 用实际读数寻找等周期悬点，分出同侧假根和可反演的配对。 | 独立重算双根、相切及 1,024 行配对试次，远孔两档均有 256 次双配对。 | [示例](../../../conjugate-pivots--1b487f9b--p02/demo/curve.png) · [运行](../../../conjugate-pivots--1b487f9b--p02/README.md) · [复验](../../../conjugate-pivots--1b487f9b--p02/reviews/README.md) |
| P03 [听不见的样方](../../../silent-quadrats--1b487f9b--p03/) | 工程与科研 | 用复访历史分开估计站点占域率和单访检出率，比较固定总访数的设计。 | 独立复算六组历史。探测率从 .25 升至 .80 时，两访与八访的误差排序倒转。 | [示例](../../../silent-quadrats--1b487f9b--p03/results/likelihood.png) · [运行](../../../silent-quadrats--1b487f9b--p03/README.md) · [复验](../../../silent-quadrats--1b487f9b--p03/reviews/README.md) |
| P04 [星缘与半径](../../../limb-shadow--1b487f9b--p04/) | 工程与科研 | 在已知冲击参数下区分临边昏暗、掠过几何和测量精度对行星半径的影响。 | 1,377 组小行星近似、24 组误差硬界；V5 的 50 个窄弧案例皆在物理亮度界内。 | [示例](../../../limb-shadow--1b487f9b--p04/results/experiment.png) · [运行](../../../limb-shadow--1b487f9b--p04/README.md) · [复验](../../../limb-shadow--1b487f9b--p04/reviews/README.md) |
| P05 [双坐标体素尺](../../../affine-crosscheck--1b487f9b--p05/) | 实用软件 | 从 NIfTI-1 文件头还原两套坐标系，在八个体素中心角点比较并分解位移。 | 独立复验 NiBabel 案例与十项回归，大原点下 1 mm 差仍找得到。 | [示例](../../../affine-crosscheck--1b487f9b--p05/evidence/V3-demo.txt) · [运行](../../../affine-crosscheck--1b487f9b--p05/README.md) · [复验](../../../affine-crosscheck--1b487f9b--p05/reviews/README.md) |
| P06 [字形取色清单](../../../palette-cast--1b487f9b--p06/) | 实用软件 | 跨 COLR 图层和 CPAL 物理色记录追踪色槽修改会影响的字形。 | FreeType 样张换两种宿主色后，三字形分别改变 208、208、0 个像素。 | [示例](../../../palette-cast--1b487f9b--p06/evidence/v3-record.txt) · [运行](../../../palette-cast--1b487f9b--p06/README.md) · [复验](../../../palette-cast--1b487f9b--p06/reviews/README.md) |
| P07 [光谱过带台](../../../passband-library--1b487f9b--p07/) | 实用软件 | 以实际响应曲线积分 ENVI 光谱，逐带解释输入贡献、缺测与有效覆盖。 | RELAB 实测谱搭配两条 Landsat 8 OLI 响应，与独立积分相差不到 2.3×10⁻¹⁶。 | [示例](../../../passband-library--1b487f9b--p07/examples/curve-demo.json) · [运行](../../../passband-library--1b487f9b--p07/README.md) · [复验](../../../passband-library--1b487f9b--p07/reviews/README.md) |
| P08 [录波分段时标簿](../../../disturbance-clock--1b487f9b--p08/) | 实用软件 | 按换采样率边界重建 COMTRADE 时钟，保留跳号、重复与源文件行号。 | 四种合法结束符输入报告一致，三种非法尾部定位正确；额外缺号、三重号测试通过。 | [示例](../../../disturbance-clock--1b487f9b--p08/evidence/boundary-witnesses.txt) · [运行](../../../disturbance-clock--1b487f9b--p08/README.md) · [复验](../../../disturbance-clock--1b487f9b--p08/reviews/README.md) |
| P09 [潮线最后一枝](../../../falling-boughs--1b487f9b--p09/) | 完整游戏 | 剪断一条枝后按连通性结算坠枝，在同一棋局逐手比较两条最优线。 | 1,912 条条件推演与独立算法相符；实战复现 2 手红胜与 9 手蓝胜。 | [示例](../../../falling-boughs--1b487f9b--p09/index.html) · [运行](../../../falling-boughs--1b487f9b--p09/README.md) · [复验](../../../falling-boughs--1b487f9b--p09/reviews/README.md) |
| P10 [六码头换班](../../../six-berths--1b487f9b--p10/) | 视觉与交互作品 | 同一敲击谱开关主动压音，用二轨对照听跨拍的余音。 | 60 秒三乐章，三页双手谱共 288 格、109 个动作；实测两段定位、重播与同点换版。 | [示例](../../../six-berths--1b487f9b--p10/index.html) · [运行](../../../six-berths--1b487f9b--p10/README.md) · [复验](../../../six-berths--1b487f9b--p10/reviews/README.md) |
| P11 [打烊后，街还开着](../../../street-in-thirds--1b487f9b--p11/) | 视觉与交互作品 | 独立翻动上中下三条街景，用 A6 翻叶单将网页组合带回八页印刷册。 | 216 种组合同纸册逐一核对；在桌面和窄屏辅助树上，每句诗均恰好出现一次。 | [示例](../../../street-in-thirds--1b487f9b--p11/index.html) · [运行](../../../street-in-thirds--1b487f9b--p11/README.md) · [复验](../../../street-in-thirds--1b487f9b--p11/reviews/README.md) |
| P12 [一针一站](../../../sewing-stations--1b487f9b--p12/) | 创作工具 | 根据书脊与支承带尺寸生成针站，把超长纸样分成有套准十字的实尺纸页。 | 520 mm Letter 和独立 612 mm A4 三页样板均通过两种方向图元核对，页间重叠 12 mm。 | [示例](../../../sewing-stations--1b487f9b--p12/index.html) · [运行](../../../sewing-stations--1b487f9b--p12/README.md) · [复验](../../../sewing-stations--1b487f9b--p12/reviews/README.md) |
| P13 [回执时钟](../../../receipt-timer--1b487f9b--p13/) | 基础系统 | 从离线事件重建重传计时，分别追踪收到的副本和触发累计确认的原因。 | 十一项回归通过；独立事件序列定位第 2 段的第 2 次副本触发累计 ACK3。 | [示例](../../../receipt-timer--1b487f9b--p13/evidence/contrast.json) · [运行](../../../receipt-timer--1b487f9b--p13/README.md) · [复验](../../../receipt-timer--1b487f9b--p13/reviews/README.md) |
| P14 [借坡学车](../../../borrow-the-slope--1b487f9b--p14/) | AI 工作流 | 训练并保存瓦片编码 SARSA 策略，用同一起点分开检验坡度与阻力变化。 | 独立复算 864 次评估与 8 条展示轨迹。72 次联合扰动中到顶 32 次。 | [示例](../../../borrow-the-slope--1b487f9b--p14/evidence/experiment.png) · [运行](../../../borrow-the-slope--1b487f9b--p14/README.md) · [复验](../../../borrow-the-slope--1b487f9b--p14/reviews/README.md) |
| P15 [行星合齿](../../../planet-fit--1b487f9b--p15/) | 工程与科研 | 联合检查齿数、孔位相位与齿顶净距，构造兼顾全圈最窄间距的布孔方案。 | 对四种齿组穷举 79,615 个布局，独立最优净距核对达到浮点舍入量级。 | [示例](../../../planet-fit--1b487f9b--p15/evidence/five-balanced.png) · [运行](../../../planet-fit--1b487f9b--p15/README.md) · [复验](../../../planet-fit--1b487f9b--p15/reviews/README.md) |
| P16 [潮标合队棋](../../../muster-lines--1b487f9b--p16/) | 完整游戏 | 以全线计数决定合队棋步长，每人一次的潮标会改变留给对手的合法应手。 | 完成 55 手对局；两道反向残局的 142 种应手与实走一致。 | [示例](../../../muster-lines--1b487f9b--p16/index.html) · [运行](../../../muster-lines--1b487f9b--p16/README.md) · [复验](../../../muster-lines--1b487f9b--p16/reviews/README.md) |

## 人员、判断依据与复现范围

每个目录由各自项目负责人 `/root/p01` 至 `/root/p16` 承担。主智能体处理登记、编排、展示、Git 集成，并直接参与 P04、P05、P06、P08 和 P13 的数值或工程修正。四项探索实验各由 `literature`、`methods`、`reproduce` 三位独立评审分别负责先行工作、方法和反例。其他十二项均由未开发该项目的人员独立评审，署名、被审提交、原缺陷和复验结论可从逐项报告追溯。前期还分别调研科学文献、工艺需求和设计资料。实际以最多六个子任务与一个主任务并发，交错推进开发和评审。

探索配额计入 P01–P04，四项结果均限定在各自声明的模型和输入范围。需求配额计入 P05–P08、P12 五项。P05 对应影像头空间不一致的读取与定位，P06 对应字体改一个色槽时的跨字形检查，P07 对应实测谱库向实际仪器响应转换，P08 对应换采样率录波文件的时间轴修正，P12 对应装帧工作坊逐帖刺孔用的实尺模板。对应的操作手册、实际软件修复和课程工序见[工作流调研](research/workflows.md)与[艺术及书艺调研](research/arts.md)。这些证据支持相应工序存在，用户采用率未测量。

科学项目以受控模型、独立数值和解析对照为证据。P14 的训练和评估均在模拟山谷上完成。P10 验证数字播放与渲染，P11 和 P12 验证 PDF 图元、屏幕阅读与打印尺寸，P15 验证理想直齿几何。真人听感、实体印装、实物齿轮承载和游戏长期平衡仍缺现场数据。

[浏览统一展示](index.html) · [展示独立实测与截图](evidence/gallery-review.md) · [各阶段固定提交](versions.md) · [共同登记](https://github.com/juglanshutao-sudo/codex-random/tree/lab/coordination/registry/20261202-1b487f9b) · [工作分支](https://github.com/juglanshutao-sudo/codex-random/tree/batch/20261202-1b487f9b) · [全仓目录](../../catalog/README.md)
