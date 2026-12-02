# 批次 20261201-55f5acddbf

已收录 16 / 16 份项目记录。各项目的状态、版本和运行方式来自其元数据。

[交付报告与优先体验](report.md) · [GitHub 回执](receipt.md) · [立项比较与候选池](discovery.md) · [整批实测记录](verification.json)

## 视觉与交互作品

### P12 · Mirror Folio

状态 已完成　·　版本 V3

用同一种子对比两束反射轨迹，检视中心线的单次接触，在指定轮次导出并重开单张或双联 SVG 印本。

核心机制 Seeded polygon-edge reflection bundles, held/working diptych and finite same-edge outgoing-state recurrence inspection

运行 ` python -m http.server 8012 --bind 127.0.0.1 `

[源码](../../../mirror-folio--55f5--p12) · [项目记录](../../../mirror-folio--55f5--p12/project.json) · [运行说明](../../../mirror-folio--55f5--p12/README.md) · [入口](../../../mirror-folio--55f5--p12/index.html) · [截图](../../../mirror-folio--55f5--p12/evidence/desktop-v3.png) · [截图](../../../mirror-folio--55f5--p12/evidence/mobile-v3.png) · [评审](reviews/P12-visualqa.md) · [证据](../../../mirror-folio--55f5--p12/evidence/v0-model.json) · [证据](../../../mirror-folio--55f5--p12/evidence/v1-browser.json) · [证据](../../../mirror-folio--55f5--p12/evidence/desktop.png) · [证据](../../../mirror-folio--55f5--p12/evidence/mobile.png) · [证据](../../../mirror-folio--55f5--p12/stages.md) · [证据](../../../mirror-folio--55f5--p12/evidence/v2-retest.json) · [证据](../../../mirror-folio--55f5--p12/evidence/v3-editions.json) · [证据](../../../mirror-folio--55f5--p12/evidence/angle-study.svg) · [证据](../../../mirror-folio--55f5--p12/evidence)

项目记录 SHA-256 `f270496e72ba5ae992cd87f97ef0d629425442f3006332c625ada41114aadd15`

## 游戏

### P09 · Quarterfall

状态 已完成　·　版本 V3

六乘六重力四连棋，每次落子后重力顺时针转向。可挑战电脑、查看终局与逐步回放。

核心机制 Fixed-grid rotating-gravity connect four with stable compaction after every drop

运行 ` python -m http.server 8000 `

[源码](../../../quarterfall--55f5--p09) · [项目记录](../../../quarterfall--55f5--p09/project.json) · [运行说明](../../../quarterfall--55f5--p09/README.md) · [入口](../../../quarterfall--55f5--p09/index.html) · [截图](../../../quarterfall--55f5--p09/evidence/desktop.png) · [截图](../../../quarterfall--55f5--p09/evidence/mobile-study.png) · [评审](reviews/P09-visualqa.md) · [证据](../../../quarterfall--55f5--p09/docs/stages.md) · [证据](../../../quarterfall--55f5--p09/docs/design.md) · [证据](../../../quarterfall--55f5--p09/evidence/operated.json) · [证据](../../../quarterfall--55f5--p09/evidence/keyboard.json) · [证据](../../../quarterfall--55f5--p09/evidence/mobile.png) · [证据](../../../quarterfall--55f5--p09/evidence/finished.png) · [证据](../../../quarterfall--55f5--p09/evidence/mobile-finished.png) · [证据](../../../quarterfall--55f5--p09/evidence/move-study.png) · [证据](../../../quarterfall--55f5--p09/tests/spike.mjs) · [证据](../../../quarterfall--55f5--p09/tests/engine.mjs) · [证据](../../../quarterfall--55f5--p09/tests/study.mjs) · [证据](../../../quarterfall--55f5--p09/tests/keyboard.py) · [证据](../../../quarterfall--55f5--p09/tests/browser.py) · [证据](../../../quarterfall--55f5--p09/evidence)

项目记录 SHA-256 `a0846dc9419ca66243abad1360380638c13445ea1b972f8a52e6b54a3ae80c74`

## 实用独立软件

