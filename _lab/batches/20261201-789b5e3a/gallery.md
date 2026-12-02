# 批次作品 · 20261201-789b5e3a

<!-- BEGIN GENERATED BATCH INDEX -->

已提交项目的机制、用途与运行方法。[查看全部 16 个槽位及保存状态](report.md)

## B 游戏

| 项目与源码 | 机制 | 用途 | 状态与版本 | 运行 | 演示与核验 |
| --- | --- | --- | --- | --- | --- |
| [Rack & Reckon · 齿条对弈](../../../rack-and-reckon--789b--p09/) | 在共用环形刻度上用有方向与齿距的三齿齿条占位，首齿加倍，目标距离较小者胜 | 对战电脑或同屏玩家，在逼近目标与封锁应手之间取舍 | delivered V3 | python -m http.server 8000 --bind 127.0.0.1 | [演示](../../../rack-and-reckon--789b--p09/index.html) · [审查](../../../rack-and-reckon--789b--p09/REVIEW.md) · [证据](../../../rack-and-reckon--789b--p09/evidence/run.json) |
| [盐滩勘探 · Salt Survey](../../../salt-dice--789b--p15/) | 三个持续无放回样袋，条件风险、跨班筛料和主动封存 | 完成一趟盐滩合同，比较地区与持仓风险，导出和复盘止盈决策 | delivered V3 | python3 -m http.server 8080 --bind 127.0.0.1 | [演示](../../../salt-dice--789b--p15/index.html) · [审查](../../../salt-dice--789b--p15/REVIEW.md) · [证据](../../../salt-dice--789b--p15/evidence/iterations.md) |

## C 实用软件

| 项目与源码 | 机制 | 用途 | 状态与版本 | 运行 | 演示与核验 |
| --- | --- | --- | --- | --- | --- |
| [Window Proof · DICOM 灰阶核验](../../../window-proof--789b--p05/) | 显式还原存储位、符号、模态线性变换和 VOI 窗，输出对应像素与可表示码域样带 | 用非诊断合成样本复现影像档案显示映射 | delivered V3 | bash run.sh render examples/phantom.dcm result | [演示](../../../window-proof--789b--p05/evidence/demo/image.png) · [审查](../../../window-proof--789b--p05/REVIEW.md) · [证据](../../../window-proof--789b--p05/evidence/iterations.md) |
| [Grid Probate · Across Lite 交件核验](../../../grid-probate--789b--p06/) | 原始字节分区校验、掩码解码、横竖编号与交叉槽映射 | 文字谜编辑核验跨软件交换的 .puz 文件 | delivered V3 | python3 grid_probate.py samples/corner-1.3.puz | [演示](../../../grid-probate--789b--p06/evidence/demo.txt) · [审查](../../../grid-probate--789b--p06/REVIEW.md) · [v0.json](../../../grid-probate--789b--p06/evidence/v0.json) · [oracle.jsonl](../../../grid-probate--789b--p06/evidence/oracle.jsonl) · [verification.txt](../../../grid-probate--789b--p06/evidence/verification.txt) · [demo.json](../../../grid-probate--789b--p06/evidence/demo.json) · [iterations.md](../../../grid-probate--789b--p06/evidence/iterations.md) · [v1.sha256](../../../grid-probate--789b--p06/evidence/v1.sha256) |
| [Glyph Relay · 多字体排字核查](../../../glyph-relay--789b--p07/) | 按 Unicode 扩展字素边界检查有序 OpenType cmap 链，核对显式变体并合并相邻同字体区段 | 为排字者交付可追溯的多语文字及字体覆盖报告 | delivered V4 | bash demo.sh /tmp/invitation.audit.json | [演示](../../../glyph-relay--789b--p07/evidence/demo.txt) · [审查](../../../glyph-relay--789b--p07/REVIEW.md) · [证据](../../../glyph-relay--789b--p07/evidence/iterations.md) |
| [Branch Goban · 围棋变化复盘](../../../branch-goban--789b--p08/) | SGF FF[4] 棋谱树逐父节点回放，先提对方无气棋块再验禁自杀与简单劫 | 棋谱编辑选择并核对非主线变化，导出可独立重开的 SGF | delivered V3 | python3 goban.py show fixtures/ko-lesson.sgf --at 1.1 | [演示](../../../branch-goban--789b--p08/evidence/recapture.txt) · [审查](../../../branch-goban--789b--p08/REVIEW.md) · [证据](../../../branch-goban--789b--p08/evidence/iterations.md) |

