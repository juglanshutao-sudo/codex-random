# 20261202-48b7b984 · 批次交付与体验

16 项作品均有独立目录、运行说明、可体验制品或可复现实验。六项探索研究为 P01–P04、P15、P16。立项时单独登记实际工作需求的四项为 P05–P08。所有 16 项均已完成独立终验。P01 的 V3 复验还发现零容差下极小占比被误判恒定，V4 改用精确有理中间量，独立复算覆盖跨 10,000 个十进制数量级的输入。P11 的 V3 复验发现选中圈与分组编辑器失配，推进到 V4 后重新验收。

**从三处开始体验。** 时间短可先看 P10 的无对白短片，两刷时再打开三列镜头对照。想动手可选 P09 的残局，比较一箭落在不同格子时的胜负。想复算一次研究可选 P04，六张牌的同一副牌序能展示三种不同的停手决策。

| 槽位 · 类别 | 源码与运行说明 | 可以实际核查的结果 | 冻结版本与入口 |
|---|---|---|---|
| P01 · F | [百分比里的相关翻转](../../../closure-ratio--48b7b984--p01/README.md) | 同一对支出项在删项后出现相关翻转。逐项核对了 BLS 原表 20 个金额，分别报告实测与合成反例。 | V4 · [演示](../../../closure-ratio--48b7b984--p01/demo/budget.json) · [复验](../../../closure-ratio--48b7b984--p01/reviews/DELIVERY.md) |
| P02 · F | [非欧距离的二维失真](../../../ordination-shift--48b7b984--p02/README.md) | 在真实 Iris 的 150 株样本中，两种地图同为 37 株保持原邻域，却有 5 株在两图中找到不同邻居。 | V3 · [演示](../../../ordination-shift--48b7b984--p02/demo/witness.json) · [复验](../../../ordination-shift--48b7b984--p02/reviews/DELIVERY.md) |
| P03 · F | [相反方向相加以后](../../../compass-harmonics--48b7b984--p03/README.md) | 450 个精确功效值。在同为 5% 的误报率时，四向对称程度足以改变哪种检验更有功效。 | V3 · [演示](../../../compass-harmonics--48b7b984--p03/evidence/v3-matched.csv) · [复验](../../../compass-harmonics--48b7b984--p03/reviews/DELIVERY.md) |
| P04 · F | [只能留下一张的名次窗口](../../../rank-window-stop--48b7b984--p04/README.md) | 枚举 46,233 个排列。六张选前三，三种策略胜率依次为 19/24、4/5、17/20，可重放分岔牌序。 | V3 · [演示](../../../rank-window-stop--48b7b984--p04/evidence/v3/n6-k3-strict.txt) · [复验](../../../rank-window-stop--48b7b984--p04/reviews/DELIVERY.md) |
| P05 · C | [邮件软换行校样](../../../flowed-mail-proof--48b7b984--p05/README.md) | 从 Mozilla 817 字节来件追到合并的物理行，将 24 栏和 72 栏两份输出重开，并检验传输填充。 | V3 · [演示](../../../flowed-mail-proof--48b7b984--p05/demo/width24/proof.txt) · [复验](../../../flowed-mail-proof--48b7b984--p05/reviews/DELIVERY.md) |
| P06 · C | [巡天天区重叠清单](../../../survey-moc-overlap--48b7b984--p06/README.md) | 两份真实巡天地图求交、并、差。RANGE 导出后由 MOCPy 重读，逐个区间与参考结果一致。 | V3 · [演示](../../../survey-moc-overlap--48b7b984--p06/demo/range-galex-sdss/report.json) · [复验](../../../survey-moc-overlap--48b7b984--p06/reviews/DELIVERY.md) |
| P07 · C | [笔记本插图落盘](../../../notebook-attachment-export--48b7b984--p07/README.md) | 真实笔记本中的 PNG 和 SVG 重开后逐字节一致。调换同格或跨格的两张合法图片也会被核查器发现。 | V3 · [演示](../../../notebook-attachment-export--48b7b984--p07/demo/lesson/book.md) · [复验](../../../notebook-attachment-export--48b7b984--p07/reviews/DELIVERY.md) |
| P08 · C | [书目年代取证表](../../../marc-date-facets--48b7b984--p08/README.md) | 同一条模糊闰日记录查询 1971 年排除、1972 年保留。报告可同时交付相容年与窗口外实例。 | V3 · [演示](../../../marc-date-facets--48b7b984--p08/demo/README.md) · [复验](../../../marc-date-facets--48b7b984--p08/reviews/DELIVERY.md) |
| P09 · B | [余地棋室](../../../chamber-arrows--48b7b984--p09/README.md) | 滑后射墙、分区纹理、胜负证书与变例回放。独立试玩走完 6×6 和 10×10 两盘。 | V3 · [演示](../../../chamber-arrows--48b7b984--p09/index.html) · [复验](../../../chamber-arrows--48b7b984--p09/reviews/DELIVERY.md) |
| P10 · A | [守梯人的三次点头](../../../portrait-in-the-lift--48b7b984--p10/README.md) | 38.75 秒、620 帧原创无对白短片。三次点头各 32 帧，逐帧相同，另有完整前后镜头对照片。 | V3 · [演示](../../../portrait-in-the-lift--48b7b984--p10/film/three-nods.mp4) · [复验](../../../portrait-in-the-lift--48b7b984--p10/reviews/DELIVERY.md) |
| P11 · D | [手鞠菊绣球面工坊](../../../kiku-stitch-globe--48b7b984--p11/README.md) | 拖动定位点、逐针叠线、保存重开并导出 17 页针路卡。删除与撤销后的圈组选取、图纸中文名经专门复查。 | V4 · [演示](../../../kiku-stitch-globe--48b7b984--p11/index.html) · [复验](../../../kiku-stitch-globe--48b7b984--p11/reviews/DELIVERY.md) |
| P12 · A | [刷子过桥时的口哨](../../../whistle-under-the-brush--48b7b984--p12/README.md) | 32 秒原作有九处口哨静音，可拆轨核对。四人听记材料平衡比较顺序，每次生成的条件与源音轨可按采样比对。 | V3 · [演示](../../../whistle-under-the-brush--48b7b984--p12/audio/bridge.wav) · [复验](../../../whistle-under-the-brush--48b7b984--p12/reviews/DELIVERY.md) |
| P13 · G | [互递归的下降证据](../../../descent-closure--48b7b984--p13/README.md) | 自动生成下降或缺证路径；独立工具复乘证书，旧格式仍可读。以 20 个程序与 4 类篡改复核。 | V3 · [演示](../../../descent-closure--48b7b984--p13/evidence/weave-certificate.json) · [复验](../../../descent-closure--48b7b984--p13/reviews/DELIVERY.md) |
| P14 · G | [有几圈才是边界](../../../torsion-chains--48b7b984--p14/README.md) | 把闭链的阶和填充写回原来的有向边与面。一份 18 阶矩阵的面置换曾导致出证失败，修订后重放原输入。 | V3 · [演示](../../../torsion-chains--48b7b984--p14/evidence/mixed-certificate.json) · [复验](../../../torsion-chains--48b7b984--p14/reviews/DELIVERY.md) |
| P15 · F | [回线何时忘记](../../../relay-memory--48b7b984--p15/README.md) | 场值和磁化完全相同的两种历史，在相同探针下可以分出两个读数；可查最短前史与饱和后的可达状态。 | V3 · [演示](../../../relay-memory--48b7b984--p15/evidence/demo/loop.svg) · [复验](../../../relay-memory--48b7b984--p15/reviews/DELIVERY.md) |
| P16 · F | [哪根支柱在承重](../../../string-obstacle--48b7b984--p16/README.md) | 求解支柱精确临界载荷。八组对齐与错开网格区分节点、整条弦形和总反力的误差。 | V3 · [演示](../../../string-obstacle--48b7b984--p16/evidence/profile.svg) · [复验](../../../string-obstacle--48b7b984--p16/reviews/DELIVERY.md) |