### P05 · LogStride

状态 已完成　·　版本 V3

资料馆可将一份 LAS 测井文件变成分曲线缺测区间表、深度异常清单及带源文件指纹的工单。

核心机制 恢复折行记录并追踪测量值的物理行号，将声明空值与采样步差分开核查。

运行 ` python3 -B logstride.py examples/intake.las `

[源码](../../../log-stride--55f5--p05) · [项目记录](../../../log-stride--55f5--p05/project.json) · [运行说明](../../../log-stride--55f5--p05/README.md) · [入口](../../../log-stride--55f5--p05/logstride.py) · [演示](../../../log-stride--55f5--p05/evidence/V3.md) · [评审](reviews/P05-deskqa.md) · [证据](../../../log-stride--55f5--p05/evidence/V0.md) · [证据](../../../log-stride--55f5--p05/evidence/V1.md) · [证据](../../../log-stride--55f5--p05/evidence/V1-oracle.jsonl) · [证据](../../../log-stride--55f5--p05/evidence/V2.md) · [证据](../../../log-stride--55f5--p05/evidence/V3-joint.json) · [示例](../../../log-stride--55f5--p05/examples) · [证据](../../../log-stride--55f5--p05/evidence)

项目记录 SHA-256 `5a5848546d42a2e4253e696ecbc3effbee5798f88bf5f33f43ce80bcb5904a47`

### P06 · MeterWalk

状态 已完成　·　版本 V3

乐谱编辑者按小节与声部定位越线、缺时及稀疏进入，查看对应 XML 子元素与分数拍位。

核心机制 Score-order division changes, directional cursor reconstruction and per-voice interval union in exact rational time

运行 ` python3 meterwalk.py fixtures/volkslied.mxl --part P2 --measure 2 --timeline `

[源码](../../../meter-walk--55f5--p06) · [项目记录](../../../meter-walk--55f5--p06/project.json) · [运行说明](../../../meter-walk--55f5--p06/README.md) · [入口](../../../meter-walk--55f5--p06/meterwalk.py) · [演示](../../../meter-walk--55f5--p06/evidence/stages.md) · [评审](reviews/P06-deskqa.md) · [证据](../../../meter-walk--55f5--p06/evidence/v0.py) · [证据](../../../meter-walk--55f5--p06/test_meterwalk.py) · [证据](../../../meter-walk--55f5--p06/test_divisions.py) · [证据](../../../meter-walk--55f5--p06/fixtures/divisions.musicxml) · [证据](../../../meter-walk--55f5--p06/fixtures/divisions-late.musicxml) · [证据](../../../meter-walk--55f5--p06/fixtures/volkslied.mxl) · [证据](../../../meter-walk--55f5--p06/evidence)

项目记录 SHA-256 `71755b79c3090db4a714daba77c40d55c510780946c99e992ffd62e48621f673`

### P07 · AscenderScope

状态 已完成　·　版本 V4

定位静态字体越过 Win、Typo 与 hhea 窗口的字形、码点与上下越界量。

核心机制 Curve extrema of decomposed OpenType outlines versus three metric windows and a signed interline clearance witness.

运行 ` python ascenderscope.py examples/adversary.ttf `

[源码](../../../ascender-scope--55f5--p07) · [项目记录](../../../ascender-scope--55f5--p07/project.json) · [运行说明](../../../ascender-scope--55f5--p07/README.md) · [入口](../../../ascender-scope--55f5--p07/ascenderscope.py) · [演示](../../../ascender-scope--55f5--p07/evidence/raster-pair.png) · [评审](reviews/P07-deskqa.md) · [证据](../../../ascender-scope--55f5--p07/evidence/stages.md) · [证据](../../../ascender-scope--55f5--p07/evidence/adversary.txt) · [证据](../../../ascender-scope--55f5--p07/evidence/dejavu.txt) · [证据](../../../ascender-scope--55f5--p07/evidence/tests.txt) · [证据](../../../ascender-scope--55f5--p07/evidence/v3-aligned.json) · [证据](../../../ascender-scope--55f5--p07/evidence/v3-shifted.json) · [示例](../../../ascender-scope--55f5--p07/examples) · [证据](../../../ascender-scope--55f5--p07/evidence)

