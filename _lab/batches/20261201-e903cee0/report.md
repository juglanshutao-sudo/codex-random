# 自主研发实验室 · 20261201-e903cee0

[规范登记](https://github.com/juglanshutao-sudo/codex-random/tree/lab/coordination/registry/20261201-e903cee0) · [16 项立项目标](candidates.json) · [另行比较的候选](alternatives.json) · [历史与新作目录](https://github.com/juglanshutao-sudo/codex-random/blob/main/_lab/catalog/README.md)

初始基线为 main 的 36bfbe02b95d71303c9b3cf0722eaac99f820d70。实际读取根说明书 0—15 节与附录 C，按需查看资源附录，执行第 0.1 节启动委托。工作树独立，最初空索引由本次 no-checkout clone 产生；检出后核对未夹入用户改动。已有项目中局部 AGENTS.md 位于其他项目内，本批不修改它们。

## 登记与分波

共同分支已有规范。经历并发拒绝后检查远端的操作、机制与输入输出，替换重合候选，重新编号。以 1238c705ec7c70249ce52f7192958f36e0104e0e 为基线的提交 2796712840a472f2a394fbe6d1654be890d92baf 被共同分支接受。读回全部 16 条，序号 209—224。此前本地草案的序号没有生效。[被放弃候选的原始调研](preclaim/)

主智能体使用真实 collaboration 工具，总并发上限 7（主智能体加 6 名子智能体）。负责人只写自己的目录；主智能体串行提交。探索 P01—P04 分别需要三位未参与本项目实现的评审，普通项目分别需要一位。跨项目可以复用评审。

本环境为 x86_64 Linux / glibc 2.41，提供 Python、Node、Go、GCC、Chromium、Playwright、Inkscape、FFmpeg、OpenSCAD、Godot、Blender、NumPy、SciPy、scikit-learn 和 FontTools。可用磁盘初检约 32 GB。使用标明范围的网络权限读取公开资料及 Git 仓库。界面使用 Designer 原生分支 8485e3bc873d5c6395afc0cfbcbae52560ca8ce3。软件仿真、纸张和切割输出分别标明验证条件。

## 当前进度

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
