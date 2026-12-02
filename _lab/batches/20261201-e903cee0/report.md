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
| P01 | [Bloom Orchard](../../../bloom-orchard--e903cee0--p01/README.md) | G | 位块式布隆过滤器会多报多少次命中 | 研发及复验通过 | [打开](../../../bloom-orchard--e903cee0--p01/evidence/summary.csv) | [P01-final](reviews/P01-final.md) · [P01-method](reviews/P01-method.md) · [P01-question](reviews/P01-question.md) · [P01-repro](reviews/P01-repro.md) |
| P02 | [Impact Almanac](../../../impact-almanac--e903cee0--p02/README.md) | F | 碰撞在哪一个时间步被看见 | 研发及复验通过 | [打开](../../../impact-almanac--e903cee0--p02/docs/impact-errors.png) | [P02-final](reviews/P02-final.md) · [P02-method](reviews/P02-method.md) · [P02-question](reviews/P02-question.md) · [P02-repro](reviews/P02-repro.md) |
| P03 | [Lantern Survival](../../../lantern-survival--e903cee0--p03/README.md) | F | 删失如何改变平均存活时长 | 研发及复验通过 | [打开](../../../lantern-survival--e903cee0--p03/evidence/bias.png) | [P03-final](reviews/P03-final.md) · [P03-method](reviews/P03-method.md) · [P03-question](reviews/P03-question.md) · [P03-repro](reviews/P03-repro.md) |
| P04 | [Curve Budget](../../../curve-budget--e903cee0--p04/README.md) | F | 在固定顶点预算下保留峰值与形状 | 研发及复验通过 | [打开](../../../curve-budget--e903cee0--p04/results/witnesses.svg) | [P04-final](reviews/P04-final.md) · [P04-method](reviews/P04-method.md) · [P04-question](reviews/P04-question.md) · [P04-repro](reviews/P04-repro.md) |
| P05 | [Bell Orchard](../../../bell-orchard--e903cee0--p05/README.md) | B | 从回声重建钟声乐谱 | V1 已保存，审查中 | [打开](../../../bell-orchard--e903cee0--p05/index.html) | [P05-independent](reviews/P05-independent.md) |
| P06 | [Reed Atlas](../../../reed-atlas--e903cee0--p06/README.md) | D | 把 ABC 旋律编成哨笛指法谱与 MIDI | V1 已保存，审查中 | [打开](../../../reed-atlas--e903cee0--p06/examples/estuary/sheet-01.svg) | [P06-independent](reviews/P06-independent.md) |
| P07 | [Cue Loom](../../../cue-loom--e903cee0--p07/README.md) | C | 按多个同步点校准字幕时轴 | 研发及复验通过 | [打开](../../../cue-loom--e903cee0--p07/evidence/final-cut.srt) | [P07-final](reviews/P07-final.md) · [P07-independent](reviews/P07-independent.md) |
| P08 | [Axis Cabinet](../../../axis-cabinet--e903cee0--p08/README.md) | C | 读出可变字体的轴、命名实例与坐标 | 研发及复验通过 | [打开](../../../axis-cabinet--e903cee0--p08/examples/inspect.txt) | [P08-final](reviews/P08-final.md) · [P08-independent](reviews/P08-independent.md) |
| P09 | [Lumen Rake](../../../lumen-rake--e903cee0--p09/README.md) | C | 从配光测量积分各角区光通量 | V1 已保存，审查中 | [打开](../../../lumen-rake--e903cee0--p09/evidence/gallery-ledger.json) | [P09-independent](reviews/P09-independent.md) |
| P10 | [Marc Folio](../../../marc-folio--e903cee0--p10/README.md) | C | 可逆编辑 MARC21 二进制书目记录 | 研发及复验通过 | [打开](../../../marc-folio--e903cee0--p10/evidence/demo.json) | [P10-final](reviews/P10-final.md) · [P10-independent](reviews/P10-independent.md) |
| P11 | [Cycle Cast](../../../cycle-cast--e903cee0--p11/README.md) | E | 在时间留出集检验自行车需求预测 | V1 已保存，审查中 | [打开](../../../cycle-cast--e903cee0--p11/evidence/forecast-audit.png) | [P11-independent](reviews/P11-independent.md) |
| P12 | [Fivefold Press](../../../fivefold-press--e903cee0--p12/README.md) | A | 用五组网格制作非周期菱形版画 | V1 已保存，审查中 | [打开](../../../fivefold-press--e903cee0--p12/editions/three-studies.pdf) | [P12-independent](reviews/P12-independent.md) |
| P13 | [Version Cairn](../../../version-cairn--e903cee0--p13/README.md) | G | 给出依赖版本解或最小冲突证据 | V1 已保存，审查中 | [打开](../../../version-cairn--e903cee0--p13/evidence/session.lock.json) | [P13-independent](reviews/P13-independent.md) |
| P14 | [Linkage Almanac](../../../linkage-almanac--e903cee0--p14/README.md) | F | 检查四杆机构支路与极限位置 | V1 已保存，审查中 | [打开](../../../linkage-almanac--e903cee0--p14/evidence/lift-guide/trace.svg) | [P14-independent](reviews/P14-independent.md) |
| P15 | [Kerf Folio](../../../kerf-folio--e903cee0--p15/README.md) | D | 用实尺试片校准激光切割接缝 | V1 已保存，审查中 | [打开](../../../kerf-folio--e903cee0--p15/evidence/comb.png) | [P15-independent](reviews/P15-independent.md) |
| P16 | [Parcel Divide](../../../parcel-divide--e903cee0--p16/README.md) | B | 切分果园并让对手先挑一块 | V1 已保存，审查中 | [打开](../../../parcel-divide--e903cee0--p16/index.html) | [P16-independent](reviews/P16-independent.md) |