项目记录 SHA-256 `07ec127295a66dffc0b0fcf80d97423cc896bb81a8ce56a94e098213846deee1`

### P08 · LicenseFork

状态 已完成　·　版本 V3

发行工程师逐包核对许可字段，按明确策略保留可选分支、审查原因和源码范围。

核心机制 SPDX expression parser with exact exception binding and compositional three-valued policy witnesses

运行 ` python3 licensefork.py expr 'MIT AND (GPL-3.0-only OR Apache-2.0 WITH LLVM-exception)' --policy examples/policy.json --explain `

[源码](../../../license-fork--55f5--p08) · [项目记录](../../../license-fork--55f5--p08/project.json) · [运行说明](../../../license-fork--55f5--p08/README.md) · [入口](../../../license-fork--55f5--p08/licensefork.py) · [演示](../../../license-fork--55f5--p08/evidence/release-policy-comparison.json) · [评审](reviews/P08-deskqa.md) · [证据](../../../license-fork--55f5--p08/evidence/stages.md) · [证据](../../../license-fork--55f5--p08/evidence/v0_probe.py) · [证据](../../../license-fork--55f5--p08/test_licensefork.py) · [证据](../../../license-fork--55f5--p08/test_provenance.py) · [证据](../../../license-fork--55f5--p08/test_comparison.py) · [示例](../../../license-fork--55f5--p08/examples) · [证据](../../../license-fork--55f5--p08/evidence)

项目记录 SHA-256 `f048930d7c4370d35c817270f238135a1beb26ba5c3bf9403d66433c0c0a3f72`

## 创作工具

### P10 · KerfNest

状态 已完成　·　版本 V4

从盒体内尺寸与实测板厚生成六块指接板。按给定板材尺寸排版，检查旋转与间距，导出单张 SVG 或多张毫米图纸 ZIP。

核心机制 Face-owned 3D shell partition with alternating edge segments, half-kerf contour offsets and dimensioned SVG sheet export

运行 ` python -m http.server 8000 --bind 127.0.0.1 `

[源码](../../../kerf-nest--55f5--p10) · [项目记录](../../../kerf-nest--55f5--p10/project.json) · [运行说明](../../../kerf-nest--55f5--p10/README.md) · [入口](../../../kerf-nest--55f5--p10/index.html) · [截图](../../../kerf-nest--55f5--p10/evidence/stock.png) · [截图](../../../kerf-nest--55f5--p10/evidence/mobile-stock.png) · [评审](reviews/P10-visualqa.md) · [证据](../../../kerf-nest--55f5--p10/evidence/v0-plan.md) · [证据](../../../kerf-nest--55f5--p10/evidence/v0-solid.json) · [证据](../../../kerf-nest--55f5--p10/evidence/v1-browser.json) · [证据](../../../kerf-nest--55f5--p10/evidence/desktop.png) · [证据](../../../kerf-nest--55f5--p10/evidence/mobile.png) · [证据](../../../kerf-nest--55f5--p10/evidence/assembly.png) · [证据](../../../kerf-nest--55f5--p10/STAGES.md) · [证据](../../../kerf-nest--55f5--p10/evidence/v2-browser.json) · [证据](../../../kerf-nest--55f5--p10/evidence/v3-browser.json) · [证据](../../../kerf-nest--55f5--p10/evidence/v3-exact-stock.json) · [证据](../../../kerf-nest--55f5--p10/evidence)

项目记录 SHA-256 `ec425b235f4873ddde09097feead19a1c32d4cce34b870674524ec3fcb550f67`

### P11 · Flip Register

状态 已完成　·　版本 V3

以原创六姿态飞蛾为起点绘制、复制、调时并向引擎交付可复核的像素动画。

核心机制 逐格索引色画板、前帧重影与可变时长曝光表，直接编码带透明索引的 PNG 和 JSON 时序。

运行 ` python -m http.server 8000 --bind 127.0.0.1 `

