# 批次 20261202-bcb7c28963 交付报告

16 个槽位全部完成 V3 并通过独立复验。P01–P04 完成四项探索研究，七个项目具有可查的实际工作流依据。七类作品均有交付。下表的作品名通向源码和运行说明，样例通向实际输出。

首次体验可从 P09 开始，第一班只需三步即可掌握潮水与配载。想直接拿到实物模板可看 P10 的 A4 PDF。读研究结果建议打开 P03 的增益标定图，先观察覆盖率怎样变化，再从原始观测重算。

| 槽位 | 项目与源码 | 类别 | 值得体验的操作 | 实际验证 | 状态与入口 |
|---|---|---|---|---|---|
| P01 | [巡检间的失效分布](../../../interval-mass--bcb7c28963--p01/) | F | 比较中点经验分布与区间删失估计，辨认调查日历对识别区间和误差的影响。 | 240 个主拟合，另有 480 个日历敏感性拟合；五次等预算巡检也按早排和晚排分组。 | 已完成 · [样例](../../../interval-mass--bcb7c28963--p01/results/overlap.json) · [评审](../../../interval-mass--bcb7c28963--p01/docs/reviews/README.md) |
| P02 | [库存转运实验台](../../../freight-lots--bcb7c28963--p02/) | F | 让每次开线的固定费用进入决策，可逐条核算精确解和启发式调货清单。 | 主实验含 192 个网络和 768 份方案。128 个新网络上，多起点方案改善 23 个，119 个达到最优。 | 已完成 · [样例](../../../freight-lots--bcb7c28963--p02/examples/conflict.json) · [评审](../../../freight-lots--bcb7c28963--p02/docs/reviews/README.md) |
| P03 | [墙体热响应反演](../../../wall-inverse--bcb7c28963--p03/) | F | 在同一残差面上观察多个等效材料参数，再用独立增益标定检验假设。 | 模拟幅值统一放大 20% 后，仍把增益固定为 1 时，物理真值覆盖为 0/96；加入独立参考读数后为 88/96。 | 已完成 · [样例](../../../wall-inverse--bcb7c28963--p03/results/calibration.png) · [评审](../../../wall-inverse--bcb7c28963--p03/docs/reviews/README.md) |
| P04 | [位图交集实验](../../../bitmap-census--bcb7c28963--p04/) | G | 把文件大小、逻辑访问量和实测耗时分开，可以找到阈值规则翻转的输入。 | 240 组配置与集合真值一致；主试验逻辑读量下降 87.37%，48 组稀疏实验包含反例。 | 已完成 · [样例](../../../bitmap-census--bcb7c28963--p04/evidence/primary.csv) · [评审](../../../bitmap-census--bcb7c28963--p04/docs/reviews/README.md) |
| P05 | [档案实体盒调卷单](../../../findingaid-pulls--bcb7c28963--p05/) | C | 从 EAD3 的馆藏层级追到真正需调出的盒，并从保存的申请单倒查 XML 来源。 | 美国档案工作者协会样例复核出三盒，分别指向 4、5、3 个来源；新验收覆盖档号继承与回读。 | 已完成 · [样例](../../../findingaid-pulls--bcb7c28963--p05/evidence/harbor-slip.txt) · [评审](../../../findingaid-pulls--bcb7c28963--p05/docs/reviews/README.md) |
| P06 | [字体源组件闭包](../../../ufo-dependencies--bcb7c28963--p06/) | C | 指定复合字形，找齐所在图层的组件、图像及位置，导出后重新打开核对轮廓。 | 在原创 UFO 和来自 DejaVu Sans 的真实字形上重开子集，与源包逐命令比较，并检查损坏的 PNG/APNG。 | 已完成 · [样例](../../../ufo-dependencies--bcb7c28963--p06/evidence/demo-trace.json) · [评审](../../../ufo-dependencies--bcb7c28963--p06/docs/reviews/README.md) |
| P07 | [绣框走针预检](../../../stitch-envelope--bcb7c28963--p07/) | C | 从 DST 机码解出针线和跳针，选择原点或图案中心，定位第一次出框的位置。 | 三个样本共 7,532 条指令，两种定位共 15,064 个终点；逐段检验包含穿过框角又出框的情况。 | 已完成 · [样例](../../../stitch-envelope--bcb7c28963--p07/evidence/v2-corner.svg) · [评审](../../../stitch-envelope--bcb7c28963--p07/docs/reviews/README.md) |
| P08 | [旧调查表备注交接簿](../../../memo-fieldbook--bcb7c28963--p08/) | C | 把 DBF 单元格连回 DBT 块，保留软删除行、异常日期、跨块备注的原始出处。 | 与 GDAL 核对 QGIS 样本的 27 个单元格；独立 DB3 写入器生成的样本中五段备注与 dbfread 对齐。 | 已完成 · [样例](../../../memo-fieldbook--bcb7c28963--p08/evidence/survey-export/manifest.json) · [评审](../../../memo-fieldbook--bcb7c28963--p08/docs/reviews/README.md) |
| P09 | [苇渡 · 三班摆渡记](../../../reed-ferry--bcb7c28963--p09/) | B | 观察潮窗和吃水后选客配载，比较眼下的船次怎样改变后两步的机会。 | 独立遍历给出三关最短 3、5、12 步；浏览器复验等潮撤销、重开和航前推演。 | 已完成 · [样例](../../../reed-ferry--bcb7c28963--p09/evidence/desktop.png) · [评审](../../../reed-ferry--bcb7c28963--p09/docs/reviews/README.md) |
| P10 | [屈折纸工坊](../../../flexagon-atelier--bcb7c28963--p10/) | D | 给三面的 18 个扇区配图，从双面纸带和四步叠层指引还原图案。 | 逐项复查双面投影与纸带接缝；实际导出单页 A4 PDF，附横纵两轴的 40 毫米校准。 | 已完成 · [样例](../../../flexagon-atelier--bcb7c28963--p10/evidence/print-A4.pdf) · [评审](../../../flexagon-atelier--bcb7c28963--p10/docs/reviews/README.md) |
| P11 | [双语词对齐工作台](../../../word-pair-atelier--bcb7c28963--p11/) | E | 从平行句训练双向词典，查看单词对应及置信度，再检查人工订正的效果。 | 在 10 句留出集上 F1 为 0.857，顺序基线为 0.550；另与上游 atools 对照，515 组扩边结果逐边一致。 | 已完成 · [样例](../../../word-pair-atelier--bcb7c28963--p11/evidence/heldout-score.json) · [评审](../../../word-pair-atelier--bcb7c28963--p11/docs/reviews/README.md) |
| P12 | [复式桥牌成绩旅行表](../../../board-traveller--bcb7c28963--p12/) | C | 从定约和墩数重算每桌比赛分，还能查询一桌更正对同牌其他桌和全场名次的影响。 | 核对 12 个独立计分向量及七桌并列案例。一次定约更正使另一桌的 +420 从 1.5 MP 升到 2 MP。 | 已完成 · [样例](../../../board-traveller--bcb7c28963--p12/evidence/v3-correction.txt) · [评审](../../../board-traveller--bcb7c28963--p12/docs/reviews/README.md) |
| P13 | [表达式的最小栈深度](../../../stack-contours--bcb7c28963--p13/) | G | 把算术表达式编译为栈指令，查询某个节点的计算顺序或指定预算首次超限的位置。 | 对 626 棵树穷举 64,979 种次序，并反查非默认右先程序的实际执行栈。 | 已完成 · [样例](../../../stack-contours--bcb7c28963--p13/evidence/capacity.txt) · [评审](../../../stack-contours--bcb7c28963--p13/docs/reviews/README.md) |
| P14 | [林冠议会](../../../canopy-council--bcb7c28963--p14/) | B | 在遮阴和树龄制约下经营林地；把已下的一手换为休整，观察后续种子落点和得分。 | 浏览器完成 24 手棋局与回放，复核结算和反事实重算；保留原棋局以便比较。 | 已完成 · [样例](../../../canopy-council--bcb7c28963--p14/evidence/desktop.png) · [评审](../../../canopy-council--bcb7c28963--p14/docs/reviews/README.md) |
| P15 | [轨迹版画工坊](../../../orbit-etch--bcb7c28963--p15/) | A | 编辑仿射映射之间的转移，按映射观察点层，复刻并导出同一颗种子的版画。 | 实存 2600 × 2200 像素样张；精细参数 0.74 与 0.513 可回读，含双循环图层与浏览器导出。 | 已完成 · [样例](../../../orbit-etch--bcb7c28963--p15/evidence/example-2600.png) · [评审](../../../orbit-etch--bcb7c28963--p15/docs/reviews/README.md) |
| P16 | [树拓扑核对](../../../folio-splits--bcb7c28963--p16/) | G | 忽略无根树的画法差异，区分可以兼容的细化和真正冲突的四叶关系。 | 4,572 条真实路径加 325 处已知冲突，105,625 对可能分裂剪至 596 个候选，找回全部 325 处。 | 已完成 · [样例](../../../folio-splits--bcb7c28963--p16/evidence/comparison.json) · [评审](../../../folio-splits--bcb7c28963--p16/docs/reviews/README.md) |

