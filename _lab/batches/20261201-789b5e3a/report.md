# 批次 20261201-789b5e3a · 项目与验证

优先体验 [齿条对弈](../../../rack-and-reckon--789b--p09/)的同一局面不同落法，再看[纸栅动画的滑膜预演](../../../slit-album--789b--p14/evidence/v1/proof/cycle.gif)。想核对一个研究结论，可以从[捕获重捕实验](../../../overlap-census--789b--p03/)开始。同质总体上有效的区间，在两次捕获偏好相同时也可能覆盖不足。

16 项均已合入默认分支。推送后重新获取远端，逐项比对项目目录树、元数据摘要、演示、复验与总索引，并核对共同登记的最终状态。

[默认分支合入提交](https://github.com/juglanshutao-sudo/codex-random/commit/0a24292ca9f3c731763dcfc75a7d239778eba546) · [共同登记结案提交](https://github.com/juglanshutao-sudo/codex-random/commit/ab15bddf7c963277fa7493402efcabbcf667a076) · [16 项干净归档复跑与原始输出](verification.md)

## 选题与团队

- 每个槽位有一位实际派发的负责人，身份从 /root/p01 到 /root/p16。主智能体负责共享登记、部分修订、冻结源码、从干净归档复跑及远端集成。宿主上限为主智能体加六名子智能体，开发、返修和独立审查随名额分波执行。下表的审查链接列出具体人、版本、原始问题和复验结果。
- 四项探索为 P01–P04。每项初审分别由 /root/literature、/root/methods、/root/reproduce 负责文献与假设、算法与公平性、复现与反例。十二项普通项目各自至少一位独立初审。合计 25 份按项目计的独立初审、20 份修订后复验，另有两份游戏截图盲评。P07 在 V3 复验中发现单字符的覆盖证据可被替换，V4 补验候选字形与原字簇的对应关系。两款游戏先看桌面和手机截图，再执行实际交互；各项修订由未参与该项实现的评审者复验。
- 七项按立项资料计入真实需求。P05–P08 分别有 ITK 用户的 DICOM 数值问题、字谜编辑器的导出流程、HarfBuzz 用户的缺字问题、OGS 用户的分支复盘请求。P11 使用 UCI 液压试验台实测资料，P12 对照 Cubase 的 MIDI 标记交接流程，P14 对照艺术家实物和 FabObscura 的对位问题。[原始需求与参照](references.md) · [选题与避重记录](discovery.md)
- 共享登记一次接受了 16 个槽位，优先序 1058–1073。此前遇到其他团队并发提交，重新比较并替换了相近题目。[原始登记提交](https://github.com/juglanshutao-sudo/codex-random/commit/fd1e8fa405f76092a5138a75cb6d842fe825d25d)
- 主要环境为 Linux x86_64、Python 3.12.14、Node.js 24.22.3。游戏使用 Playwright 和 Chromium；音频、字体、网格、PDF 和视频项目的实际依赖与版本见各项目说明。各目录提供独立运行入口和 bash verify.sh。P10 的透光浮雕和 P14 的滑膜动画验证到数字制版、回读与模拟，未做实体打印。P11 的留出试验来自单台液压试验台。

## 可复核的结果

| 槽位 | 从交付物可核对什么 |
| --- | --- |
| P01 | 原厂 121 个标称阻值，114 个共同留出温度。复核 684 行结果，并检验同成本基线和印刷有效位。 |
| P02 | 用独立微元热平衡核验解析换热量。在容量率相差 10¹² 的双流向算例上核对原有热量闭合问题。 |
| P03 | 81 组捕获偏好、324 个独立重算指标。相同方向的抽样偏好能使覆盖率先升后降。 |
| P04 | 同为 8 位，−60 dBFS 时连续 µ-law 的 SQNR 为 21.22 dB，均匀量化为 −13.38 dB。在 0 dBFS，均匀量化领先 11.55 dB。附三段同增益试听。 |
| P05 | 重开灰阶 PNG，按有理数核验半灰阶边界。在示例的 24,576 个像素中，切换两套窗预设使 19,968 个像素改变。 |
| P06 | 三个 .puz 共 768 个字节均可反查归属，21 项校验重新计算，并对单字节损坏给出诊断。 |
| P07 | 在 cmap 相同的两份字体上实跑 HarfBuzz，同一 emoji 序列分别生成一个和两个字形。 |
| P08 | 由同一祖先重放并比较两条变化。教程集合 169 个有序节点对通过盘面重建检验，另一实现核对 18 个节点。 |
| P09 | 覆盖 314 个候选落法和 188 种首手，完成三局战役、导出回放与浏览器刷新恢复。 |
| P10 | 重开导出的闭合 STL，用三角面恢复实际厚度。核对横、竖两个长宽比的正反面预览。 |
| P11 | 552 个期外周期，森林与 MAD 均误报 170 个，森林漏报 26 个、MAD 漏报 0 个。可追到校准样本、工况及误报来源。 |
| P12 | 可播放的八秒 Matroska 样片把九个 MIDI 提示汇入六个章节。FFmpeg 重封装后，章节起止读回误差均在一纳秒内。 |
| P13 | 把精确计数、见证及证明一起交付。288 解示例可重开，独立检查逐步回放，并在 1,200 变量蕴含链重测求解与核证加速。 |
| P14 | 纸版与遮片重开后逐相核对像素。PDF 黑条测量给出 90 组对位偏差，0.50 mm 的缝隙偏移 0.125 mm 时约四分之一透光来自别帧。 |
| P15 | 四班盐滩航程可按种子和动作重放。规则验证含 4,608 场航程，玩家可从剩余袋组成复算塌陷概率。 |
| P16 | 用两条独立算法核对整数行列式，保留可回放证书。24 阶双向缩放样本的素数用量由 63 个降至 11 个。 |

各项目上方的数值取自随附数据或指定测试环境。源码版本、运行入口、独立审查与演示见下表。

<!-- BEGIN GENERATED BATCH INDEX -->

已取得项目清单 16/16。清单标记已交付且项目目录与默认分支一致 16/16。

[选题登记快照](https://github.com/juglanshutao-sudo/codex-random/tree/ab15bddf7c963277fa7493402efcabbcf667a076/registry/20261201-789b5e3a) · [本批作品与运行方式](gallery.md)

| 槽位 | 项目 | 类别 | 核心机制 | 状态 | 负责人 | 保存位置 | 演示与核验 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| P01 | [Thermistor Arc · 热敏电阻校准布点实验](../../../thermistor-arc--789b--p01/) | F | 将公开 R/T 表的共同留出温度用于两点 Beta 和三点 Steinhart–Hart 的分区误差与扰动角点比较 | delivered | /root/p01 | [默认分支](https://github.com/juglanshutao-sudo/codex-random/tree/297454a3e84495794895fb808a500a5bd692a872/thermistor-arc--789b--p01) | [演示](../../../thermistor-arc--789b--p01/evidence/v1/placement.png) · [审查](../../../thermistor-arc--789b--p01/REVIEW.md) · [证据](../../../thermistor-arc--789b--p01/evidence/v1/default/manifest.json) |
| P02 | [Pinch Mean · 换热器端差实验](../../../pinch-mean--789b--p02/) | F | 并流与逆流恒物性模型中比较算术温差与稳定对数平均温差，独立用微元热平衡检验 | delivered | /root/p02 | [默认分支](https://github.com/juglanshutao-sudo/codex-random/tree/297454a3e84495794895fb808a500a5bd692a872/pinch-mean--789b--p02) | [演示](../../../pinch-mean--789b--p02/evidence/v1/temperature.png) · [审查](../../../pinch-mean--789b--p02/REVIEW.md) · [证据](../../../pinch-mean--789b--p02/evidence/iterations.md) |
| P03 | [两次捕获，多少个体？ · Overlap Census](../../../overlap-census--789b--p03/) | F | 在固定样本量下按具名个体的四种去向累加整数权重，精确反演超几何区间并检验覆盖率 | delivered | /root/p03 | [默认分支](https://github.com/juglanshutao-sudo/codex-random/tree/297454a3e84495794895fb808a500a5bd692a872/overlap-census--789b--p03) | [演示](../../../overlap-census--789b--p03/evidence/overlap.png) · [审查](../../../overlap-census--789b--p03/REVIEW.md) · [证据](../../../overlap-census--789b--p03/evidence/iterations.md) |
| P04 | [Quiet Ladder · 弱音的八位量化实验](../../../quiet-ladder--789b--p04/) | F | 在固定满刻度与 256 个端点量化级下，逐档成对比较连续 µ-law 与线性量化 | delivered | /root/p04 | [默认分支](https://github.com/juglanshutao-sudo/codex-random/tree/297454a3e84495794895fb808a500a5bd692a872/quiet-ladder--789b--p04) | [演示](../../../quiet-ladder--789b--p04/evidence/sweep.png) · [审查](../../../quiet-ladder--789b--p04/REVIEW.md) · [证据](../../../quiet-ladder--789b--p04/evidence/run.json) |
| P05 | [Window Proof · DICOM 灰阶核验](../../../window-proof--789b--p05/) | C | 显式还原存储位、符号、模态线性变换和 VOI 窗，输出对应像素与可表示码域样带 | delivered | /root/p05 | [默认分支](https://github.com/juglanshutao-sudo/codex-random/tree/297454a3e84495794895fb808a500a5bd692a872/window-proof--789b--p05) | [演示](../../../window-proof--789b--p05/evidence/demo/image.png) · [审查](../../../window-proof--789b--p05/REVIEW.md) · [证据](../../../window-proof--789b--p05/evidence/iterations.md) |
| P06 | [Grid Probate · Across Lite 交件核验](../../../grid-probate--789b--p06/) | C | 原始字节分区校验、掩码解码、横竖编号与交叉槽映射 | delivered | /root/p06 | [默认分支](https://github.com/juglanshutao-sudo/codex-random/tree/297454a3e84495794895fb808a500a5bd692a872/grid-probate--789b--p06) | [演示](../../../grid-probate--789b--p06/evidence/demo.txt) · [审查](../../../grid-probate--789b--p06/REVIEW.md) · [v0.json](../../../grid-probate--789b--p06/evidence/v0.json) · [oracle.jsonl](../../../grid-probate--789b--p06/evidence/oracle.jsonl) · [verification.txt](../../../grid-probate--789b--p06/evidence/verification.txt) · [demo.json](../../../grid-probate--789b--p06/evidence/demo.json) · [iterations.md](../../../grid-probate--789b--p06/evidence/iterations.md) · [v1.sha256](../../../grid-probate--789b--p06/evidence/v1.sha256) |
| P07 | [Glyph Relay · 多字体排字核查](../../../glyph-relay--789b--p07/) | C | 按 Unicode 扩展字素边界检查有序 OpenType cmap 链，核对显式变体并合并相邻同字体区段 | delivered | /root/p07 | [默认分支](https://github.com/juglanshutao-sudo/codex-random/tree/297454a3e84495794895fb808a500a5bd692a872/glyph-relay--789b--p07) | [演示](../../../glyph-relay--789b--p07/evidence/demo.txt) · [审查](../../../glyph-relay--789b--p07/REVIEW.md) · [证据](../../../glyph-relay--789b--p07/evidence/iterations.md) |
| P08 | [Branch Goban · 围棋变化复盘](../../../branch-goban--789b--p08/) | C | SGF FF[4] 棋谱树逐父节点回放，先提对方无气棋块再验禁自杀与简单劫 | delivered | /root/p08 | [默认分支](https://github.com/juglanshutao-sudo/codex-random/tree/297454a3e84495794895fb808a500a5bd692a872/branch-goban--789b--p08) | [演示](../../../branch-goban--789b--p08/evidence/recapture.txt) · [审查](../../../branch-goban--789b--p08/REVIEW.md) · [证据](../../../branch-goban--789b--p08/evidence/iterations.md) |
| P09 | [Rack & Reckon · 齿条对弈](../../../rack-and-reckon--789b--p09/) | B | 在共用环形刻度上用有方向与齿距的三齿齿条占位，首齿加倍，目标距离较小者胜 | delivered | /root/p09 | [默认分支](https://github.com/juglanshutao-sudo/codex-random/tree/e9ca59867461247a3fe7f77fb30fbb11ac839985/rack-and-reckon--789b--p09) | [演示](../../../rack-and-reckon--789b--p09/index.html) · [审查](../../../rack-and-reckon--789b--p09/REVIEW.md) · [证据](../../../rack-and-reckon--789b--p09/evidence/run.json) |
| P10 | [Transmission Relief · 港灯透光浮雕](../../../transmission-relief--789b--p10/) | D | 基于阶梯片实测透射比的分段光密度反演，重开闭合 STL 量厚并前向成像 | delivered | /root/p10 | [默认分支](https://github.com/juglanshutao-sudo/codex-random/tree/e9ca59867461247a3fe7f77fb30fbb11ac839985/transmission-relief--789b--p10) | [演示](../../../transmission-relief--789b--p10/examples/harbor/contrast.png) · [审查](../../../transmission-relief--789b--p10/REVIEW.md) · [证据](../../../transmission-relief--789b--p10/evidence/v1-run.txt) |
| P11 | [Shift Isolator · 液压循环异常复核](../../../shift-isolator--789b--p11/) | E | 训练 Isolation Forest，按期外隔离深度排序，核对逐树分裂路径并与边际 MAD 比较 | delivered | /root/p11 | [默认分支](https://github.com/juglanshutao-sudo/codex-random/tree/297454a3e84495794895fb808a500a5bd692a872/shift-isolator--789b--p11) | [演示](../../../shift-isolator--789b--p11/evidence/v3/cooler-1783.json) · [审查](../../../shift-isolator--789b--p11/REVIEW.md) · [证据](../../../shift-isolator--789b--p11/evidence/v3/verification.json) |
| P12 | [Conductor Clock · 指挥轨场记](../../../conductor-clock--789b--p12/) | D | 从 SMF 指挥轨分段精确积分，并在连续帧、丢帧标签和原始 tick 区间之间双向换算 | delivered | /root/p12 | [默认分支](https://github.com/juglanshutao-sudo/codex-random/tree/297454a3e84495794895fb808a500a5bd692a872/conductor-clock--789b--p12) | [演示](../../../conductor-clock--789b--p12/examples/shutter-reel.mkv) · [审查](../../../conductor-clock--789b--p12/REVIEW.md) · [v0-drop.txt](../../../conductor-clock--789b--p12/evidence/v0-drop.txt) · [shutter-locate.json](../../../conductor-clock--789b--p12/evidence/shutter-locate.json) · [hapax-sheet.json](../../../conductor-clock--789b--p12/evidence/hapax-sheet.json) · [v1-run.txt](../../../conductor-clock--789b--p12/evidence/v1-run.txt) · [iterations.md](../../../conductor-clock--789b--p12/evidence/iterations.md) · [v1-source.sha256](../../../conductor-clock--789b--p12/evidence/v1-source.sha256) · [v2-before.txt](../../../conductor-clock--789b--p12/evidence/v2-before.txt) · [v2-after.txt](../../../conductor-clock--789b--p12/evidence/v2-after.txt) · [shutter-selection.json](../../../conductor-clock--789b--p12/evidence/shutter-selection.json) · [shutter-ffprobe.json](../../../conductor-clock--789b--p12/evidence/shutter-ffprobe.json) · [v3-run.txt](../../../conductor-clock--789b--p12/evidence/v3-run.txt) · [v3-source.sha256](../../../conductor-clock--789b--p12/evidence/v3-source.sha256) |
| P13 | [Component Count · 布尔配置计数器](../../../component-count--789b--p13/) | G | 保留自由变量权重的 DPLL、动态分量分解、精确缓存、计数证明回放 | delivered | /root/p13 | [默认分支](https://github.com/juglanshutao-sudo/codex-random/tree/297454a3e84495794895fb808a500a5bd692a872/component-count--789b--p13) | [演示](../../../component-count--789b--p13/evidence/profile.json) · [审查](../../../component-count--789b--p13/REVIEW.md) · [证据](../../../component-count--789b--p13/evidence/iterations.md) |
| P14 | [Slit Album · 纸栅动画工坊](../../../slit-album--789b--p14/) | D | 将多个原始帧按物理相位交错制图、输出匹配缝栅并数值重建各帧 | delivered | /root/p14 | [默认分支](https://github.com/juglanshutao-sudo/codex-random/tree/e9ca59867461247a3fe7f77fb30fbb11ac839985/slit-album--789b--p14) | [演示](../../../slit-album--789b--p14/evidence/v1/proof/cycle.gif) · [审查](../../../slit-album--789b--p14/REVIEW.md) · [证据](../../../slit-album--789b--p14/evidence/v1/proof/proof.json) |
| P15 | [盐滩勘探 · Salt Survey](../../../salt-dice--789b--p15/) | B | 三个持续无放回样袋，条件风险、跨班筛料和主动封存 | delivered | /root/p15 | [默认分支](https://github.com/juglanshutao-sudo/codex-random/tree/297454a3e84495794895fb808a500a5bd692a872/salt-dice--789b--p15) | [演示](../../../salt-dice--789b--p15/index.html) · [审查](../../../salt-dice--789b--p15/REVIEW.md) · [证据](../../../salt-dice--789b--p15/evidence/iterations.md) |
| P16 | [Integer Volume · 整数格子的有向体积](../../../integer-volume--789b--p16/) | G | 模素数消元和 Hadamard 界下确定唯一性，通过 CRT 恢复有符号整数，用独立 Bareiss 校验证书 | delivered | /root/p16 | [默认分支](https://github.com/juglanshutao-sudo/codex-random/tree/e9ca59867461247a3fe7f77fb30fbb11ac839985/integer-volume--789b--p16) | [演示](../../../integer-volume--789b--p16/evidence/oriented-basis-v3.cert.json) · [审查](../../../integer-volume--789b--p16/REVIEW.md) · [v0-trace.txt](../../../integer-volume--789b--p16/evidence/v0-trace.txt) · [v1-run.txt](../../../integer-volume--789b--p16/evidence/v1-run.txt) · [benchmark-v1.csv](../../../integer-volume--789b--p16/evidence/benchmark-v1.csv) · [grid-4x4.cert.json](../../../integer-volume--789b--p16/evidence/grid-4x4.cert.json) · [v1-source.sha256](../../../integer-volume--789b--p16/evidence/v1-source.sha256) · [iterations.md](../../../integer-volume--789b--p16/evidence/iterations.md) · [v2-recheck.txt](../../../integer-volume--789b--p16/evidence/v2-recheck.txt) · [content-v3.csv](../../../integer-volume--789b--p16/evidence/content-v3.csv) · [v3-source.sha256](../../../integer-volume--789b--p16/evidence/v3-source.sha256) · [v3-run.txt](../../../integer-volume--789b--p16/evidence/v3-run.txt) |

<!-- END GENERATED BATCH INDEX -->