[源码](../../../flip-register--55f5--p11) · [项目记录](../../../flip-register--55f5--p11/project.json) · [运行说明](../../../flip-register--55f5--p11/README.md) · [入口](../../../flip-register--55f5--p11/index.html) · [截图](../../../flip-register--55f5--p11/evidence/v3-desktop.png) · [截图](../../../flip-register--55f5--p11/evidence/v3-mobile.png) · [评审](reviews/P11-visualqa.md) · [证据](../../../flip-register--55f5--p11/evidence/stages.md) · [证据](../../../flip-register--55f5--p11/evidence/design.md) · [证据](../../../flip-register--55f5--p11/evidence/v0.txt) · [证据](../../../flip-register--55f5--p11/evidence/v1.txt) · [证据](../../../flip-register--55f5--p11/evidence/v1-desktop.png) · [证据](../../../flip-register--55f5--p11/evidence/v1-mobile.png) · [证据](../../../flip-register--55f5--p11/examples/ember-study-atlas.zip) · [证据](../../../flip-register--55f5--p11/evidence/v2-before.txt) · [证据](../../../flip-register--55f5--p11/evidence/v2-after.txt) · [证据](../../../flip-register--55f5--p11/evidence/v3.txt) · [证据](../../../flip-register--55f5--p11/examples/lunar-moth-atlas.zip) · [示例](../../../flip-register--55f5--p11/examples) · [证据](../../../flip-register--55f5--p11/evidence)

项目记录 SHA-256 `c8eb049ea8480afc111c5f2adf0e358644c0b13ab27ee721cc7cd1e4ea402f9b`

## AI 工作流应用

### P15 · Cultivar Desk

状态 已完成　·　版本 V3

用 Wine 的 13 项理化测量产生候选类别，逐类核对覆盖与集合宽度，重开与导出人工复核轨迹。

核心机制 Multinomial logistic regression and label-conditional split-conformal rank sets, train-only standardized neighbors, and persistent human review.

运行 ` python evidence/workflow.py `

[源码](../../../cultivar-desk--55f5--p15) · [项目记录](../../../cultivar-desk--55f5--p15/project.json) · [运行说明](../../../cultivar-desk--55f5--p15/README.md) · [入口](../../../cultivar-desk--55f5--p15/cultivar.py) · [演示](../../../cultivar-desk--55f5--p15/evidence/v3-queue.json) · [评审](reviews/P15-systemsqa.md) · [证据](../../../cultivar-desk--55f5--p15/evidence/stages.md) · [证据](../../../cultivar-desk--55f5--p15/evidence/probe.txt) · [证据](../../../cultivar-desk--55f5--p15/evidence/holdout.json) · [证据](../../../cultivar-desk--55f5--p15/evidence/review-replay.json) · [证据](../../../cultivar-desk--55f5--p15/evidence/test-v1.txt) · [示例](../../../cultivar-desk--55f5--p15/examples) · [证据](../../../cultivar-desk--55f5--p15/evidence)

项目记录 SHA-256 `05a8c1527510a36b678340cd95809eb4106e62da9178671cc13e5e9062096c9d`

## 工程与科研

### P01 · ClockScatter

状态 已完成　·　版本 V3

A trace analyzer and reproducible study comparing estimator bias, finite-record variance and effective degrees of freedom across averaging times and noise models.

核心机制 Paired Monte Carlo and exact Gaussian covariance of overlapping and aligned Allan variance estimates

运行 ` python -B clockscatter.py analyze examples/frequency.csv --period 0.25 --m 1 2 8 `

