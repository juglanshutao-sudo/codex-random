# 自主研发实验室 · 20261201-e903cee0

[规范登记](https://github.com/juglanshutao-sudo/codex-random/tree/lab/coordination/registry/20261201-e903cee0) · [16 项立项目标](candidates.json) · [另行比较的候选](alternatives.json) · [历史与新作目录](https://github.com/juglanshutao-sudo/codex-random/blob/main/_lab/catalog/README.md)

初始基线为 main 的 36bfbe02b95d71303c9b3cf0722eaac99f820d70。实际读取根说明书 0—15 节与附录 C，按需查看资源附录，执行第 0.1 节启动委托。工作树独立，最初空索引由本次 no-checkout clone 产生；检出后核对未夹入用户改动。已有项目中局部 AGENTS.md 位于其他项目内，本批不修改它们。

## 登记与分波

共同分支已有规范。经历并发拒绝后检查远端的操作、机制与输入输出，替换重合候选，重新编号。以 1238c705ec7c70249ce52f7192958f36e0104e0e 为基线的提交 2796712840a472f2a394fbe6d1654be890d92baf 被共同分支接受。读回全部 16 条，序号 209—224。此前本地草案的序号没有生效。[被放弃候选的原始调研](preclaim/)

主智能体使用真实 collaboration 工具，总并发上限 7（主智能体加 6 名子智能体）。负责人只写自己的目录；主智能体串行提交。探索 P01—P04 分别需要三位未参与本项目实现的评审，普通项目分别需要一位。跨项目可以复用评审。

本环境为 x86_64 Linux / glibc 2.41，提供 Python、Node、Go、GCC、Chromium、Playwright、Inkscape、FFmpeg、OpenSCAD、Godot、Blender、NumPy、SciPy、scikit-learn 和 FontTools。可用磁盘初检约 32 GB。使用标明范围的网络权限读取公开资料及 Git 仓库。界面使用 Designer 原生分支 8485e3bc873d5c6395afc0cfbcbae52560ca8ce3。软件仿真、纸张和切割输出分别标明验证条件。

## 本批作品

| 槽位 | 项目及运行入口 | 类别 | 核心体验 | 阶段 | 工件或数据 | 独立评审 |
|---|---|---|---|---|---|---|
| P01 | [Bloom Orchard](../../../bloom-orchard--e903cee0--p01/README.md) | 基础系统 | 分块布隆过滤器会多报多少次命中 | 研发及复验通过 | [示例](../../../bloom-orchard--e903cee0--p01/evidence/summary.csv) · [证据](../../../bloom-orchard--e903cee0--p01/evidence/trials.csv) | [P01-final](reviews/P01-final.md) · [P01-method](reviews/P01-method.md) · [P01-question](reviews/P01-question.md) · [P01-repro](reviews/P01-repro.md) |
| P02 | [Impact Almanac](../../../impact-almanac--e903cee0--p02/README.md) | 工程与科研 | 碰撞在哪一个时间步被看见 | 研发及复验通过 | [示例](../../../impact-almanac--e903cee0--p02/docs/impact-errors.png) · [证据](../../../impact-almanac--e903cee0--p02/data/checks.json) | [P02-final](reviews/P02-final.md) · [P02-method](reviews/P02-method.md) · [P02-question](reviews/P02-question.md) · [P02-repro](reviews/P02-repro.md) |
| P03 | [Lantern Survival](../../../lantern-survival--e903cee0--p03/README.md) | 工程与科研 | 删失如何改变平均存活时长 | 研发及复验通过 | [示例](../../../lantern-survival--e903cee0--p03/evidence/bias.png) · [证据](../../../lantern-survival--e903cee0--p03/evidence/summary.csv) | [P03-final](reviews/P03-final.md) · [P03-method](reviews/P03-method.md) · [P03-question](reviews/P03-question.md) · [P03-repro](reviews/P03-repro.md) |
| P04 | [Curve Budget](../../../curve-budget--e903cee0--p04/README.md) | 工程与科研 | 在固定顶点预算下保留峰值与形状 | 研发及复验通过 | [示例](../../../curve-budget--e903cee0--p04/results/witnesses.svg) · [证据](../../../curve-budget--e903cee0--p04/results/raw.csv) | [P04-final](reviews/P04-final.md) · [P04-method](reviews/P04-method.md) · [P04-question](reviews/P04-question.md) · [P04-repro](reviews/P04-repro.md) |
| P05 | [Bell Orchard](../../../bell-orchard--e903cee0--p05/README.md) | 完整游戏 | 从回声重建钟声乐谱 | 研发及复验通过 | [示例](../../../bell-orchard--e903cee0--p05/index.html) · [证据](../../../bell-orchard--e903cee0--p05/evidence/v3-wild-mobile.png) | [P05-final](reviews/P05-final.md) · [P05-independent](reviews/P05-independent.md) |
| P06 | [Reed Atlas](../../../reed-atlas--e903cee0--p06/README.md) | 创作工具 | 把 ABC 旋律编成哨笛指法谱与 MIDI | 研发及复验通过 | [示例](../../../reed-atlas--e903cee0--p06/examples/estuary/sheet-01.svg) · [证据](../../../reed-atlas--e903cee0--p06/evidence/estuary.ogg) | [P06-final](reviews/P06-final.md) · [P06-independent](reviews/P06-independent.md) |
| P07 | [Cue Loom](../../../cue-loom--e903cee0--p07/README.md) | 实用软件 | 按多个同步点校准字幕时轴 | 研发及复验通过 | [示例](../../../cue-loom--e903cee0--p07/evidence/final-cut.srt) · [证据](../../../cue-loom--e903cee0--p07/evidence/ffprobe.json) | [P07-final](reviews/P07-final.md) · [P07-independent](reviews/P07-independent.md) |
| P08 | [Axis Cabinet](../../../axis-cabinet--e903cee0--p08/README.md) | 实用软件 | 读出可变字体的轴、命名实例与坐标 | 研发及复验通过 | [示例](../../../axis-cabinet--e903cee0--p08/examples/inspect.txt) · [证据](../../../axis-cabinet--e903cee0--p08/evidence/fonttools.json) | [P08-final](reviews/P08-final.md) · [P08-independent](reviews/P08-independent.md) |
| P09 | [Lumen Rake](../../../lumen-rake--e903cee0--p09/README.md) | 实用软件 | 从配光测量积分各角区光通量 | 研发及复验通过 | [示例](../../../lumen-rake--e903cee0--p09/evidence/gallery-ledger.json) · [证据](../../../lumen-rake--e903cee0--p09/evidence/ledalite-comparison.json) | [P09-final](reviews/P09-final.md) · [P09-independent](reviews/P09-independent.md) |
| P10 | [Marc Folio](../../../marc-folio--e903cee0--p10/README.md) | 实用软件 | 可逆编辑 MARC21 二进制书目记录 | 研发及复验通过 | [示例](../../../marc-folio--e903cee0--p10/evidence/demo.json) · [证据](../../../marc-folio--e903cee0--p10/evidence/layout.jsonl) | [P10-final](reviews/P10-final.md) · [P10-independent](reviews/P10-independent.md) |
| P11 | [Cycle Cast](../../../cycle-cast--e903cee0--p11/README.md) | AI 工作流 | 在时间留出集检验逐小时自行车租用量预测 | 研发及复验通过 | [示例](../../../cycle-cast--e903cee0--p11/evidence/forecast-audit.png) · [证据](../../../cycle-cast--e903cee0--p11/evidence/backtest/summary.json) | [P11-final](reviews/P11-final.md) · [P11-independent](reviews/P11-independent.md) |
| P12 | [Fivefold Press](../../../fivefold-press--e903cee0--p12/README.md) | 视觉与交互 | 用五组网格制作非周期菱形版画 | 研发及复验通过 | [示例](../../../fivefold-press--e903cee0--p12/editions/three-studies.pdf) · [证据](../../../fivefold-press--e903cee0--p12/evidence/series.png) | [P12-final](reviews/P12-final.md) · [P12-independent](reviews/P12-independent.md) |
| P13 | [Version Cairn](../../../version-cairn--e903cee0--p13/README.md) | 基础系统 | 求解依赖版本，或导出可验证的极小冲突集 | 研发及复验通过 | [示例](../../../version-cairn--e903cee0--p13/evidence/session.lock.json) · [证据](../../../version-cairn--e903cee0--p13/evidence/conflict.json) | [P13-final](reviews/P13-final.md) · [P13-independent](reviews/P13-independent.md) |
| P14 | [Linkage Almanac](../../../linkage-almanac--e903cee0--p14/README.md) | 工程与科研 | 检查四杆机构支路与极限位置 | 研发及复验通过 | [示例](../../../linkage-almanac--e903cee0--p14/evidence/lift-guide/trace.svg) · [证据](../../../linkage-almanac--e903cee0--p14/evidence/lift-guide/summary.json) | [P14-final](reviews/P14-final.md) · [P14-independent](reviews/P14-independent.md) |
| P15 | [Kerf Folio](../../../kerf-folio--e903cee0--p15/README.md) | 创作工具 | 用实尺试片校准激光切割接缝 | 研发及复验通过 | [示例](../../../kerf-folio--e903cee0--p15/evidence/comb.png) · [证据](../../../kerf-folio--e903cee0--p15/evidence/v3-range.json) | [P15-final](reviews/P15-final.md) · [P15-independent](reviews/P15-independent.md) |
| P16 | [Parcel Divide](../../../parcel-divide--e903cee0--p16/README.md) | 完整游戏 | 切分果园并让对手先挑一块 | 研发及复验通过 | [示例](../../../parcel-divide--e903cee0--p16/index.html) · [证据](../../../parcel-divide--e903cee0--p16/evidence/study.png) | [P16-final](reviews/P16-final.md) · [P16-independent](reviews/P16-independent.md) |

## 各项目实测结果

| 项目 | 能做什么，如何验证 |
|---|---|
| [P01](reviews/P01-final.md) | 每键 8 位、4 次探测时，均匀布局误报率为 2.342%，64 位分块为 3.285%。当四分之一的块承担四分之三的流量时，分块误报率升至 27.576%。 |
| [P02](reviews/P02-final.md) | 对 130 组工况与求解器组合的 4,136 条碰撞事件逐条复算能量账目。另可导出每次反弹的理论峰高并按碰撞序号对照解析值。在独立算例中，离散地板投影额外注入 0.48 J，回弹后的能量甚至高于释放时。 |
| [P03](reviews/P03-final.md) | 64 个种子形成 1,920 个队列实验单元。选择性提早退出观察能使估计偏高或偏低。在有并列事件的示例中，点估计为 3.875 天，可由观测确定的完整队列均值范围为 3.5 至 4 天。 |
| [P04](reviews/P04-final.md) | 同一顶点预算下，极值法保留了 640 个脉冲峰顶中的 608 个，均匀取样保留 60 个。160 组正弦实验中有 57 组的排序随像素误差或信号误差指标而反转。 |
| [P05](reviews/P05-final.md) | 从直接音和延迟回声倒推出敲击次序。六关均在浏览器中完成。另测 513 个种子，产生 416 个不同的目标谱，重启浏览器后能恢复原进度。 |
| [P06](reviews/P06-final.md) | 同一段 ABC 旋律可生成六孔指法练习页和 MIDI。独立解码确认三遍练习共 8,640 ticks，短 A 与谱面的十六分音符占位相符。 |
| [P07](reviews/P07-final.md) | 字幕编辑者可留出同步点检验校时。8 毫秒误差在 7 毫秒门限阻止输出，在 8 毫秒门限放行。FFprobe 重新读出了放行的五条字幕。 |
| [P08](reviews/P08-final.md) | 在 Noto Sans Armenian 2.005 与 2.008 中定位到 27 个移除的命名位置。独立 FontTools 检查在每轴 1,001 个采样位置未发现坐标漂移。 |
| [P09](reviews/P09-final.md) | 把真实灯具 IES 配光文件积分成分区流明。对 73 × 5 测量网格的另一路数值积分核对出总光通量 5,296.65 lm，半数光通量对应半角 115.8587°。 |
| [P10](reviews/P10-final.md) | 可修改 MARC21 重复字段并定位损坏字节。1,123 字节的真实书目记录解码再编码后逐字节相同，追加 UTF-8 子字段后的字节位置也通过核对。 |
| [P11](reviews/P11-final.md) | 用历史租用量提前发出小时预测。16 个留出时点上，每小时平均绝对误差为 57.41 辆，周同期基线为 73.22 辆。另一组检验中，标称 90% 区间实测只覆盖 581/696 小时。 |
| [P12](reviews/P12-final.md) | 通过五组平行网格生成三张 A4 版画和七张单色印版。边缘漏印的回归例经独立栅格比对，修复图与扩大绘制范围的参考图逐像素相同。 |
| [P13](reviews/P13-final.md) | 依赖目录无解时给出可复验的冲突链及去掉约束后的可行解。复验验证了 21 步传递冲突，并在该机器上以中位 0.0186 秒解出 8,000 包的强制依赖链。 |
| [P14](reviews/P14-final.md) | 按装配支路和传动角门限求四杆机构的可行曲柄区间。40° 传动角门限对应的曲柄边界为 100.2347899273°，两条支路均与独立几何推导吻合。 |
| [P15](reviews/P15-final.md) | 将实尺试片与多次测量换算到配合件。对原有宽刀缝反例，复验得出剩余材料宽 2.00 mm，刻字距切割带 1.16 mm。另有 120 组几何导出通过检查。 |
| [P16](reviews/P16-final.md) | 切分者切果园，让对手先挑。结算后可以逐手尝试替代决策。独立求解覆盖 1,056 个局面，并逐一核对三个果园中 87 个局面的 193 种替代选择。 |

## 验收、体验和边界

16 个独立项目均完成 V0—V3，P02 和 P04 在验收中追加 V4。探索项目为 P01—P04。每项都有三位独立评审分别检查问题与文献、实现与比较方法、复现与反例。P05—P16 各有一份独立初评，每项均附针对最终代码的复验结论。16 名真实项目负责人分波工作，评审者只评自己未参与实现的项目，主智能体另承担部分修复、补充实验和集成。

按保守口径，7 项计入真实需求配额。证据来自公开工作流程、实际使用请求或已发表研究。其余作品按艺术、游戏、系统或工程价值交付。

| 槽位 | 服务场景与工作依据 |
|---|---|
| P06 | 哨笛学习者请求从曲子获得指法和试听。ABC、纸谱与 MIDI 的对应关系可重新核对。 [需求与参照](../../../reed-atlas--e903cee0--p06/docs/design.md) |
| P07 | 字幕编辑器已有用多个同步点调整时轴的工作流程。将逐条误差和碰撞交给编辑复核。 [需求与参照](../../../cue-loom--e903cee0--p07/docs/references.md) |
| P08 | 可变字体发行需核对轴、坐标与命名实例。项目用 Noto 实际版本差异验证。 [需求与参照](../../../axis-cabinet--e903cee0--p08/docs/references.md) |
| P09 | 照明设计者使用制造商 IES 配光表比较灯具。以实测样本计算分区光通量。 [需求与参照](../../../lumen-rake--e903cee0--p09/docs/brief.md) |
| P10 | 馆藏导入和批处理工作流要求编辑并检查 MARC 书目记录。真实数据保留字段顺序和字节位置。 [需求与参照](../../../marc-folio--e903cee0--p10/README.md) |
| P11 | 共享单车需求分析已有公开租赁观测与研究。本项目检验可以提前发布的小时预测。 [需求与参照](../../../cycle-cast--e903cee0--p11/docs/references.md) |
| P15 | 激光加工需要用试片选择压配合间隙。项目交付实尺矢量文件、选择记录和可复验的补偿计算。 [需求与参照](../../../kerf-folio--e903cee0--p15/docs/references.md) |

**推荐体验顺序**　先玩 Bell Orchard 的第一张回声谱，再打开 Fivefold Press 的三张 A4 版画。如果关注工程，Linkage Almanac 的传动角门限会改变可用曲柄区间。如果关注研究，Curve Budget 提供同一曲线在两种屏幕宽度下排序反转的实例。

**验证条件**　两个浏览器游戏均在 Chromium 内实操并留存桌面和窄屏截图。印刷作品在 SVG、PDF 或栅格层面核对，哨笛示例从 MIDI 合成音频。机构、碰撞和刀缝均标明仿真或几何边界。共享单车预测仅在记录的城市、时间段和滚动留出集上评估。实体加工和公开网站部署未执行。

## 逐项目复现

[机器可读交付清单](delivery.json)列出各项目的被审提交、逐文件 SHA-256、独立报告和可执行检查。[独立目录测试输出](verification.json)来自每个项目各自的 Git 源码快照。安装项目 README 注明的本地依赖后，可在完整仓库中复核。

~~~sh
python _lab/batches/20261201-e903cee0/verify_delivery.py
python _lab/batches/20261201-e903cee0/verify_delivery.py --run
~~~

源代码保存在 [批次分支](https://github.com/juglanshutao-sudo/codex-random/tree/lab/20261201-e903cee0)，交付材料通过只选本批路径的短事务整合到默认分支。共同登记记录含最终默认分支提交，此后其他团队可继续向前推送。
