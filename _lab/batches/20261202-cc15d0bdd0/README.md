# 作品实验册 · 20261202-cc15d0bdd0

这批 16 件作品有 4 个经过实验检验的研究问题、4 个有公开需求和真实样本的实用工具，以及 8 件游戏、艺术、创作工具与语言系统。每件作品保留源码、样例、运行方法、初审、改动与独立复验。

## 从这里体验

在仓库根目录执行下面命令，打开终端显示的本机地址。展册可按类别和机制筛选；其中的词局和版画工作台可以直接操作。研究可打开图版与原始数据，声音作品可直接播放。服务器仅监听回环地址。

```sh
python3 -B _lab/batches/20261202-cc15d0bdd0/preview.py
```

也可直接阅读本页并进入各项目目录。建议先在 P10 拖动一条扫线留两次印样，再听 P16 的双手鼓刷，最后在 P02 比较同样六个翻转落到不同交织深度时的结果。

| 槽位与类别 | 说明与运行 | 实际结果或体验 | 演示与审查 |
|---|---|---|---|
| P01 · F | [顺序留下多少分](../../../crossover-ledger--cc15d0bdd0--p01/README.md) | 在 48+48 人的加性模型里，两种估计器的理论均方误差在携带效应差的绝对值≈1.354 处分界。近交点的有限模拟无法分辨，改变逐期误差相关也会翻转排序。 | [V3 演示](../../../crossover-ledger--cc15d0bdd0--p01/results/comparison.png) · [独立复验](reviews/P01/) |
| P02 · F | [突发织边](../../../burst-selvedge--cc15d0bdd0--p02/README.md) | 同样六位连续翻转，错误交付从 93/251 增至 176/251；两种深度下已交付帧的条件错误率均为 100%。可以逐位追踪拒收如何变为误纠。 | [V3 演示](../../../burst-selvedge--cc15d0bdd0--p02/evidence/risk.png) · [独立复验](reviews/P02/) |
| P03 · F | [重项逆流](../../../counter-current--cc15d0bdd0--p03/README.md) | 同一组 2,000 个键事件先后到达可把重项召回从 1/4 改为 4/4。另在 12,600 个小排列中，1,080 个会仅因改名改变误报或漏报数。 | [V3 演示](../../../counter-current--cc15d0bdd0--p03/evidence/order-effects.png) · [独立复验](reviews/P03/) |
| P04 · F | [叠窗自由度](../../../overlap-degrees--cc15d0bdd0--p04/README.md) | 同一批 4,096 条白噪声中，19 Hz 逐点覆盖从 85.57% 提到 95.51%。有色噪声直流处另以加权卡方计算双尾误差和窗平滑偏差。 | [V3 演示](../../../overlap-degrees--cc15d0bdd0--p04/evidence/default/coverage.png) · [独立复验](reviews/P04/) |
| P05 · C | [同行时标](../../../track-twins--cc15d0bdd0--p05/README.md) | 将 Garmin 带时轨迹按原槽位转为 GPX。缺坐标时保留后续点的真实时间；50,000 点样本用独立 XML 解析器逐点核实。 | [V3 演示](../../../track-twins--cc15d0bdd0--p05/evidence/edge705/audit.json) · [独立复验](reviews/P05/) |
| P06 · C | [积温切片](../../../degree-slice--cc15d0bdd0--p06/README.md) | 日温度极值与 NOAA 逐小时测温按同一组完整日比较；进一步用同站 4,032 个五分钟区间区分估算误差与小时采样误差。 | [V3 演示](../../../degree-slice--cc15d0bdd0--p06/evidence/fine-summary.json) · [独立复验](reviews/P06/) |
| P07 · C | [晶位合账](../../../disorder-seats--cc15d0bdd0--p07/README.md) | 真实期刊 CIF 中两个无序组各含八个位点。从原子行追溯标称值分歧；共同一倍标准不确定度允许占据和在 0.992–1.008 内，仍保留待审。 | [V3 演示](../../../disorder-seats--cc15d0bdd0--p07/evidence/v3-real.txt) · [独立复验](reviews/P07/) |
| P08 · C | [星历成对](../../../epoch-pair--cc15d0bdd0--p08/README.md) | 从带损坏和重复的历史档案筛选指定历元前的有效 TLE。Vallado 验证档筛出 29 个对象，导出再开仍为 29 个，冲突记录可追到原始行。 | [V3 演示](../../../epoch-pair--cc15d0bdd0--p08/evidence/v3-full.json) · [独立复验](reviews/P08/) |
| P09 · B | [词尾质询](../../../ghost-deposition--cc15d0bdd0--p09/README.md) | 七轮双人词局导出的判罚为 5∶2。新会话可逐手定位原字串、质询人和罚字，活动局公开记录不会泄露尚未揭开的私证。 | [V3 演示](../../../ghost-deposition--cc15d0bdd0--p09/evidence/v3/desktop-match.json) · [独立复验](reviews/P09/) |
| P10 · A | [交错印痕](../../../crossing-impressions--cc15d0bdd0--p10/README.md) | 同一扫线上的多个交点可逐个辨认；可用滑杆比较两张旧印样，逐色借墨制作第三张，再导出纯净的合印和单墨版。 | [V3 演示](../../../crossing-impressions--cc15d0bdd0--p10/index.html) · [独立复验](reviews/P10/) |
| P11 · D | [交脊实形](../../../hip-trace--cc15d0bdd0--p11/README.md) | 两张 1∶25 展开纸样的交脊边均量得 131.522396 mm。窄片靠单线、双线对接；另有垂直脊线测量的可裁折角样板。 | [V3 演示](../../../hip-trace--cc15d0bdd0--p11/examples/pattern/face-A.svg) · [独立复验](reviews/P11/) |
| P12 · D | [非八度键盘铸谱](../../../keymap-foundry--cc15d0bdd0--p12/README.md) | 含跳键的非八度键盘可导出 MIDI 调律消息；两种布局演奏同一首《折梯》，独立读回音高并与 WAV 逐音核对。 | [V3 演示](../../../keymap-foundry--cc15d0bdd0--p12/demo/stride2/stair.wav) · [独立复验](reviews/P12/) |
| P13 · G | [状态回廊](../../../history-chamber--cc15d0bdd0--p13/README.md) | 从同一事件字母表找到区分浅、深历史策略的最短四步输入，左右轨迹分别落在 draft、proof，均可独立重放。 | [V3 演示](../../../history-chamber--cc15d0bdd0--p13/evidence/witness.txt) · [独立复验](reviews/P13/) |
| P14 · G | [首拍时钟](../../../initial-clock--cc15d0bdd0--p14/README.md) | 以 why 从某个输出拍号逐步回到实际输入、分支及上一拍样本，能解释“当前值为什么还是空的”。表格与记录可按声明复演。 | [V3 演示](../../../initial-clock--cc15d0bdd0--p14/evidence/v3-demo.txt) · [独立复验](reviews/P14/) |
| P15 · G | [单位根拆账](../../../unity-factors--cc15d0bdd0--p15/README.md) | 单位根的阶数、重数和余因子一起出证。核验器既能识别藏在余因子里的遗漏，也能拒绝少保留零根的证书；另有 9,216 阶基准。 | [V3 演示](../../../unity-factors--cc15d0bdd0--p15/examples/mixed.certificate.json) · [独立复验](reviews/P15/) |
| P16 · D | [刷痕声谱](../../../brush-contact--cc15d0bdd0--p16/README.md) | 原创双手鼓刷《潮汐表》长 13.333 秒；短句《探水》可在同增益下比较扫向、压力和材质，连 8 ms 触点也能从图上定位。 | [V3 演示](../../../brush-contact--cc15d0bdd0--p16/demo/performance.wav) · [独立复验](reviews/P16/) |