A 为视觉与声音作品，B 为完整游戏，C 为实用软件，D 为创作工具，F 为工程与科研，G 为基础系统。各作品首页列出使用方式、限制和出处。

## 如何只检出本批作品

```sh
git clone --filter=blob:none --sparse --single-branch -b main https://github.com/juglanshutao-sudo/codex-random.git
cd codex-random
git sparse-checkout set --no-cone '/*--48b7b984--*/' '/_lab/batches/20261202-48b7b984/'
python3 _lab/batches/20261202-48b7b984/verify_delivery.py
```

P09 和 P11 在各自目录启动 README 中的本地 HTTP 服务，打开显示的地址。P10 的 MP4、P12 的 WAV 和 P11 的示例 PDF 可直接下载，用常用媒体播放器或 PDF 阅读器打开。研究和命令行项目可以先打开表中的「演示」，观察实际输出，再按项目说明重建。

[16 项最终运行入口实测](audit/final-entries.json) · [独立交付抽验](audit/release-audit.md) · [重复入口检查](smoke_entries.py)

## 立项、审查和保存

本批依照仓库说明书 v4.1 在 Linux 云环境独立运行。主写者 /root 使用一个主智能体及最多六个并行子智能体，16 个项目负责人按波工作。主写者接续承担过 P05、P11、P12、P13 的修订。每个探索项目分别由三位跨项目独立评审检查问题与文献、方法与实现、独立复算与反例。普通项目由独立评审检查使用、实现与交付。P16 负责人仅对另外四项工具签署普通项目评审。28 组项目与评审职责的分配、冻结 SHA、实际终验文件和运行入口均列在[逐项清单](releases.json)。P10 另做了一次独立首看。

立项基线包含 1,183 个索引条目和 1,674 个登记槽位。共同登记序号 1696–1711。Mozilla 的真实邮件、CDS 的巡天足迹、Jupyter 用户贴图导出失败的复现和馆藏机构的编目规则分别支撑 P05–P08。界面项目研读了指定设计分支并实际操作及检查截图。[候选比较与逐项需求来源](candidates.json) · [团队工作约定](BRIEF.md) · [共同登记](https://github.com/juglanshutao-sudo/codex-random/commit/d0e3c8f62335b2344983c7e1206467ee1cc21ccc) · [设计分支版本](https://github.com/juglanshutao-sudo/codex-designer/tree/8485e3bc873d5c6395afc0cfbcbae52560ca8ce3)

## 可验证的边界

- P10 首看意见来自能看图像序列的智能体。P12 的音轨和播放输出可逐样本复验，真人对声音连续性的判断仍缺样本；读者可以使用独立听记卡自行记录。
- P11 的球面几何、纸尺、PDF 内嵌字形和浏览器交互已经验证。实体打印和实际绣球尚未验证。
- 六项研究的结论按各自数据或数学模型报告。P15 属于有限元件和给定探针集合，P16 属于静态弦模型。两项都没有硬件校准记录。
- 审查报告中的临时路径用于标明实际运行位置。可移植的入口、依赖和样本下载说明在各项目 README。公开仓库归档和本地运行是本批的展示方式。

[共享作品索引](../../catalog/README.md) · [本批工作分支](https://github.com/juglanshutao-sudo/codex-random/tree/batch/20261202-48b7b984)