[源码](../../../clock-scatter--55f5--p01) · [项目记录](../../../clock-scatter--55f5--p01/project.json) · [运行说明](../../../clock-scatter--55f5--p01/README.md) · [演示](../../../clock-scatter--55f5--p01/evidence/theory.csv) · [评审](reviews/P01-methods.md) · [评审](reviews/P01-replica.md) · [评审](reviews/P01-scholar.md) · [证据](../../../clock-scatter--55f5--p01/docs/protocol.md) · [证据](../../../clock-scatter--55f5--p01/docs/iterations.md) · [证据](../../../clock-scatter--55f5--p01/evidence/frozen/replicates.csv.gz) · [证据](../../../clock-scatter--55f5--p01/evidence/frozen/summary.csv) · [证据](../../../clock-scatter--55f5--p01/evidence/frozen/decisions.json) · [证据](../../../clock-scatter--55f5--p01/evidence/study.png) · [证据](../../../clock-scatter--55f5--p01/docs/errata.md) · [证据](../../../clock-scatter--55f5--p01/evidence/v2-replay.txt) · [证据](../../../clock-scatter--55f5--p01/docs/finite-gaussian.md) · [证据](../../../clock-scatter--55f5--p01/evidence/v3-verification.txt) · [示例](../../../clock-scatter--55f5--p01/examples) · [证据](../../../clock-scatter--55f5--p01/evidence)

项目记录 SHA-256 `3727b299a0bdd1fa9dea867ec709e50f9563bd5e903e6fdf05eb7b7a2bdfb949`

### P02 · TurnWitness

状态 已完成　·　版本 V3

判断三个 binary64 平面点的精确转向，复现浮点抵消与溢出。

核心机制 带误差界的方向判定、带指数跨度证明的二次幂缩放、整数网格回退与独立有理数预言机

运行 ` python3 turnwitness.py 0 0 134217728 134217729 134217729 134217730 `

[源码](../../../turn-witness--55f5--p02) · [项目记录](../../../turn-witness--55f5--p02/project.json) · [运行说明](../../../turn-witness--55f5--p02/README.md) · [入口](../../../turn-witness--55f5--p02/turnwitness.py) · [演示](../../../turn-witness--55f5--p02/evidence/v3-scaling.json) · [评审](reviews/P02-methods.md) · [评审](reviews/P02-replica.md) · [评审](reviews/P02-scholar.md) · [证据](../../../turn-witness--55f5--p02/evidence/protocol.md) · [证据](../../../turn-witness--55f5--p02/evidence/v0.json) · [证据](../../../turn-witness--55f5--p02/evidence/v1-primary.json) · [证据](../../../turn-witness--55f5--p02/evidence/example.json) · [证据](../../../turn-witness--55f5--p02/STAGES.md) · [证据](../../../turn-witness--55f5--p02/evidence/v2-mixture.json) · [证据](../../../turn-witness--55f5--p02/evidence/scaling-plan.md) · [证据](../../../turn-witness--55f5--p02/evidence)

项目记录 SHA-256 `5c2af7735793b4928f50aa7fa15510ebf8be0ed9ea67e6358be9268b8b8f1fab`

### P03 · DecayBench

状态 已完成　·　版本 V4

从房间脉冲响应估计宽带 T20；用配对模拟检验尾噪补偿与原始反向积分。

核心机制 Schroeder energy regression versus tail-noise subtraction, intersection truncation and exponential residual integration

运行 ` python decay.py evidence/v1/example.wav `

[源码](../../../decay-bench--55f5--p03) · [项目记录](../../../decay-bench--55f5--p03/project.json) · [运行说明](../../../decay-bench--55f5--p03/README.md) · [演示](../../../decay-bench--55f5--p03/evidence/v1/summary.json) · [评审](reviews/P03-methods.md) · [评审](reviews/P03-replica.md) · [评审](reviews/P03-scholar.md) · [证据](../../../decay-bench--55f5--p03/DESIGN.md) · [证据](../../../decay-bench--55f5--p03/STAGES.md) · [证据](../../../decay-bench--55f5--p03/evidence/v0.json) · [证据](../../../decay-bench--55f5--p03/evidence/v1/grid.csv) · [证据](../../../decay-bench--55f5--p03/evidence/v1/adverse.csv) · [证据](../../../decay-bench--55f5--p03/evidence/v1/wav-result.json) · [证据](../../../decay-bench--55f5--p03/evidence/v1/tests.txt) · [证据](../../../decay-bench--55f5--p03/evidence/v2/before.txt) · [证据](../../../decay-bench--55f5--p03/evidence/v2/after.txt) · [证据](../../../decay-bench--55f5--p03/evidence/v2/reproduction.txt) · [证据](../../../decay-bench--55f5--p03/evidence/v3/shape-cases.csv) · [证据](../../../decay-bench--55f5--p03/evidence/v3/shape-summary.json) · [证据](../../../decay-bench--55f5--p03/evidence/v3/shape-profiles.png) · [证据](../../../decay-bench--55f5--p03/evidence/v3/measured-crops.json) · [证据](../../../decay-bench--55f5--p03/evidence/v3/tests.txt) · [证据](../../../decay-bench--55f5--p03/evidence/v3/reproduction.txt) · [证据](../../../decay-bench--55f5--p03/examples/ATTRIBUTION.md) · [证据](../../../decay-bench--55f5--p03/evidence/v4/before.txt) · [证据](../../../decay-bench--55f5--p03/evidence/v4/tests.txt) · [证据](../../../decay-bench--55f5--p03/evidence/v4/reproduction.txt) · [示例](../../../decay-bench--55f5--p03/examples) · [证据](../../../decay-bench--55f5--p03/evidence)

