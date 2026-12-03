# 16 项创作与实验 · 20261202-09cc1fc359

16 项完成 V0–V3 和独立复验。6 项探索各有三名独立评审，其余 10 项各有一名，共 28 项终审结论。6 项有具体使用者或作者的需求证据。逐项读过 3–4 个参照，共 50 项次。

[逐项体验导览与实际输出](SHOWCASE.md) · [五项浏览器作品离线包](browser-pack.zip) · [离线包操作](BROWSER-PACK.md) · [已核实的冻结版本](validated.json)

建议从「流色印版」开始，在触控放大区改两个相邻的索引格后导出帧表。想试听，可在「回录之室」对照同一个元音的原声和第八代。研究可从「状态合并后，记住前一步何时值得」入手，复现二步残差为零却仍有记忆的例子。

| 项目与源码 | 类别 | 核心机制 | 验证结果 | 演示 · 审查 |
|---|---|---|---|---|
| P01 [整数分拆均匀抽样的余量窗口](../../../partition-tilt-window--09cc1f--p01/README.md) | F | 余量抽样与精确接纳 | 三种抽样器覆盖 n=6 的全部 11 个分拆；补测 B=512 未出现预设的双基线速度优势。 | [演示](../../../partition-tilt-window--09cc1f--p01/samples/exact-replay.json) · [终审](../../../partition-tilt-window--09cc1f--p01/REVIEW.md) |
| P02 [状态合并后，记住前一步何时值得](../../../macrostate-memory--09cc1f--p02/README.md) | F | 粗粒化马尔可夫链记忆 | 带噪 XOR 的两步残差为零，条件互信息仍有 0.192745 nat；弱通道四态链的稳态解逐项通过。 | [演示](../../../macrostate-memory--09cc1f--p02/evidence/v3-xor.json) · [终审](../../../macrostate-memory--09cc1f--p02/REVIEW.md) |
| P03 [有限历史能学准末次成功停止点吗](../../../last-success-learning--09cc1f--p03/README.md) | F | 有限训练的末次成功停止 | 逐位置和邻域合并规则在渐变与尖峰模型上的效果反向；98,304 条追加记录可重算。 | [演示](../../../last-success-learning--09cc1f--p03/results/demo.json) · [终审](../../../last-success-learning--09cc1f--p03/REVIEW.md) |
| P04 [容量一处变动后还能沿用多少最小割](../../../cut-tree-reuse--09cc1f--p04/README.md) | F | 最小割树证书复用 | 在 360 个扰动查询批中，93 批完全沿用旧证据、204 批按点对回退、63 批重建。 | [演示](../../../cut-tree-reuse--09cc1f--p04/evidence/adaptive-tree.json) · [终审](../../../cut-tree-reuse--09cc1f--p04/REVIEW.md) |
| P05 [鼓轨换谱器](../../../drum-map-press--09cc1f--p05/README.md) | C | 鼓谱映射与键压力 | 同时迁移音符和复音键压力；Java Sound 回读三个同键消息均为新键 36。 | [演示](../../../drum-map-press--09cc1f--p05/evidence/demo/recovered.ogg) · [终审](../../../drum-map-press--09cc1f--p05/REVIEW.md) |
| P06 [街机分卷归档台](../../../clonezip-forge--09cc1f--p06/README.md) | C | MAME 分卷扫描与重建 | MAME 0.276 对原包、不完整拆卷、重建包依次返回 0、2、0；错误输入留有逐片诊断。 | [演示](../../../clonezip-forge--09cc1f--p06/evidence/rebuilt/audit.json) · [终审](../../../clonezip-forge--09cc1f--p06/REVIEW.md) |
| P07 [OBS 素材迁移台](../../../obs-media-rehome--09cc1f--p07/README.md) | C | OBS 场景素材迁移 | 同名图源重排后按 UUID 绑定；原生 OBS 重开图卡逐像素一致，视频取得 6 帧不同画面。 | [演示](../../../obs-media-rehome--09cc1f--p07/evidence/uuid/obs/reopen.json) · [终审](../../../obs-media-rehome--09cc1f--p07/REVIEW.md) |
| P08 [双面贴片坐标转换台](../../../placement-turntable--09cc1f--p08/README.md) | C | 双面贴片坐标与参照点 | 底面 X 或角度声明错误时阻止交付；KiCad 原生重导三个基准点后可恢复交付。 | [演示](../../../placement-turntable--09cc1f--p08/evidence/v3/verified/cpl.csv) · [终审](../../../placement-turntable--09cc1f--p08/REVIEW.md) |
| P09 [音系排序证据簿](../../../strata-tableau--09cc1f--p09/README.md) | G | 严格约束排序与冲突见证 | 在相同约束表中找到两位可能严格胜者，各有合法见证；独立穷举核对 841 张表。 | [演示](../../../strata-tableau--09cc1f--p09/evidence/revision/predictions.txt) · [终审](../../../strata-tableau--09cc1f--p09/REVIEW.md) |
| P10 [缺失的晶面](../../../bragg-ledger--09cc1f--p10/README.md) | F | 晶格消光与相位 | 用精确相位区分金刚石 200 的强制消光与 222 的基元抵消；81 个阈值组合可复算。 | [演示](../../../bragg-ledger--09cc1f--p10/evidence/bond-phases.csv) · [终审](../../../bragg-ledger--09cc1f--p10/REVIEW.md) |
| P11 [临界点环绕簿](../../../nyquist-witness--09cc1f--p11/README.md) | F | 奈奎斯特环绕采样 | 把锚点作用与自适应细分分开；4,608 条消融可复现，远离虚轴的闭环重根回归通过。 | [演示](../../../nyquist-witness--09cc1f--p11/evidence/v3/lesson-four/summary.csv) · [终审](../../../nyquist-witness--09cc1f--p11/REVIEW.md) |
| P12 [流色印版](../../../cycle-plates--09cc1f--p12/README.md) | D | 索引画布与色带循环 | 局部放大后精绘两个相邻索引格；48 帧共 675,840 个像素与独立计算和导出图一致。 | [演示](../../../cycle-plates--09cc1f--p12/samples/coast-frames.zip) · [终审](../../../cycle-plates--09cc1f--p12/REVIEW.md) |
| P13 [芽线棋桌](../../../sprout-atlas--09cc1f--p13/README.md) | B | 手绘平面连线 | 保留碰撞前的笔段，显示首个交点后可改线继续；3 个残局与 4 种双人开局实走至终局。 | [演示](../../../sprout-atlas--09cc1f--p13/evidence/reroute-conflict.png) · [终审](../../../sprout-atlas--09cc1f--p13/REVIEW.md) |
| P14 [四角归王](../../../corner-king--09cc1f--p14/README.md) | B | 角堡逃逸与围城 | F9 留出七格通道，F8 八子合围；末手夹吃与双方和议在棋谱中可以分别回放。 | [演示](../../../corner-king--09cc1f--p14/evidence/v3-gap.png) · [终审](../../../corner-king--09cc1f--p14/REVIEW.md) |
| P15 [环轨吃子](../../../loopward-capture--09cc1f--p15/README.md) | B | 外环吃子路径 | B5→E1 的第二条吃子路线可逐段查看；完整复盘 69 手双人局及 40 手人机局。 | [演示](../../../loopward-capture--09cc1f--p15/evidence/desktop-route.png) · [终审](../../../loopward-capture--09cc1f--p15/REVIEW.md) |
| P16 [回录之室](../../../room-palimsest--09cc1f--p16/README.md) | A | 房间响应逐代回录 | 切换代数保留播放位置，原声与第八代可在同一个元音处对听；导出四段 PCM 逐段一致。 | [演示](../../../room-palimsest--09cc1f--p16/evidence/v3/same-vowel-ab.wav) · [终审](../../../room-palimsest--09cc1f--p16/REVIEW.md) |