## 执行与复核

Linux x86-64，CPython 3.12.14、Node.js、NumPy、SciPy、Chromium 及 Playwright。桌面与窄屏浏览器均用于界面验收。各目录说明列出具体版本、数据来源及独立运行命令。A 为视觉与交互，B 为游戏，C 为实用独立软件，D 为创作工具，E 为 AI 工作流，F 为工程与科研，G 为基础系统。

宿主同时支持七个运行槽，主智能体占一槽。16 名项目负责人按可用槽位分波工作。主智能体参加了库存转运、位图实验等项目的实现与回归。另一名助手参与大树规模实验。六名独立评审员承担 24 份项目评审，每个研究项目各有问题、方法和复现三人审查，其余项目各有一名独立评审员。四个有浏览器界面的项目先做只看截图的盲评，再对冻结代码实际操作。修订后交回原审查人，初审和复验记录一并保留。

需求证据采用从业手册、用户操作文档或实际教学活动。它们支持所选工作流，付费意愿与这批作品的外部用户留存未做测量。

## 七项工作流依据

- P05 档案实体盒调卷单。[工作流来源](https://ask.library.yale.edu/archivesatyale/faq/233066)
- P06 字体源组件闭包。[工作流来源](https://robofont.com/documentation/how-tos/adding-and-removing-glyphs/)
- P07 绣框走针预检。[工作流来源](https://inkstitch.org/docs/visualize/)
- P08 旧调查表备注交接簿。[工作流来源](https://files.isric.org/public/documents/ISRIC_TechPap15.pdf#page=48)
- P10 屈折纸工坊。[工作流来源](https://www.auntannie.com/patterns/geometric/tri-hexaflexagon/)
- P11 双语词对齐工作台。[工作流来源](https://www2.statmt.org/moses/?n=FactoredTraining.AlignWords)
- P12 复式桥牌成绩旅行表。[工作流来源](https://web2.acbl.org/documentlibrary/marketing/atoz.pdf#page=43)

## 版本与重现

- [初始环境、候选与共享登记避重](discovery.md)。首次登记提交 [`2e8ebe9a`](https://github.com/juglanshutao-sudo/codex-random/commit/2e8ebe9a02da2cc2cd94aee8fe80a0f949caf463)，实际登记序号为 289–304。
- 所有 V3 源码已在 [`6fb15820e52d`](https://github.com/juglanshutao-sudo/codex-random/tree/6fb15820e52d5c214f94ed8092e087166d663b44) 快照逐项目对照远端目录树。各评审冻结版本中的项目目录树与该快照逐一相同。各项目的 `project.json` 分别保存源码版本、复验版本、评审人、证据相对路径及 SHA-256。
- 主分支的[统一作品索引](../../catalog/README.md)从元数据生成。该批的[共同登记记录](https://github.com/juglanshutao-sudo/codex-random/tree/lab/coordination/registry/20261202-bcb7c28963)保留最终保存回执。可在项目目录直接按 README 复跑，也可在仓库根目录执行 `python3 -B _lab/batches/20261202-bcb7c28963/verify.py --final` 和 `python3 -B _lab/catalog/build.py --check` 核对索引。
- P03 使用模拟热响应，P07 验证 DST 文件与几何，P10 验证浏览器、SVG 和 PDF。实际墙体、刺绣机、实体折纸及印表机误差留待对应设备验证。P11 的语言指标来自随附原创小语料。各项目报告另列仍适用的限制。
