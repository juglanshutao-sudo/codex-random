# 自主研发实验室 · 20261201-d87c50

本批共 16 个独立目录。已经独立关闭并通过复验 2 项。达到探索要求 2 项；按预登记的直接需求证据计入 0 项。需求计数保守地只列 P05–P08。

可先从 P09 的门闩谜题、P05 的逐帧还原或 P03 的短弧反例开始。项目目录里的 README 给出可执行命令。截图、声音、原始输出和证据可以分别下载。

| 槽位 | 项目与用途 | 机制与类别 | 状态 | 实际输出与审查 |
|---|---|---|---|---|
| P01 | [比值罗盘 · Ratio Compass](../../../ratio-compass--d87c50--p01/) | F · 检查相关均值之比的 Fieller 置信集在分母变弱时如何分裂或变得无界。 | 已完成 | [示例](../../../ratio-compass--d87c50--p01/evidence/coverage.png) · [审查](../../../ratio-compass--d87c50--p01/REVIEW.md) |
| P02 | [前向账簿 · Forward Ledger](../../../forward-ledger--d87c50--p02/) | F · 对照精确路径和高精度参考，找出隐马尔可夫模型前向概率下溢的条件。 | 已完成 | [示例](../../../forward-ledger--d87c50--p02/evidence/results/summary.json) · [审查](../../../forward-ledger--d87c50--p02/REVIEW.md) |
| P03 | [短弧量规 · Arc Calipers](../../../arc-calipers--d87c50--p03/) | F · 从带噪短圆弧恢复半径，对比代数拟合和几何拟合的误差及失效样例。 | 独立评审中 | [示例](../../../arc-calipers--d87c50--p03/evidence/summary.csv) · [审查](../../../arc-calipers--d87c50--p03/REVIEW.md) |
| P04 | [竞逐时钟 · Competing Clocks](../../../competing-clocks--d87c50--p04/) | F · 使用已知的双故障时钟真值，测量竞争风险估计与净故障概率之间的误差。 | 独立评审中 | [示例](../../../competing-clocks--d87c50--p04/results/decisions.csv) · [审查](../../../competing-clocks--d87c50--p04/REVIEW.md) |
| P05 | [逐帧典藏 · Frame Reliquary](../../../frame-reliquary--d87c50--p05/) | C · 依 APNG 的局部帧、混合和恢复规则重建逐帧静画与精确时长。 | 独立评审中 | [示例](../../../frame-reliquary--d87c50--p05/evidence/lantern-shoal/frame-00004.png) · [审查](../../../frame-reliquary--d87c50--p05/REVIEW.md) |
| P06 | [分块索引图 · Block Atlas](../../../block-atlas--d87c50--p06/) | C · 重建 BGZF 压缩成员的字节位置索引，校验并跨块提取指定字节。 | 独立评审中 | [示例](../../../block-atlas--d87c50--p06/fixtures/three.bgz) · [审查](../../../block-atlas--d87c50--p06/REVIEW.md) |
| P07 | [邀约修订簿 · Invite Ledger](../../../invite-ledger--d87c50--p07/) | C · 按组织者邀请、取消消息的修订顺序还原当前版本及冲突。 | 独立评审中 | [示例](../../../invite-ledger--d87c50--p07/evidence/inbox.txt) · [审查](../../../invite-ledger--d87c50--p07/REVIEW.md) |
| P08 | [补丁罗盘 · Hunk Compass](../../../hunk-compass--d87c50--p08/) | G · 在已漂移的源文件中寻找统一差异的完整上下文，歧义时列出多个位置。 | 独立评审中 | [示例](../../../hunk-compass--d87c50--p08/fixtures/tune.patch) · [审查](../../../hunk-compass--d87c50--p08/REVIEW.md) |
| P09 | [闩门花园 · Latch Garden](../../../latch-garden--d87c50--p09/) | B · 步入踏板改变闸门连通性，在六座温室中规划路线并撤回试探。 | 独立评审中 | [示例](../../../latch-garden--d87c50--p09/evidence/desktop.png) · [审查](../../../latch-garden--d87c50--p09/REVIEW.md) |
| P10 | [墨点群岛 · Ink Archipelago](../../../ink-archipelago--d87c50--p10/) | A · 在岛屿密度场上松弛沃罗诺伊质心，将质量分布刻成可复刻的矢量版画。 | 独立评审中 | [示例](../../../ink-archipelago--d87c50--p10/editions/narrows-741-4300m-16p-t0.42.png) · [审查](../../../ink-archipelago--d87c50--p10/REVIEW.md) |
| P11 | [无尽音阶谱 · Endless Stair Score](../../../endless-stair-score--d87c50--p11/) | D · 用持续移调、八度声部和音域包络创作可重开的音高幻觉作品。 | 独立评审中 | [示例](../../../endless-stair-score--d87c50--p11/examples/the-third-landing/cue.wav) · [审查](../../../endless-stair-score--d87c50--p11/REVIEW.md) |
| P12 | [限长码窑 · Prefix Pottery](../../../prefix-pottery--d87c50--p12/) | G · 在码长上限内求最优前缀码，生成规范码本并核对逐位解码。 | 独立评审中 | [示例](../../../prefix-pottery--d87c50--p12/evidence/v1.txt) · [审查](../../../prefix-pottery--d87c50--p12/REVIEW.md) |
| P13 | [九面骰局 · Ninefold Dice](../../../ninefold-dice--d87c50--p13/) | B · 在非传递骰子的多场对决里排阵、重掷并保存可重放的决定。 | 独立评审中 | [示例](../../../ninefold-dice--d87c50--p13/evidence/desktop-draft.png) · [审查](../../../ninefold-dice--d87c50--p13/REVIEW.md) |
| P14 | [关键一票 · Swing Chamber](../../../swing-chamber--d87c50--p14/) | F · 精确计算加权投票中的摇摆权力与关键排列，并给出联盟见证。 | 独立评审中 | [示例](../../../swing-chamber--d87c50--p14/evidence/demo.txt) · [审查](../../../swing-chamber--d87c50--p14/REVIEW.md) |
| P15 | [版本堰 · Version Weir](../../../version-weir--d87c50--p15/) | G · 重放快照隔离事务安排，以条件写入和串行执行解释写偏差。 | 独立评审中 | [示例](../../../version-weir--d87c50--p15/evidence/on-call.txt) · [审查](../../../version-weir--d87c50--p15/REVIEW.md) |
| P16 | [阵列辨向 · Array Bearings](../../../array-bearings--d87c50--p16/) | F · 在合成多通道声场中扫描延迟求和的方向响应并测量测向歧义。 | 独立评审中 | [示例](../../../array-bearings--d87c50--p16/evidence/classroom/line-whistle/response.png) · [审查](../../../array-bearings--d87c50--p16/REVIEW.md) |