[整批核心复跑记录](evidence/core-replay.txt) · [桌面展册截图](evidence/exhibit-1280.png) · [手机展册截图](evidence/exhibit-390.png)

## 复现、归属与条件

从根目录运行 `python3 -B _lab/batches/20261202-cc15d0bdd0/verify.py`，可核对交付文件 SHA-256。`--run` 在临时副本运行项目的核心检查，亦可在命令末指定 P01 等槽位；详细实验、浏览器及媒体复验命令在各项目的 README 和评审中。依赖按各项目说明准备，科研部分使用 NumPy、SciPy、Matplotlib，独立多项式对照使用 SymPy，版画内核测试使用 Node.js。

[原始登记](https://github.com/juglanshutao-sudo/codex-random/tree/213dfb67be39263936050d40b986ff3224e0b8cc/registry/20261202-cc15d0bdd0) · [候选、近邻与取舍](discovery.md) · [逐项目版本与校验和](release.json) · [全部独立评审](reviews/) · [离线展册](exhibit.html)

主智能体为本批独立负责人；P01–P16 各有同号项目负责人。inventory 和 designstudy 分别核查共享登记与指定设计分支。宿主上限为主智能体与最多六个同时活跃的子智能体，按波次复用槽位。研究每项三位独立评审，其他每项一位，作者不签自己的通过结论。评审文件记录真实角色、冻结提交、输入、复验问题与范围。

中途发生过额度中断。恢复时从同一工作区和批次补存成果，没有另开新批。纸样和版画做了数字几何及导出复核，未作实体套印或装配。声音通过媒体播放器和采样检查，当前容器没有物理音频输出；调律验证使用软件接收器。各研究的统计结论只覆盖所列模型、参数与实验。

## 远端交付凭据

默认分支合入后，已逐项比对 16 棵项目目录树、批次目录和公共索引中的项目元数据摘要。共同登记的 16 个槽位均已回读为 `completed_verified`。[交付回执](delivery.json) · [展册独立复验](evidence/exhibit-review.md) · [默认分支整合提交](https://github.com/juglanshutao-sudo/codex-random/commit/635f50a5b10292a04b3afd49f680fce7f4c0621f) · [共享登记完成记录](https://github.com/juglanshutao-sudo/codex-random/tree/fe267f88a7af6b49c90afa8cf41c1a3dd864e192/registry/20261202-cc15d0bdd0)
