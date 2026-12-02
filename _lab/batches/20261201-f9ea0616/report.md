# 自主研发实验室 · 20261201-f9ea0616

本批交付 **16/16 个 V3 项目**，覆盖说明书的七个类别。四项探索研究分别完成文献、方法和独立复现审查，十二项其他作品各完成一次独立验收，共 24 份主审记录。六项计入真实需求配额。每行的项目名打开源码及运行说明，审查列可查阅评审人、反馈、修正和复测。

第一次体验可从三处入手。想玩完整的一局，可先尝试《盐港交易日》的首航并对照两种配货结果。想检查研究结论的边界，可看《候梯时间研究所》把停站时长从 4 秒改到 8 秒后发生了什么。想直接检查可带走的成品，可打开《书口阶梯画》的工坊 PDF，核对实际尺寸条带与放大校样。

| 槽位 | 项目及类别 | 可以做什么，验证得到了什么 | 成品或实验记录 | 终验与源码版本 |
|---|---|---|---|---|
| P01 | [单桥采样](../../../doorway-chain--f9ea--p01/) · 工程科研 | 比较两种采样链，并用转移矩阵求有限步误差。主条件中，单链绝对误差超过 0.25 的次数由 89/96 降到 6/96。 | [单链误差](../../../doorway-chain--f9ea--p01/evidence/v2/individual.csv) | [V3 已通过](../../../doorway-chain--f9ea--p01/REVIEW.md) · [33e838ae](https://github.com/juglanshutao-sudo/codex-random/commit/33e838ae207f1c39fba7072a60ed428e7fb3ecde) |
| P02 | [钉住的堆](../../../pin-compact--f9ea--p02/) · 基础系统 | 以相同堆和复制预算分开测区内搜索及跨区搬移。64 对输入中，这两项使最大连续空洞平均增加 0.625、2.25 字节。 | [小堆最优解](../../../pin-compact--f9ea--p02/evidence/v3/summary.json) | [V3 已通过](../../../pin-compact--f9ea--p02/REVIEW.md) · [ca8fadb5](https://github.com/juglanshutao-sudo/codex-random/commit/ca8fadb5c87ba8ca0083b4b150d51165528a71fc) |
| P03 | [杠杆点校准台](../../../leverage-line--f9ea--p03/) · 工程科研 | 比较 OLS、Theil–Sen、Siegel 的标定误差。另做 2,700 次拟合，发现双侧远点保持有符号偏移时，Siegel 在 42/100 个种子领先。 | [几何对照图](../../../leverage-line--f9ea--p03/evidence/geometry.png) | [V3 已通过](../../../leverage-line--f9ea--p03/REVIEW.md) · [33e838ae](https://github.com/juglanshutao-sudo/codex-random/commit/33e838ae207f1c39fba7072a60ed428e7fb3ecde) |
| P04 | [候梯时间研究所](../../../lift-traffic--f9ea--p04/) · 工程科研 | 用同一乘客轨迹回放两种调度。主场景的第 95 百分位等待时间平均缩短 43.56 秒，配对区间为 26.90–60.82 秒。 | [停站时长敏感性](../../../lift-traffic--f9ea--p04/evidence/sensitivity/groups.json) | [V3 已通过](../../../lift-traffic--f9ea--p04/REVIEW.md) · [9cbd2b02](https://github.com/juglanshutao-sudo/codex-random/commit/9cbd2b0277f59d4d02e14d0b0b4e095740379908) |
| P05 | [盲文版面尺](../../../braille-cells--f9ea--p05/) · 实用软件 | 按页行格定位六点盲文，BRF 与 Unicode 可往返。两份 BANA 出版物共 129 页，回转后逐字节一致。 | [出版物坐标回读](../../../braille-cells--f9ea--p05/evidence/v3-lookups.json) | [V3 已通过](../../../braille-cells--f9ea--p05/REVIEW.md) · [df003483](https://github.com/juglanshutao-sudo/codex-random/commit/df003483f9b4e7dc8f5a65edb482518c2b3e8724) |
| P06 | [叠层文件谱](../../../tar-lineage--f9ea--p06/) · 实用软件 | 应用 OCI 层覆盖及删除标记，回答文件在哪层消失或改变。用 Docker 官方 hello-world 层检验 /hello 的路径和内容。 | [官方层查询](../../../tar-lineage--f9ea--p06/evidence/hello-world.json) | [V3 已通过](../../../tar-lineage--f9ea--p06/REVIEW.md) · [df003483](https://github.com/juglanshutao-sudo/codex-random/commit/df003483f9b4e7dc8f5a65edb482518c2b3e8724) |
| P07 | [发票舍入账](../../../invoice-rails--f9ea--p07/) · 实用软件 | 追踪单价、折让、税额与应付额，给出违反的规则和原始字段。公开 UBL 样票应付 EUR 1,656.25，另验负数、精度和容差。 | [固定样票复验](../../../invoice-rails--f9ea--p07/evidence/v3-public-retrieval.json) | [V3 已通过](../../../invoice-rails--f9ea--p07/REVIEW.md) · [31066819](https://github.com/juglanshutao-sudo/codex-random/commit/31066819b9f0d6ebad21b4ca04607239b48da45a) |
| P08 | [桥牌轮转稽核](../../../movement-docket--f9ea--p08/) · 实用软件 | 比较排定表与现场表，识别错发、实体副本和共用牌组。重现 EBU 八桌案例第二轮第四桌的错发，可导出牌手个人路线。 | [错发对照](../../../movement-docket--f9ea--p08/evidence/ebu-comparison.txt) | [V3 已通过](../../../movement-docket--f9ea--p08/REVIEW.md) · [53e1e246](https://github.com/juglanshutao-sudo/codex-random/commit/53e1e24679ecf618b04334ee57113c8b80fd65a8) |
| P09 | [书口阶梯画](../../../book-edge--f9ea--p09/) · 创作工具 | 从两幅图生成逐叶色带，再从导出的颜料图重建闭合与扇开视图。72 叶样本附 13 页 A4 制作单和五种测量情形。 | [工坊 PDF](../../../book-edge--f9ea--p09/demo/workshop.pdf) | [V3 已通过](../../../book-edge--f9ea--p09/REVIEW.md) · [2d1d8bf1](https://github.com/juglanshutao-sudo/codex-random/commit/2d1d8bf18c9168aee97f78426cd657c15299cc2e) |
| P10 | [双倍收镖簿](../../../dart-finish--f9ea--p10/) · 游戏 | 逐镖记录命中和爆镖回退，比较有限轮数内的收镖策略。模拟投手余 45 分、两轮时，自适应策略的模型胜率为 86.643%，对照为 80.927%。 | [终端实玩](../../../dart-finish--f9ea--p10/evidence/terminal-checkout.png) | [V3 已通过](../../../dart-finish--f9ea--p10/REVIEW.md) · [2d1d8bf1](https://github.com/juglanshutao-sudo/codex-random/commit/2d1d8bf18c9168aee97f78426cd657c15299cc2e) |
| P11 | [先修课排程册](../../../dependency-docket--f9ea--p11/) · 基础系统 | 同时考虑先修、周期与学分容量，导出可验排期。独立逆向枚举确认十二门示例课七学期无解，八学期恰有 580 个最短方案。 | [课程可选学期](../../../dependency-docket--f9ea--p11/evidence/meteorology-options.json) | [V3 已通过](../../../dependency-docket--f9ea--p11/REVIEW.md) · [53e1e246](https://github.com/juglanshutao-sudo/codex-random/commit/53e1e24679ecf618b04334ee57113c8b80fd65a8) |
| P12 | [容器量取证明器](../../../jug-calendar--f9ea--p12/) · 基础系统 | 精确计算最短路线数，可按序号取出并独立验算路线。十三只容器例有 6,227,020,800 条最短路，实测了首条、中间序号与末条。 | [大序号核验](../../../jug-calendar--f9ea--p12/evidence/v3-range.txt) | [V3 已通过](../../../jug-calendar--f9ea--p12/REVIEW.md) · [0c3f30d6](https://github.com/juglanshutao-sudo/codex-random/commit/0c3f30d65d2960145a2ed9e1671b5362ffadc1ed) |
| P13 | [夜谱刻版](../../../nocturne-press--f9ea--p13/) · 视觉交互 | 用种子排布星点和星群，可局部检视、导出 SVG、保存并重开参数。重新渲染的导出版与浏览器画面逐像素核对。 | [工作台截图](../../../nocturne-press--f9ea--p13/evidence/final-desktop.png) | [V3 已通过](../../../nocturne-press--f9ea--p13/REVIEW.md) · [ba0b4f77](https://github.com/juglanshutao-sudo/codex-random/commit/ba0b4f773a60a5fc4265fddd35015cbea53009ae) |
| P14 | [盐港交易日](../../../brine-exchange--f9ea--p14/) · 游戏 | 交易价格、航程和舱容共同决定能否签约。首航同样完成两单，仅按契约备货有 190 枚，额外合理配货可带回 206 枚并获签。 | [装载规划截图](../../../brine-exchange--f9ea--p14/evidence/final-planner.png) | [V3 已通过](../../../brine-exchange--f9ea--p14/REVIEW.md) · [0c475aab](https://github.com/juglanshutao-sudo/codex-random/commit/0c475aabbed5a3c57dce1febe8361b52dfd8cd4b) |
| P15 | [帘幅对花裁剪台](../../../curtain-match--f9ea--p15/) · 创作工具 | 用离散花位优化整幅裁序，可按粉线核对偏差。公开四幅算例用布 11,600 mm，较悬挂顺序节省 720 mm。 | [裁剪票 PDF](../../../curtain-match--f9ea--p15/evidence/studio-ticket.pdf) | [V3 已通过](../../../curtain-match--f9ea--p15/REVIEW.md) · [2d1d8bf1](https://github.com/juglanshutao-sudo/codex-random/commit/2d1d8bf18c9168aee97f78426cd657c15299cc2e) |
| P16 | [节拍辨型器](../../../motif-decode--f9ea--p16/) · AI 工作流 | 从真实 MIDI 片段训练节拍分类与拒识。九个留出已知片段的 54 个循环移位，正确数从 31 升至 48，六个未知片段的 36 个移位均被拒识。 | [分组评价](../../../motif-decode--f9ea--p16/evidence/v3-evaluation.json) | [V3 已通过](../../../motif-decode--f9ea--p16/REVIEW.md) · [64b40df2](https://github.com/juglanshutao-sudo/codex-random/commit/64b40df2febb217d7fd065cf6d640cadbc175abe) |

## 开发、登记与验收

启动时读取默认分支 `36bfbe02` 的说明书和 63 个历史项目摘要。比较候选后，在共同登记中重查同类机制，遇并发冲突后重选或重排。有效接纳顺位为 1006–1021，初始登记提交为 `fc81f43b`。未进入最终登记的窄峰积分及原堆实验等保存在立项记录中。[历史与候选比较](discovery/README.md) · [登记快照](claims.json) · [共同登记分支](https://github.com/juglanshutao-sudo/codex-random/tree/lab/coordination/registry/20261201-f9ea0616)

Linux 环境运行 Python、Node.js、Chromium 与各项目声明的库。主智能体负责登记、Git 写入和整合，16 位项目负责人按实际六个子席位分波工作。研究的文献与方法由两位独立评审分别承担，复现由第三人另做。其他项目交叉派评，主智能体也独立评审了 P02 与 P08。制作类、艺术和游戏的读回检查包括实际导出、真实运行截图或终端操作。[派单与验收约定](owners.md) · [执行环境与设计参照](execution.md) · [24 份评审与独立程序](reviews/)

第 5.2 节需求计数使用以下六项有具体工作流程、公开依据和可观察输出改进的项目。P05 对应 NLS 盲文出版交付规范，P06 对应 Dive 的镜像层排查问题，P07 对应 Peppol 单据接收与审核，P08 对应 EBU 已发表的错发案例，P11 对应注册处学业计划流程及真实课程规则，P15 对应制帘用量提问及工坊公开算例。公开案例验证了工具能够处理相应任务，用户采用和节时仍待实际观察。[P05](../../../braille-cells--f9ea--p05/DESIGN.md) · [P06](../../../tar-lineage--f9ea--p06/DESIGN.md) · [P07](../../../invoice-rails--f9ea--p07/README.md) · [P08](../../../movement-docket--f9ea--p08/docs/sources.md) · [P11](../../../dependency-docket--f9ea--p11/README.md) · [P15](../../../curtain-match--f9ea--p15/DESIGN.md)

四项探索的主结论均在各自预设范围内获得支持。P01 单条链仍有明显误差。P02 的差值来自有限小堆及指定移动预算。P03 中换用另一种错点几何后，估计量的优势会改变。P04 将停站时长增至 8 秒后，区间跨过零。这些限制与原始数据、反例和额外实验一并保留。[P01](../../../doorway-chain--f9ea--p01/PROTOCOL.md) · [P02](../../../pin-compact--f9ea--p02/ITERATIONS.md) · [P03](../../../leverage-line--f9ea--p03/STUDY.md) · [P04](../../../lift-traffic--f9ea--p04/README.md)

## 复现与保存位置

批次负责人在同一冻结源码快照上，为每个项目单独取出 Git 归档，按项目运行测试、实验或浏览器流程。P13–P15 涉及 Chromium 和本地页面服务，需安装 Python Playwright 和 Chromium，并允许回环监听。测试可用 CHROMIUM 指定浏览器。网页体验可在项目目录按 README 启动本地服务。P09 和 P15 已核对数字 PDF 的尺寸，实物印刷、颜料渗透、布料伸缩与现场裁剪均未测。P16 原始录音摘录数为 30，另有 60 个等比变速衍生样本，留出集按原始片段分组。[逐项命令与退出状态](validation.json) · [版本、源文件指纹与评审映射](receipts.json)

在完整克隆的仓库根目录运行以下命令，检查批次登记、源码指纹、独立评审、成品路径与全库索引。浅克隆或只取默认分支的检出，需要先取得批次分支的源提交。

```sh
git fetch origin lab/20261201-f9ea0616
python3 _lab/batches/20261201-f9ea0616/verify.py
python3 _lab/catalog/build.py --check
```

表中提交定位每项被验收的产品源码。开发分支保存 V0–V3 的阶段历史，默认分支保存终版项目、报告与统一索引。共同登记中的完成回执记录实际整合提交。[开发分支](https://github.com/juglanshutao-sudo/codex-random/tree/lab/20261201-f9ea0616) · [默认分支作品索引](../../../_lab/catalog/README.md) · [本报告的整合历史](https://github.com/juglanshutao-sudo/codex-random/commits/main/_lab/batches/20261201-f9ea0616/report.md)