## 运行与复现

导览给出了可从仓库根目录复制的 16 条命令、依赖和对应输出。11 条非浏览器演示命令已从冻结提交逐项目导出后重新运行，5 项浏览器作品在本地 HTTP 服务上验证桌面和触控窗口。下载离线包可以只取五项互动作品。[命令输出](demo-checks.json) · [浏览器包验证](BROWSER-PACK.md)

运行环境为 Linux x86_64、Python 3.12、Node 24 和 Chromium 156。OBS 30.2.3、KiCad 9.0.2、MAME 0.276 和 Java Sound 分别用于有关文件或原生工作流的核对。作者材料记录来源、依赖、实验范围与截图。

## 组织、选题与边界

批内上限为 7 个并发席位（含主智能体）。16 个项目分别由 /root/p01 至 /root/p16 负责，四名选题专项与设计专项先研究近项与参照，再分波开发、交叉审查。数值研究由 /root/review_a、/root/review_b 与未实现这些研究的 /root 分别审查。实用、游戏与声音项目的独立评审身份见各自 REVIEW.md。批次负责人协助 P06 与 P15 实现 V2/V3，两者由其他智能体终审，原负责人亦已再验。用户委托的普通选题、类别和技术选择由本批自主决定。

6 份需求依据来自鼓机用户、MAME 分卷工具作者、OBS 迁移用户、贴片坐标问题报告、音系教学工具作者及像素画用户。每份都在项目 brief.json 保存来源和观察；每个研究在其预设实验、补充实验和复核中保持可追溯。

实体手机与 Safari、实体贴片首件和鼓机、真人棋力与学习效果、耳机听辨阈值均未验证。MAME 对 CHD、多 BIOS 等情况给出阻断诊断；相关硬件或数据超出此实现范围。实验结论依赖样本、模型和预算，详见逐项证据。

[启动环境与说明书版本](start.md) · [并发查重与弃题](selection.md) · [登记回读](registration.json) · [源码及证据分支](https://github.com/juglanshutao-sudo/codex-random/tree/batch/20261202-09cc1fc359) · [协调分支中记录实际 main 提交的交付回执](https://github.com/juglanshutao-sudo/codex-random/tree/lab/coordination/registry/20261202-09cc1fc359) · [全仓索引](../../catalog/README.md)