项目记录 SHA-256 `8e161f03337abcee3cf73d865865982f1ff9e239c279910ef0035b5c944a3905`

### P04 · SeatForge

状态 已完成　·　版本 V3

在固定优先序与容量下比较两种分配机制的改报机会，以首轮优先人数计算 Boston 可达学校，并用全报告穷举复核。

核心机制 Paired unilateral adjacent-report audit of Boston immediate acceptance and student-proposing deferred acceptance

运行 ` python seatforge.py examples/crossing.json `

[源码](../../../seat-forge--55f5--p04) · [项目记录](../../../seat-forge--55f5--p04/project.json) · [运行说明](../../../seat-forge--55f5--p04/README.md) · [入口](../../../seat-forge--55f5--p04/seatforge.py) · [演示](../../../seat-forge--55f5--p04/evidence/frontier-summary.json) · [评审](reviews/P04-methods.md) · [评审](reviews/P04-replica.md) · [评审](reviews/P04-scholar.md) · [证据](../../../seat-forge--55f5--p04/evidence/witness.json) · [证据](../../../seat-forge--55f5--p04/evidence/summary.json) · [证据](../../../seat-forge--55f5--p04/evidence/panel.jsonl) · [证据](../../../seat-forge--55f5--p04/evidence/exhaustive.jsonl.gz) · [证据](../../../seat-forge--55f5--p04/docs/preregistration.md) · [证据](../../../seat-forge--55f5--p04/docs/stages.md) · [证据](../../../seat-forge--55f5--p04/evidence/missed-adjacent.json) · [证据](../../../seat-forge--55f5--p04/evidence/frontier-oracle.jsonl.gz) · [证据](../../../seat-forge--55f5--p04/evidence/frontier-panel.jsonl.gz) · [示例](../../../seat-forge--55f5--p04/examples) · [证据](../../../seat-forge--55f5--p04/evidence)

项目记录 SHA-256 `ad245793e54a56b24027b3b99806975162cb7aaf9d1c570aa0a6af9de570f392`

### P16 · Cam Folio

状态 已完成　·　版本 V3

Export a centred roller disk cam and locate continuous pressure peaks and pressure-only base-radius bounds; reproduce a preregistered 36-case midpoint study.

核心机制 Inverse kinematics of a piecewise driven disk cam with normal roller offsets, signed curvature and a paired pressure-peak approximation study

运行 ` python3 -B camfolio.py examples/index-wheel.json --out build/index-wheel `