## 组织、审查与复现

主智能体和最多六名子智能体同时执行。P01—P16 各有一名不同负责人。探索项目由 /root/sources 评审资料与假设、/root/designscan 评审方法与实现、/root 独立复现并检查反例。源码修正由负责人实施。普通项目由未参与实现的其他代理交叉评审。/root/blind 对实际运行图片先做盲审，再操作游戏或复刻版画。每项的 REVIEW.md 标明评审者、所审版本、发现和独立复验。最初一次文献评审因宿主额度中断，已由实际完成评审的另一位代理接替。

运行环境为 Linux 云主机。浏览器作品经历 Chromium 和触控模拟检查；声音证据包括导出、解码及 SDL 磁盘播放，不含真实扬声器试听。P16 的阵列数据是合成信号。四项研究都说明各自的数据、边界与结论。

[环境与初始基线](environment.md) · [候选与验收](charters.json) · [备选池](alternatives.tsv) · [历史查重](discovery/) · [需求来源](discovery/needs.md) · [共同登记回执](registration.md) · [独立原始报告](reviews/) · [全仓作品索引](../../catalog/README.md)

验证状态时，从仓库根目录执行以下命令。

```sh
python3 _lab/batches/20261201-d87c50/check_release.py
python3 _lab/catalog/build.py --check
```

各项目 project.json 中的 code_commit 指向实际复验的源码。展示与说明可能在其后的提交中整合。共同登记分支和交付分支独立推进，最终远端回执标明实际合入提交。