## D 创作工具

| 项目与源码 | 机制 | 用途 | 状态与版本 | 运行 | 演示与核验 |
| --- | --- | --- | --- | --- | --- |
| [Transmission Relief · 港灯透光浮雕](../../../transmission-relief--789b--p10/) | 基于阶梯片实测透射比的分段光密度反演，重开闭合 STL 量厚并前向成像 | 透光浮雕制作者按自己的材料和光源把灰度图制成毫米薄板 | delivered V3 | bash verify.sh | [演示](../../../transmission-relief--789b--p10/examples/harbor/contrast.png) · [审查](../../../transmission-relief--789b--p10/REVIEW.md) · [证据](../../../transmission-relief--789b--p10/evidence/v1-run.txt) |
| [Conductor Clock · 指挥轨场记](../../../conductor-clock--789b--p12/) | 从 SMF 指挥轨分段精确积分，并在连续帧、丢帧标签和原始 tick 区间之间双向换算 | 录音剪辑师把 MIDI 标记与 cue point 对齐到视频卷的 SMPTE 时码 | delivered V3 | python3 conductor.py export examples/shutter-alley.mid --start '00:59:58;18' | [演示](../../../conductor-clock--789b--p12/examples/shutter-reel.mkv) · [审查](../../../conductor-clock--789b--p12/REVIEW.md) · [v0-drop.txt](../../../conductor-clock--789b--p12/evidence/v0-drop.txt) · [shutter-locate.json](../../../conductor-clock--789b--p12/evidence/shutter-locate.json) · [hapax-sheet.json](../../../conductor-clock--789b--p12/evidence/hapax-sheet.json) · [v1-run.txt](../../../conductor-clock--789b--p12/evidence/v1-run.txt) · [iterations.md](../../../conductor-clock--789b--p12/evidence/iterations.md) · [v1-source.sha256](../../../conductor-clock--789b--p12/evidence/v1-source.sha256) · [v2-before.txt](../../../conductor-clock--789b--p12/evidence/v2-before.txt) · [v2-after.txt](../../../conductor-clock--789b--p12/evidence/v2-after.txt) · [shutter-selection.json](../../../conductor-clock--789b--p12/evidence/shutter-selection.json) · [shutter-ffprobe.json](../../../conductor-clock--789b--p12/evidence/shutter-ffprobe.json) · [v3-run.txt](../../../conductor-clock--789b--p12/evidence/v3-run.txt) · [v3-source.sha256](../../../conductor-clock--789b--p12/evidence/v3-source.sha256) |
| [Slit Album · 纸栅动画工坊](../../../slit-album--789b--p14/) | 将多个原始帧按物理相位交错制图、输出匹配缝栅并数值重建各帧 | 纸艺创作者将图像序列编译成可打印和逐相位校样的栅栏动画 | delivered V3 | bash verify.sh | [演示](../../../slit-album--789b--p14/evidence/v1/proof/cycle.gif) · [审查](../../../slit-album--789b--p14/REVIEW.md) · [证据](../../../slit-album--789b--p14/evidence/v1/proof/proof.json) |

## E AI 工作流

| 项目与源码 | 机制 | 用途 | 状态与版本 | 运行 | 演示与核验 |
| --- | --- | --- | --- | --- | --- |
| [Shift Isolator · 液压循环异常复核](../../../shift-isolator--789b--p11/) | 训练 Isolation Forest，按期外隔离深度排序，核对逐树分裂路径并与边际 MAD 比较 | 工况分析员在保留循环时间顺序的条件下复核液压泵异常读数 | delivered V3 | bash verify.sh | [演示](../../../shift-isolator--789b--p11/evidence/v3/cooler-1783.json) · [审查](../../../shift-isolator--789b--p11/REVIEW.md) · [证据](../../../shift-isolator--789b--p11/evidence/v3/verification.json) |

## F 工程科研