[源码](../../../cam-folio--55f5--p16) · [项目记录](../../../cam-folio--55f5--p16/project.json) · [运行说明](../../../cam-folio--55f5--p16/README.md) · [演示](../../../cam-folio--55f5--p16/evidence/between-rows-report.json) · [评审](reviews/P16-replica.md) · [评审](reviews/P16-scholar.md) · [评审](reviews/P16-systemsqa.md) · [证据](../../../cam-folio--55f5--p16/docs/protocol.md) · [证据](../../../cam-folio--55f5--p16/docs/iterations.md) · [证据](../../../cam-folio--55f5--p16/evidence/v0.json) · [证据](../../../cam-folio--55f5--p16/evidence/v2-checks.json) · [证据](../../../cam-folio--55f5--p16/evidence/study/full_cycles.csv) · [证据](../../../cam-folio--55f5--p16/evidence/v1-tests.txt) · [证据](../../../cam-folio--55f5--p16/evidence/index-wheel-report.json) · [证据](../../../cam-folio--55f5--p16/evidence/short-stroke-report.json) · [证据](../../../cam-folio--55f5--p16/evidence/study/measurements.csv) · [证据](../../../cam-folio--55f5--p16/evidence/study/decisions.json) · [证据](../../../cam-folio--55f5--p16/evidence/study/pressure-study.png) · [证据](../../../cam-folio--55f5--p16/docs/peak-equation.md) · [证据](../../../cam-folio--55f5--p16/evidence/metu-pressure-report.json) · [证据](../../../cam-folio--55f5--p16/evidence/v3-tests.txt) · [示例](../../../cam-folio--55f5--p16/examples) · [证据](../../../cam-folio--55f5--p16/evidence)

项目记录 SHA-256 `aebe709b675bdbb3afd14db101100e451caaab208257b746650204a1918c4673`

## 基础系统

### P13 · Trace Lantern

状态 已完成　·　版本 V3

检查有限事件记录的时序约束，定位触发点和守卫断裂位置。

核心机制 共享子式反向求值，记录最早见证或阻断，按区间展开证明依赖

运行 ` python3 -B lantern.py 'G (request -> F ack)' examples/retry.json --proof `

[源码](../../../trace-lantern--55f5--p13) · [项目记录](../../../trace-lantern--55f5--p13/project.json) · [运行说明](../../../trace-lantern--55f5--p13/README.md) · [入口](../../../trace-lantern--55f5--p13/lantern.py) · [演示](../../../trace-lantern--55f5--p13/evidence/v3-interleaved.json) · [评审](reviews/P13-systemsqa.md) · [证据](../../../trace-lantern--55f5--p13/evidence/protocol.md) · [证据](../../../trace-lantern--55f5--p13/evidence/v0.json) · [证据](../../../trace-lantern--55f5--p13/evidence/v1.json) · [证据](../../../trace-lantern--55f5--p13/evidence/retry.txt) · [证据](../../../trace-lantern--55f5--p13/STAGES.md) · [示例](../../../trace-lantern--55f5--p13/examples) · [证据](../../../trace-lantern--55f5--p13/evidence)

项目记录 SHA-256 `f1cad842b031fe1779fce4eae93db898f87981e077a3d36e27af3f51124cb9f7`

### P14 · UnitQuill

状态 已完成　·　版本 V4

从一组物理方程反推未知变量的量纲、自由维度与有源码位置的矛盾证书。

核心机制 源码约束编译、带证书的有理数行消元、七个 SI 维度的同时求解

运行 ` python3 -B unitquill.py --constraints examples/rc.uq `

[源码](../../../unit-quill--55f5--p14) · [项目记录](../../../unit-quill--55f5--p14/project.json) · [运行说明](../../../unit-quill--55f5--p14/README.md) · [入口](../../../unit-quill--55f5--p14/unitquill.py) · [演示](../../../unit-quill--55f5--p14/evidence/v3-suspension.json) · [评审](reviews/P14-systemsqa.md) · [证据](../../../unit-quill--55f5--p14/STAGES.md) · [证据](../../../unit-quill--55f5--p14/evidence/v0-oracle.json) · [证据](../../../unit-quill--55f5--p14/evidence/v1-models.json) · [证据](../../../unit-quill--55f5--p14/test_unitquill.py) · [证据](../../../unit-quill--55f5--p14/oracle.py) · [示例](../../../unit-quill--55f5--p14/examples) · [证据](../../../unit-quill--55f5--p14/evidence)

项目记录 SHA-256 `cc7460d2a204b89d2b418581a93b46b76c9d76ab5cb6c74ec4f4b9b38d7333b4`

[重建与核验方法](MAINTENANCE.md)
