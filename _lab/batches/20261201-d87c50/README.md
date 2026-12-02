# 自主研发实验室 · 20261201-d87c50

本批 16 个项目已完成并独立复验。P01 至 P04 是四项预登记探索研究。P05 至 P08 有公开工作流程或缺陷记录支撑，计入四项需求项目。每个项目各占一个槽位。

第一次体验可以从闩门花园开始：踩下踏板改变闸门，再用路线日志比较自己的解和最短解。若想核对工具输出，逐帧典藏提供能逐像素比较的原始动画。若想读研究，短弧量规保留了原始散点，可以亲手重现一次误差极大的拟合。

| 槽位 | 项目与源码 | 类别与机制 | 已复核的结果 | 成品与评审 |
|---|---|---|---|---|
| P01 | [比值罗盘 · Ratio Compass](../../../ratio-compass--d87c50--p01/) | F 工程科研 · 检查相关均值之比的 Fieller 置信集在分母变弱时如何分裂或变得无界。 | 221,184 次高斯试验。针对退化情形的 838 例分类与参照一致。 | [成品](../../../ratio-compass--d87c50--p01/evidence/coverage.png) · [已完成复验](../../../ratio-compass--d87c50--p01/REVIEW.md) |
| P02 | [前向账簿 · Forward Ledger](../../../forward-ledger--d87c50--p02/) | F 工程科研 · 对照精确路径和高精度参考，找出隐马尔可夫模型前向概率下溢的条件。 | 56 个高精度压力条件中，精确输入的双精度对数递推通过 54 个，420 位参照通过全部条件。 | [成品](../../../forward-ledger--d87c50--p02/evidence/results/summary.json) · [已完成复验](../../../forward-ledger--d87c50--p02/REVIEW.md) |
| P03 | [短弧量规 · Arc Calipers](../../../arc-calipers--d87c50--p03/) | F 工程科研 · 从带噪短圆弧恢复半径，对比代数拟合和几何拟合的误差及失效样例。 | 真半径为 1 的困难短弧上，新初值把原有限拟合的 126,712 修正为 1.068。 | [成品](../../../arc-calipers--d87c50--p03/evidence/summary.csv) · [已完成复验](../../../arc-calipers--d87c50--p03/REVIEW.md) |
| P04 | [竞逐时钟 · Competing Clocks](../../../competing-clocks--d87c50--p04/) | F 工程科研 · 使用已知的双故障时钟真值，测量竞争风险估计与净故障概率之间的误差。 | 用 491,520 台模拟机器比较不同故障概率。另在 2,048 个机群中核对各估计量尾部是否仍可估。 | [成品](../../../competing-clocks--d87c50--p04/results/decisions.csv) · [已完成复验](../../../competing-clocks--d87c50--p04/REVIEW.md) |
| P05 | [逐帧典藏 · Frame Reliquary](../../../frame-reliquary--d87c50--p05/) | C 实用软件 · 依 APNG 的局部帧、混合和恢复规则重建逐帧静画与精确时长。 | 用 FFmpeg 独立核对 228,480 个 RGBA 像素，以及七帧合计 97/60 秒的时序。 | [成品](../../../frame-reliquary--d87c50--p05/evidence/lantern-shoal/frame-00004.png) · [已完成复验](../../../frame-reliquary--d87c50--p05/REVIEW.md) |
| P06 | [分块索引图 · Block Atlas](../../../block-atlas--d87c50--p06/) | C 实用软件 · 重建 BGZF 压缩成员的字节位置索引，校验并跨块提取指定字节。 | 8,192 块上的 256 次读取均得到正确字节。复用索引将索引读取量从 33,552,384 降至 131,064 字节。 | [成品](../../../block-atlas--d87c50--p06/evidence/v3-interop.json) · [已完成复验](../../../block-atlas--d87c50--p06/REVIEW.md) |
| P07 | [邀约修订簿 · Invite Ledger](../../../invite-ledger--d87c50--p07/) | C 实用软件 · 按组织者邀请、取消消息的修订顺序还原当前版本及冲突。 | 18 项测试覆盖乱序更新、取消、冲突、批内来源及整批失败的原子性。 | [成品](../../../invite-ledger--d87c50--p07/evidence/bundles.txt) · [已完成复验](../../../invite-ledger--d87c50--p07/REVIEW.md) |
| P08 | [补丁罗盘 · Hunk Compass](../../../hunk-compass--d87c50--p08/) | G 基础系统 · 在已漂移的源文件中寻找统一差异的完整上下文，歧义时列出多个位置。 | 16,065 个短例与穷举结果一致。长例的相等比较从 8,142,849 次降至 50,169 次。 | [成品](../../../hunk-compass--d87c50--p08/evidence/plan.json) · [已完成复验](../../../hunk-compass--d87c50--p08/REVIEW.md) |
| P09 | [闩门花园 · Latch Garden](../../../latch-garden--d87c50--p09/) | B 游戏 · 步入踏板改变闸门连通性，在六座温室中规划路线并撤回试探。 | 键盘与模拟触屏分别通关六关，168 帧回放与实玩画布逐帧相符。 | [成品](../../../latch-garden--d87c50--p09/evidence/final/desktop.png) · [已完成复验](../../../latch-garden--d87c50--p09/REVIEW.md) |
| P10 | [墨点群岛 · Ink Archipelago](../../../ink-archipelago--d87c50--p10/) | A 视觉作品 · 在岛屿密度场上松弛沃罗诺伊质心，将质量分布刻成可复刻的矢量版画。 | 同一幅群岛的 300 dpi 校样上，与邻点连成墨块的深色点从 1,504 个降至 0 个。 | [成品](../../../ink-archipelago--d87c50--p10/editions/narrows-741-4300m-16p-t0.42.png) · [已完成复验](../../../ink-archipelago--d87c50--p10/REVIEW.md) |
| P11 | [无尽音阶谱 · Endless Stair Score](../../../endless-stair-score--d87c50--p11/) | D 创作工具 · 用持续移调、八度声部和音域包络创作可重开的音高幻觉作品。 | 新曲长 9.25 秒。14 个探针和三个段落接缝通过，声道静音、复制、对调均会触发失败。 | [成品](../../../endless-stair-score--d87c50--p11/examples/freight-return/cue.wav) · [已完成复验](../../../endless-stair-score--d87c50--p11/REVIEW.md) |
| P12 | [限长码窑 · Prefix Pottery](../../../prefix-pottery--d87c50--p12/) | G 基础系统 · 在码长上限内求最优前缀码，生成规范码本并核对逐位解码。 | 两种算法在 209 个小例和 20 个较大例上得出相同最优代价，五件原始样品逐字节复现。 | [成品](../../../prefix-pottery--d87c50--p12/evidence/audit-costs.csv) · [已完成复验](../../../prefix-pottery--d87c50--p12/REVIEW.md) |
| P13 | [九面骰局 · Ninefold Dice](../../../ninefold-dice--d87c50--p13/) | B 游戏 · 在非传递骰子的多场对决里排阵、重掷并保存可重放的决定。 | 两个眼前重掷胜率同为 50% 的局面给出相反的全局选择。六个局面的结果经有理数计算复核。 | [成品](../../../ninefold-dice--d87c50--p13/evidence/v3/desktop-last-token.png) · [已完成复验](../../../ninefold-dice--d87c50--p13/REVIEW.md) |
| P14 | [关键一票 · Swing Chamber](../../../swing-chamber--d87c50--p14/) | F 工程科研 · 精确计算加权投票中的摇摆权力与关键排列，并给出联盟见证。 | 936 行配额扫描保持相同的精确结果。18 名参与者的高配额用对偶计算并保留关键联盟见证。 | [成品](../../../swing-chamber--d87c50--p14/evidence/demo.txt) · [已完成复验](../../../swing-chamber--d87c50--p14/REVIEW.md) |
| P15 | [版本堰 · Version Weir](../../../version-weir--d87c50--p15/) | G 基础系统 · 重放快照隔离事务安排，以条件写入和串行执行解释写偏差。 | 245 种交错与独立解释器结果一致。另检验 72 个四事务安排，逐次呈现不变量的破坏与恢复。 | [成品](../../../version-weir--d87c50--p15/evidence/ring.txt) · [已完成复验](../../../version-weir--d87c50--p15/REVIEW.md) |
| P16 | [阵列辨向 · Array Bearings](../../../array-bearings--d87c50--p16/) | F 工程科研 · 在合成多通道声场中扫描延迟求和的方向响应并测量测向歧义。 | 原六个场景通过平移检验。49 次阵列校准产生 392 个留出测向结果，并记录低信噪比使误差升高的条件。 | [成品](../../../array-bearings--d87c50--p16/evidence/classroom/line-whistle/response.png) · [已完成复验](../../../array-bearings--d87c50--p16/REVIEW.md) |

