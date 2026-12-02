# 批次 20261201-228c491e5f · 十六项作品

交付 16 项，其中 4 项探索研发，9 项有公开需求依据。每项均有独立负责人、冻结代码版本、可运行或可阅读的成品及独立复验。

16 个项目均已在默认分支逐目录读回，与源码分支的发布树相同。共同登记的 16 份记录均为 completed。实跑 33 条测试及使用命令，含 162 项 Python 单元测试；4 项探索的主实验另有独立重算。[逐项目远端回执](delivery-receipt.json) · [首次完整合入](https://github.com/juglanshutao-sudo/codex-random/commit/adf5ee6c1a72b13d990b74964fd4b20f41359ce8) · [完成登记](https://github.com/juglanshutao-sudo/codex-random/tree/94d6891a5af5c3123062f87cc066d5b4edc11cad/registry/20261201-228c491e5f)

先体验《走台册》可在浏览器调整走位并观察两名演员最靠近的时刻；《折线议会》能从一盘败局重演保住多数的另一手；《书脊合拢的时刻》可从两个封面阅读同一间候车室。想先看一项研究，可打开《上升沿之后》的示例，比较几乎相同的应力拟合如何给出截然不同的模量。

| 槽位与源码 | 类别 | 核心机制 | 已通过的实际检查 | 成品与复验 |
|---|---|---|---|---|
| P01 [截面里的球](../../../section-sphere-inversion--228c491e5f--p01/README.md) | 工程与科研 | 用球半径加权命中概率与随机截距核联合估算群体比例 | 两条抽样路径合计 6,400 次试验，另给出粒径接近时的区间覆盖率。 | [体验](../../../section-sphere-inversion--228c491e5f--p01/evidence/rmse.png) · [审查](../../../section-sphere-inversion--228c491e5f--p01/reviews/README.md) |
| P02 [索的自重](../../../catenary-bias--228c491e5f--p02/README.md) | 工程与科研 | 悬链线解析真值与小垂度抛物模型的误差随垂跨比改变 | 重建 3,552 个扫描点和 12 个交点，数值积分独立核对。 | [体验](../../../catenary-bias--228c491e5f--p02/evidence/crossings.png) · [审查](../../../catenary-bias--228c491e5f--p02/reviews/README.md) |
| P03 [地标绕行](../../../landmark-detour--228c491e5f--p03/README.md) | 基础系统 | 在交错缺口墙栅格上对照ALT与曼哈顿启发式并核算摊销查询数 | 四角地标在三张交错门洞图上减少中位展开数 80.2%–81.4%，空图平均边扫描节约为零。 | [体验](../../../landmark-detour--228c491e5f--p03/evidence/sensitivity/groups.csv) · [审查](../../../landmark-detour--228c491e5f--p03/reviews/README.md) |
| P04 [上升沿之后](../../../ramp-relaxation--228c491e5f--p04/README.md) | 工程与科研 | 比较瞬时阶跃与有限斜坡卷积核恢复 Maxwell 支路权重 | 两模型在示例中残差均为 290 Pa，快支路估计从 0.285 变为 1.215 MPa，真值为 1.2。 | [体验](../../../ramp-relaxation--228c491e5f--p04/evidence/exploratory/sensitivity.png) · [审查](../../../ramp-relaxation--228c491e5f--p04/reviews/README.md) |
| P05 [指卡复核台](../../../punch-desk--228c491e5f--p05/README.md) | 实用软件 | 按有序赛道匹配指卡序列保留重复点错序及补打证据 | 回查跨午夜、无时针和重复打卡；80 点赛道的 12 页申诉单逐页核对身份。 | [体验](../../../punch-desk--228c491e5f--p05/evidence/v3-example/appeals.html) · [审查](../../../punch-desk--228c491e5f--p05/reviews/README.md) |
| P06 [编轮备料单](../../../spoke-order--228c491e5f--p06/README.md) | 实用软件 | 用实测ERD、法兰几何、交叉数与量测公差求两侧可购规格 | 8 组单变量重测独立核算；一次无效重签后，原 260 字节确认单完整保留。 | [体验](../../../spoke-order--228c491e5f--p06/evidence/remeasure.txt) · [审查](../../../spoke-order--228c491e5f--p06/reviews/README.md) |
| P07 [侧台道具预置簿](../../../wing-preset--228c491e5f--p07/README.md) | 实用软件 | 逐提示检查带副本标识的道具保管人与位置及复位链 | 只调换动作顺序也会生成岗位改单；右台单跟踪 HOLD 的出现和解除。 | [体验](../../../wing-preset--228c491e5f--p07/examples/right-change.html) · [审查](../../../wing-preset--228c491e5f--p07/reviews/README.md) |
| P08 [三杯盲评](../../../triangle-tray--228c491e5f--p08/README.md) | 实用软件 | 六种次序平衡与盲码配盘分离主持及答题记录并用精确二项尾检验 | 300 人、900 杯码；复核 14 页私有备样单、34 页杯签及 150 页答卷。 | [体验](../../../triangle-tray--228c491e5f--p08/evidence/cup-labels-preview.png) · [审查](../../../triangle-tray--228c491e5f--p08/reviews/README.md) |
| P09 [空椅](../../../table-of-pauses--228c491e5f--p09/README.md) | 视觉与交互作品 | 私有角色谱以杯、纸、空椅的可见状态和可交换事件推进三幕 | 三个分角进程走通 27 种三幕组合、9 种漏拍；两种就绪顺序均能起演。 | [体验](../../../table-of-pauses--228c491e5f--p09/print/cup.pdf) · [审查](../../../table-of-pauses--228c491e5f--p09/reviews/README.md) |
| P10 [走台册](../../../blocking-folio--228c491e5f--p10/README.md) | 创作工具 | 按运动线段求同一时刻最近距离和障碍交点 | Chromium 和 Firefox 重开 20 场、10,240 个定点。360 像素宽的触屏可从同一位置选出三名演员。 | [体验](../../../blocking-folio--228c491e5f--p10/evidence/rehearsed.pdf) · [审查](../../../blocking-folio--228c491e5f--p10/reviews/README.md) |
| P11 [折线议会](../../../crease-parliament--228c491e5f--p11/README.md) | 完整游戏 | 端部连续票堆逆序翻面覆盖相邻堆，以新接缝符号分配得分并求解终局 | 独立穷举核对 364 个候选动作，复盘给出首个让分点与可重演的保和手。 | [体验](../../../crease-parliament--228c491e5f--p11/evidence/v3-coach.txt) · [审查](../../../crease-parliament--228c491e5f--p11/reviews/README.md) |
| P12 [书脊合拢的时刻](../../../hours-in-the-gutter--228c491e5f--p12/README.md) | 视觉与交互作品 | 倒装书跨页共显候车椅线索并在中心会合 | 三张双面纸构成双向读本；13 页屏读版附阅读导航和独立双面对位样张。 | [体验](../../../hours-in-the-gutter--228c491e5f--p12/book/reader.pdf) · [审查](../../../hours-in-the-gutter--228c491e5f--p12/reviews/README.md) |
| P13 [继承次序台](../../../mro-loom--228c491e5f--p13/README.md) | 基础系统 | C3 合并时记录合法表头与被阻挡依赖链 | 10,400 张继承图与 CPython 交叉核对，另有 282 组 Perl 样本。 | [体验](../../../mro-loom--228c491e5f--p13/evidence/v3-all-merges.txt) · [审查](../../../mro-loom--228c491e5f--p13/reviews/README.md) |
| P14 [布卷验收图](../../../roll-inspect--228c491e5f--p14/README.md) | 实用软件 | 按实际幅宽长度归一化四分制疵点记录、合并逐卷和批次验收 | 逐码封顶后，同批测量在两个合同下分别得 120/7 与 104/7；长卷 9 页均有归属。 | [体验](../../../roll-inspect--228c491e5f--p14/evidence/sample-print.pdf) · [审查](../../../roll-inspect--228c491e5f--p14/reviews/README.md) |
| P15 [跨齿测量册](../../../span-micrometer--228c491e5f--p15/README.md) | 工程与科研 | 用公法线与基节约束反算表观变位、识别量测不可辨性 | 独立复核 864 份图纸、86,616 个跨数；分开报告几何允许范围与测量可辨识量。 | [体验](../../../span-micrometer--228c491e5f--p15/examples/work-order.txt) · [审查](../../../span-micrometer--228c491e5f--p15/reviews/README.md) |
| P16 [二阶节试验台](../../../biquad-bench--228c491e5f--p16/README.md) | 基础系统 | 逐样本定点更新与浮点基准比较稳定性及零输入极限环 | 393,216 次定点状态转移交叉核对；近陷波反例在 DC 和 Nyquist 均恢复 0.001。 | [体验](../../../biquad-bench--228c491e5f--p16/evidence/v3-basins.txt) · [审查](../../../biquad-bench--228c491e5f--p16/reviews/README.md) |

## 团队、依据与边界

实际并发上限为 7 个活跃智能体，含主智能体。4 个前期调研任务查阅参照与探查核心风险。16 个独立项目负责人分波开发，各自只写项目目录。P01–P04 各由文献、方法、复现三名独立评审检查。P05–P08、P09–P12、P13–P16 分别由工作流、创作、系统评审承担。另有一名发布审计人检查入口、来源与失效链接。主智能体负责登记、冻结、整合和推送。初审与复验条件见各行的审查入口。

计入需求配额的为 P05、P06、P07、P08、P10、P13、P14、P15、P16。依据来自已存在的操作手册、工程示例、教学或维护工作流，项目 README 写明与已有工具的差距。P15 属工程类，其名额计入需求。选题阶段通过共同登记让出已有机制，正式占用序号 898–913。[调研与共同登记回执](README.md) · [原始备选与参照](discovery/) · [来源及字体许可](sources.md)

探索结论限于各自预设的粒径模型、静力悬索、合成网格或线性黏弹模型。品评、侧台交接、演出及加工使用合成或排演输入。纸面证据采用实际 PDF 导出与栅格检查，实体出纸、真人同桌演出、齿轮和滤波器硬件测量未覆盖。各项目首页和复验记录进一步列出适用范围。

## 复现与版本

环境为 Linux、Python 3.12.14、Node 24.22.3、Chromium 156、Git 2.56.1。安装各项目注明的依赖后，从仓库根目录运行下列命令。入口回放会复制项目到临时目录，执行各自的测试和典型使用命令。研究的完整复算、浏览器交互与独立反例的命令见项目文档。

~~~sh
python _lab/batches/20261201-228c491e5f/verify.py --release
python _lab/batches/20261201-228c491e5f/replay.py
python _lab/batches/20261201-228c491e5f/replay.py P08 P11 P16
~~~

[独立发布审计](audit.md) · [整批入口与测试实跑记录](replay-results.json) · [全仓作品索引](https://github.com/juglanshutao-sudo/codex-random/blob/main/_lab/catalog/README.md) · [源分支](https://github.com/juglanshutao-sudo/codex-random/tree/batch/20261201-228c491e5f)

| 槽位 | 独立复验对应代码 | 运行或阅读入口（项目目录下） |
|---|---|---|
| P01 | [61d4e7750](https://github.com/juglanshutao-sudo/codex-random/commit/61d4e7750b1cc2af7562565d5b5b0096c692e9dc) | `python spheres.py infer evidence/profiles.csv --small 1 --large 2` |
| P02 | [6dd2d989e](https://github.com/juglanshutao-sudo/codex-random/commit/6dd2d989e7ddae99769b609cca9d72b5e08d22b4) | `python cable.py infer --span 100 --weight 12 --sag 10 --error 0.1` |
| P03 | [61d4e7750](https://github.com/juglanshutao-sudo/codex-random/commit/61d4e7750b1cc2af7562565d5b5b0096c692e9dc) | `python detour.py route examples/wall.txt --start 2,0 --goal 6,0 --budget 4` |
| P04 | [61d4e7750](https://github.com/juglanshutao-sudo/codex-random/commit/61d4e7750b1cc2af7562565d5b5b0096c692e9dc) | `python relax.py fit examples/hold.csv --strain 0.01 --duration 1.26 --taus 0.3 2` |
| P05 | [6324d15bb](https://github.com/juglanshutao-sudo/codex-random/commit/6324d15bbfc0d5980d5ac85b8008bef5056d8885) | `python punch_desk.py card examples/club-night --bib 001` |
| P06 | [cc169114d](https://github.com/juglanshutao-sudo/codex-random/commit/cc169114d4ea4b511be1dc1209c78b07372c94ad) | `python spoke_order.py plan examples/rear.json examples/stock.csv` |
| P07 | [859c1856d](https://github.com/juglanshutao-sudo/codex-random/commit/859c1856d53d14e4be092c1f7a6da657466337c7) | `python wing_preset.py audit examples/dress-1.json` |
| P08 | [cc71cd2a8](https://github.com/juglanshutao-sudo/codex-random/commit/cc71cd2a841e4bb66ffd51fdf5c0f370fa46a261) | `python examples/demo.py citrus-demo` |
| P09 | [f0bec64e7](https://github.com/juglanshutao-sudo/codex-random/commit/f0bec64e7080be383e7cc0a46b79a66c623a94ad) | `python rehearse.py --order CPT` |
| P10 | [5226dea48](https://github.com/juglanshutao-sudo/codex-random/commit/5226dea48a69a1e9e378fb7336d604456074d146) | `python -m http.server 8000 --bind 127.0.0.1` |
| P11 | [554e114ce](https://github.com/juglanshutao-sudo/codex-random/commit/554e114ce9d234e4c62633dc8875c2520bebca90) | `python play.py replay examples/03-lost-majority.json --coach` |
| P12 | [10378ad4d](https://github.com/juglanshutao-sudo/codex-random/commit/10378ad4d419e67169f3142d72eeab92adf5b5b3) | `打开 book/reader.pdf，可从两个封面开始` |
| P13 | [b7d779790](https://github.com/juglanshutao-sudo/codex-random/commit/b7d779790b118b50beab822523a7c780d172338c) | `python mro_loom.py inspect examples/stream.json Writer --trace` |
| P14 | [8ac021e23](https://github.com/juglanshutao-sudo/codex-random/commit/8ac021e239acd85bafe08a56f236c4679ba216bb) | `python roll_inspect.py examples/lot.json examples/defects.csv --contract examples/contract.json --out receiving-27` |
| P15 | [826afd564](https://github.com/juglanshutao-sudo/codex-random/commit/826afd5643258a89c2ca35a4ce2056a3cbc09448) | `python span_micrometer.py inspect examples/pinion.json examples/readings.csv` |
| P16 | [648b28463](https://github.com/juglanshutao-sudo/codex-random/commit/648b28463e9bb1b1357462d5fc03246992c15404) | `python bench.py examples/crossover.json` |

源码分支按项目保留版本史。整合时只加入登记目录，在最新默认分支上重建共享目录，再读回并比对 Git 树对象。此前分波到达默认分支的提交为 [P01–P04](https://github.com/juglanshutao-sudo/codex-random/commit/772003a24aeadc011d4bd7825363f0df9847ebde)、[P05–P07](https://github.com/juglanshutao-sudo/codex-random/commit/7816ea8a2c5ddf7cc07f31a04c8b11fb1722a5f5)、[P13、P15](https://github.com/juglanshutao-sudo/codex-random/commit/801f47ef4082d063bb6613ae79ab7f054769b9d4) 及 [P08、P09、P11、P14、P16](https://github.com/juglanshutao-sudo/codex-random/commit/9e23b3a203839cfd055ad9d5d5f111c8ae40d7de)。如需重建成品，从复验表中的版本提取相应目录，执行项目 README 所列命令，并与留存证据比较。