| 项目与源码 | 机制 | 用途 | 状态与版本 | 运行 | 演示与核验 |
| --- | --- | --- | --- | --- | --- |
| [Thermistor Arc · 热敏电阻校准布点实验](../../../thermistor-arc--789b--p01/) | 将公开 R/T 表的共同留出温度用于两点 Beta 和三点 Steinhart–Hart 的分区误差与扰动角点比较 | 仪表实验者评估温度校准点布置对插值外推的影响 | delivered V3 | bash verify.sh | [演示](../../../thermistor-arc--789b--p01/evidence/v1/placement.png) · [审查](../../../thermistor-arc--789b--p01/REVIEW.md) · [证据](../../../thermistor-arc--789b--p01/evidence/v1/default/manifest.json) |
| [Pinch Mean · 换热器端差实验](../../../pinch-mean--789b--p02/) | 并流与逆流恒物性模型中比较算术温差与稳定对数平均温差，独立用微元热平衡检验 | 热工学习者量化换热器近夹点的估算偏差 | delivered V3 | bash verify.sh | [演示](../../../pinch-mean--789b--p02/evidence/v1/temperature.png) · [审查](../../../pinch-mean--789b--p02/REVIEW.md) · [证据](../../../pinch-mean--789b--p02/evidence/iterations.md) |
| [两次捕获，多少个体？ · Overlap Census](../../../overlap-census--789b--p03/) | 在固定样本量下按具名个体的四种去向累加整数权重，精确反演超几何区间并检验覆盖率 | 实验设计者评估有限样本、零重叠选择及不可见异质性对两轮重捕估计的影响 | delivered V3 | bash verify.sh | [演示](../../../overlap-census--789b--p03/evidence/overlap.png) · [审查](../../../overlap-census--789b--p03/REVIEW.md) · [证据](../../../overlap-census--789b--p03/evidence/iterations.md) |
| [Quiet Ladder · 弱音的八位量化实验](../../../quiet-ladder--789b--p04/) | 在固定满刻度与 256 个端点量化级下，逐档成对比较连续 µ-law 与线性量化 | 音频工程师定量检查弱信号分辨率、强音代价及过载失真 | delivered V3 | bash verify.sh | [演示](../../../quiet-ladder--789b--p04/evidence/sweep.png) · [审查](../../../quiet-ladder--789b--p04/REVIEW.md) · [证据](../../../quiet-ladder--789b--p04/evidence/run.json) |

## G 基础系统

| 项目与源码 | 机制 | 用途 | 状态与版本 | 运行 | 演示与核验 |
| --- | --- | --- | --- | --- | --- |
| [Component Count · 布尔配置计数器](../../../component-count--789b--p13/) | 保留自由变量权重的 DPLL、动态分量分解、精确缓存、计数证明回放 | 帮助布尔约束作者计算配置总数并核验计数与见证 | delivered V3 | bash verify.sh | [演示](../../../component-count--789b--p13/evidence/profile.json) · [审查](../../../component-count--789b--p13/REVIEW.md) · [证据](../../../component-count--789b--p13/evidence/iterations.md) |
| [Integer Volume · 整数格子的有向体积](../../../integer-volume--789b--p16/) | 模素数消元和 Hadamard 界下确定唯一性，通过 CRT 恢复有符号整数，用独立 Bareiss 校验证书 | 整数线性代数开发者核验大型整数矩阵行列式 | delivered V3 | python3 volume.py examples/oriented-basis.json | [演示](../../../integer-volume--789b--p16/evidence/oriented-basis-v3.cert.json) · [审查](../../../integer-volume--789b--p16/REVIEW.md) · [v0-trace.txt](../../../integer-volume--789b--p16/evidence/v0-trace.txt) · [v1-run.txt](../../../integer-volume--789b--p16/evidence/v1-run.txt) · [benchmark-v1.csv](../../../integer-volume--789b--p16/evidence/benchmark-v1.csv) · [grid-4x4.cert.json](../../../integer-volume--789b--p16/evidence/grid-4x4.cert.json) · [v1-source.sha256](../../../integer-volume--789b--p16/evidence/v1-source.sha256) · [iterations.md](../../../integer-volume--789b--p16/evidence/iterations.md) · [v2-recheck.txt](../../../integer-volume--789b--p16/evidence/v2-recheck.txt) · [content-v3.csv](../../../integer-volume--789b--p16/evidence/content-v3.csv) · [v3-source.sha256](../../../integer-volume--789b--p16/evidence/v3-source.sha256) · [v3-run.txt](../../../integer-volume--789b--p16/evidence/v3-run.txt) |


<!-- END GENERATED BATCH INDEX -->