## 运行与复现

在完整克隆的项目目录内运行。各项目 README 记载依赖版本、参数和输出文件。

| 槽位 | 入口 | 独立复验的源码 |
|---|---|---|
| P01 | `python compass.py case --x 0 --y 3` | [0bc59697f1](https://github.com/juglanshutao-sudo/codex-random/tree/0bc59697f1fd7209ebbbbe317c0a1cebff62b53f/ratio-compass--d87c50--p01) |
| P02 | `python ledger.py experiment --out reproduced` | [999bac27bd](https://github.com/juglanshutao-sudo/codex-random/tree/999bac27bd797de5bec10c01cb86a9050b754db3/forward-ledger--d87c50--p02) |
| P03 | `python experiment.py --out reproduced` | [c8a9442d75](https://github.com/juglanshutao-sudo/codex-random/tree/c8a9442d759a61828b716cbf507ae5f360eb12aa/arc-calipers--d87c50--p03) |
| P04 | `python study.py reproduction` | [1d89a82048](https://github.com/juglanshutao-sudo/codex-random/tree/1d89a820487df2b4e6d7c14a570ab92608d0fe44/competing-clocks--d87c50--p04) |
| P05 | `python reliquary.py samples/lantern-shoal.apng my-stills` | [a9047b62d6](https://github.com/juglanshutao-sudo/codex-random/tree/a9047b62d6abb04b23603d8b8614685a77845854/frame-reliquary--d87c50--p05) |
| P06 | `python block_atlas.py slice fixtures/three.bgz 3 6` | [cebf53fe45](https://github.com/juglanshutao-sudo/codex-random/tree/cebf53fe454e80cc1d2b0c011eedd351d780ecdb/block-atlas--d87c50--p06) |
| P07 | `python invite.py examples/inbox/*.ics` | [2f918cdc5f](https://github.com/juglanshutao-sudo/codex-random/tree/2f918cdc5f3aefcfbeaeb1913fb607b5a7a2716a/invite-ledger--d87c50--p07) |
| P08 | `python compass.py fixtures/current.ini fixtures/tune.patch` | [2f918cdc5f](https://github.com/juglanshutao-sudo/codex-random/tree/2f918cdc5f3aefcfbeaeb1913fb607b5a7a2716a/hunk-compass--d87c50--p08) |
| P09 | 用浏览器打开 `index.html` | [acb547bdf6](https://github.com/juglanshutao-sudo/codex-random/tree/acb547bdf68d1dd0c49ac5aa8af7722789ef4909/latch-garden--d87c50--p09) |
| P10 | `python edition.py --plate narrows --seed 741 --out pulls --png` | [acb547bdf6](https://github.com/juglanshutao-sudo/codex-random/tree/acb547bdf68d1dd0c49ac5aa8af7722789ef4909/ink-archipelago--d87c50--p10) |
| P11 | `python stair.py examples/freight-return.json take` | [acb547bdf6](https://github.com/juglanshutao-sudo/codex-random/tree/acb547bdf68d1dd0c49ac5aa8af7722789ef4909/endless-stair-score--d87c50--p11) |
| P12 | `python prefix.py audit examples/counts.json --max-bits 4` | [acb547bdf6](https://github.com/juglanshutao-sudo/codex-random/tree/acb547bdf68d1dd0c49ac5aa8af7722789ef4909/prefix-pottery--d87c50--p12) |
| P13 | 用浏览器打开 `index.html` | [acb547bdf6](https://github.com/juglanshutao-sudo/codex-random/tree/acb547bdf68d1dd0c49ac5aa8af7722789ef4909/ninefold-dice--d87c50--p13) |
| P14 | `python swing.py report examples/river-council.json` | [9ab6c31882](https://github.com/juglanshutao-sudo/codex-random/tree/9ab6c31882b11ede4d32ae1c4264c49eb3fc5e6b/swing-chamber--d87c50--p14) |
| P15 | `python replay.py examples/on-call.json` | [2e292c5879](https://github.com/juglanshutao-sudo/codex-random/tree/2e292c587945a44b86ddf909e4ec2ab5c99ce4d5/version-weir--d87c50--p15) |
| P16 | `python bearings.py examples/classroom.json --out run` | [992bbc23bf](https://github.com/juglanshutao-sudo/codex-random/tree/992bbc23bf112c1140f36a43e308e0d19d834674/array-bearings--d87c50--p16) |

## 组织与验证范围

Linux 云主机的并发上限为七个活跃智能体，含主智能体和六个子智能体。16 个项目分波实施，每项分别有一位负责人。四项探索研究分别由 /root/sources 检查来源与假设、/root/designscan 检查方法与实现、/root 独立复现并核对反例。其他项目由跨项目评审或视觉盲审检查，之后主智能体从冻结的 Git 归档再次运行。最初一次文献审查因宿主额度中断，由另一名实际执行审查的代理完成。

两款游戏均运行于 Chromium 的桌面和模拟触屏环境。版画的墨点比较使用 300 dpi 数字栅格校样。声音项目经过解码与 SDL 磁盘播放验证，真实设备上的听感尚未测量。阵列实验使用合成声场。四项探索结论的边界分别见协议、原始数据与独立评审。项目源码与证据保存在 GitHub，游戏可从本地打开。

[执行环境](environment.md) · [立项与验收目标](charters.json) · [备选题](alternatives.tsv) · [历史查重](discovery/) · [四项需求的来源记录](discovery/needs.md) · [共同登记回执](registration.md) · [启动命令实测](reviews/entrypoints.txt) · [原始评审和命令输出](reviews/) · [全仓作品索引](../../catalog/README.md)

从包含源码历史的仓库根目录可复核交付记录和全局索引。

```sh
python3 _lab/batches/20261201-d87c50/check_release.py --final
python3 _lab/catalog/build.py --check
```

16 个槽位均已闭环。每项的 REVIEW.md 链接最初发现和修正后的复验。共同登记占用序号 449 至 464；批次分支为 `lab/20261201-d87c50`，交付分支为 `main`，登记分支为 `lab/coordination`。

[最终远端回执](remote-receipt.json)记录了核对时的默认分支提交、登记分支提交、每项已审源码、完整 Git 目录树、可体验文件和评审入口。运行 `git fetch origin` 后，用 [check_remote.py](check_remote.py) 从任意完整克隆核对回执。
