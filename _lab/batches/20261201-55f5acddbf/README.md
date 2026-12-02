# 批次 20261201-55f5acddbf

已收录 16 / 16 份项目记录。各项目的状态、版本和运行方式来自其元数据。

[立项比较与候选池](discovery.md)

## 实用独立软件

### P05 · LogStride

状态 candidate for independent retest　·　版本 V3

资料馆可将一份 LAS 测井文件变成分曲线缺测区间表、深度异常清单及带源文件指纹的工单。

核心机制 恢复折行记录并追踪测量值的物理行号，将声明空值与采样步差分开核查。

运行 ` python3 -B logstride.py examples/intake.las `

[源码](../../../log-stride--55f5--p05) · [项目记录](../../../log-stride--55f5--p05/project.json) · [运行说明](../../../log-stride--55f5--p05/README.md) · [入口](../../../log-stride--55f5--p05/logstride.py) · [证据](../../../log-stride--55f5--p05/evidence/V0.md) · [证据](../../../log-stride--55f5--p05/evidence/V1.md) · [证据](../../../log-stride--55f5--p05/evidence/V1-oracle.jsonl) · [证据](../../../log-stride--55f5--p05/evidence/V2.md) · [证据](../../../log-stride--55f5--p05/evidence/V3-joint.json) · [证据](../../../log-stride--55f5--p05/evidence/V3.md) · [示例](../../../log-stride--55f5--p05/examples) · [证据](../../../log-stride--55f5--p05/evidence) · [评审](reviews/P05-deskqa.md)

项目记录 SHA-256 `35b976b76b3e5675e8f792cf7b5a25e4cd0cce10cda86bff2285b6a0c6541c71`

### P06 · MeterWalk

状态 项目记录未标注　·　版本 项目记录未标注

乐谱编辑者按小节与声部定位越线、缺时及稀疏进入，查看对应 XML 子元素与分数拍位。

核心机制 Exact rational reconstruction of a MusicXML part cursor and per-voice interval union

运行 ` python3 meterwalk.py fixtures/volkslied.mxl --part P2 --measure 2 --timeline `

[源码](../../../meter-walk--55f5--p06) · [项目记录](../../../meter-walk--55f5--p06/project.json) · [运行说明](../../../meter-walk--55f5--p06/README.md) · [入口](../../../meter-walk--55f5--p06/meterwalk.py) · [证据](../../../meter-walk--55f5--p06/evidence/stages.md) · [证据](../../../meter-walk--55f5--p06/evidence/v0.py) · [证据](../../../meter-walk--55f5--p06/test_meterwalk.py) · [证据](../../../meter-walk--55f5--p06/evidence) · [评审](reviews/P06-deskqa.md)

项目记录 SHA-256 `bcf2d6a96995839b5973f5d26365b7a7a7880dd306c34ef1018edf3512a05b2d`

### P07 · AscenderScope

状态 candidate for independent retest　·　版本 V3

定位静态字体越过 Win、Typo 与 hhea 窗口的字形、码点与上下越界量。

核心机制 Curve extrema of decomposed OpenType outlines versus three metric windows and a signed interline clearance witness.

运行 ` python ascenderscope.py examples/adversary.ttf `

[源码](../../../ascender-scope--55f5--p07) · [项目记录](../../../ascender-scope--55f5--p07/project.json) · [运行说明](../../../ascender-scope--55f5--p07/README.md) · [入口](../../../ascender-scope--55f5--p07/ascenderscope.py) · [证据](../../../ascender-scope--55f5--p07/evidence/stages.md) · [证据](../../../ascender-scope--55f5--p07/evidence/adversary.txt) · [证据](../../../ascender-scope--55f5--p07/evidence/dejavu.txt) · [证据](../../../ascender-scope--55f5--p07/evidence/tests.txt) · [证据](../../../ascender-scope--55f5--p07/evidence/v3-aligned.json) · [证据](../../../ascender-scope--55f5--p07/evidence/v3-shifted.json) · [证据](../../../ascender-scope--55f5--p07/evidence/raster-pair.png) · [示例](../../../ascender-scope--55f5--p07/examples) · [证据](../../../ascender-scope--55f5--p07/evidence) · [评审](reviews/P07-deskqa.md)

项目记录 SHA-256 `d28c28eabcb67e8bf3c8d1ac654ccaccc3c7bc45caca719e6e6fb8c1a147ef3c`

### P08 · LicenseFork

状态 项目记录未标注　·　版本 项目记录未标注

发行工程师逐包核对许可字段，按明确策略保留可选分支、审查原因和源码范围。

核心机制 SPDX expression parser with exact exception binding and compositional three-valued policy witnesses

运行 ` python3 licensefork.py expr 'MIT AND (GPL-3.0-only OR Apache-2.0 WITH LLVM-exception)' --policy examples/policy.json --explain `

[源码](../../../license-fork--55f5--p08) · [项目记录](../../../license-fork--55f5--p08/project.json) · [运行说明](../../../license-fork--55f5--p08/README.md) · [入口](../../../license-fork--55f5--p08/licensefork.py) · [证据](../../../license-fork--55f5--p08/evidence/stages.md) · [证据](../../../license-fork--55f5--p08/evidence/v0_probe.py) · [证据](../../../license-fork--55f5--p08/test_licensefork.py) · [证据](../../../license-fork--55f5--p08/test_provenance.py) · [证据](../../../license-fork--55f5--p08/test_comparison.py) · [证据](../../../license-fork--55f5--p08/evidence/release-policy-comparison.json) · [示例](../../../license-fork--55f5--p08/examples) · [证据](../../../license-fork--55f5--p08/evidence) · [评审](reviews/P08-deskqa.md)

项目记录 SHA-256 `096be5571babebcdf0e083d417e32302e5ac875c7a85ea0fafa3d640ee82744e`

## 创作工具

### P11 · Flip Register

状态 项目记录未标注　·　版本 项目记录未标注

以原创六姿态飞蛾为起点绘制、复制、调时并向引擎交付可复核的像素动画。

核心机制 逐格索引色画板、前帧重影与可变时长曝光表，直接编码带透明索引的 PNG 和 JSON 时序。

运行 ` python -m http.server 8000 --bind 127.0.0.1 `

[源码](../../../flip-register--55f5--p11) · [项目记录](../../../flip-register--55f5--p11/project.json) · [运行说明](../../../flip-register--55f5--p11/README.md) · [入口](../../../flip-register--55f5--p11/index.html) · [证据](../../../flip-register--55f5--p11/evidence/stages.md) · [证据](../../../flip-register--55f5--p11/evidence/design.md) · [证据](../../../flip-register--55f5--p11/evidence/v0.txt) · [证据](../../../flip-register--55f5--p11/evidence/v1.txt) · [证据](../../../flip-register--55f5--p11/evidence/v1-desktop.png) · [证据](../../../flip-register--55f5--p11/evidence/v1-mobile.png) · [证据](../../../flip-register--55f5--p11/examples/ember-study-atlas.zip) · [示例](../../../flip-register--55f5--p11/examples) · [证据](../../../flip-register--55f5--p11/evidence) · [评审](reviews/P11-visualqa.md)

项目记录 SHA-256 `71f7cc497618c03c989af6f334b162be9f6a2997d74008701e31b1748b521f93`

## AI 工作流应用

### P15 · Cultivar Desk

状态 项目记录未标注　·　版本 项目记录未标注

用 Wine 的 13 项理化测量产生候选类别，逐类核对覆盖与集合宽度，重开与导出人工复核轨迹。

核心机制 Multinomial logistic regression and label-conditional split-conformal rank sets, train-only standardized neighbors, and persistent human review.

运行 ` python evidence/workflow.py `

[源码](../../../cultivar-desk--55f5--p15) · [项目记录](../../../cultivar-desk--55f5--p15/project.json) · [运行说明](../../../cultivar-desk--55f5--p15/README.md) · [入口](../../../cultivar-desk--55f5--p15/cultivar.py) · [证据](../../../cultivar-desk--55f5--p15/evidence/stages.md) · [证据](../../../cultivar-desk--55f5--p15/evidence/probe.txt) · [证据](../../../cultivar-desk--55f5--p15/evidence/holdout.json) · [证据](../../../cultivar-desk--55f5--p15/evidence/review-replay.json) · [证据](../../../cultivar-desk--55f5--p15/evidence/test-v1.txt) · [示例](../../../cultivar-desk--55f5--p15/examples) · [证据](../../../cultivar-desk--55f5--p15/evidence) · [评审](reviews/P15-systemsqa.md)

项目记录 SHA-256 `e034bab8e5bb291e3aa5c18b3408ef4ae88c15c5b8263a5e7c64018b3cafa1d6`

## 工程与科研

### P01 · ClockScatter

状态 项目记录未标注　·　版本 项目记录未标注

A trace analyzer and reproducible study comparing estimator bias, finite-record variance and effective degrees of freedom across averaging times and noise models.

核心机制 Paired Monte Carlo and exact Gaussian covariance of overlapping and aligned Allan variance estimates

运行 ` python -B clockscatter.py analyze examples/frequency.csv --period 0.25 --m 1 2 8 `

[源码](../../../clock-scatter--55f5--p01) · [项目记录](../../../clock-scatter--55f5--p01/project.json) · [运行说明](../../../clock-scatter--55f5--p01/README.md) · [证据](../../../clock-scatter--55f5--p01/docs/protocol.md) · [证据](../../../clock-scatter--55f5--p01/docs/iterations.md) · [证据](../../../clock-scatter--55f5--p01/evidence/frozen/replicates.csv.gz) · [证据](../../../clock-scatter--55f5--p01/evidence/frozen/summary.csv) · [证据](../../../clock-scatter--55f5--p01/evidence/frozen/decisions.json) · [证据](../../../clock-scatter--55f5--p01/evidence/study.png) · [证据](../../../clock-scatter--55f5--p01/docs/errata.md) · [证据](../../../clock-scatter--55f5--p01/evidence/v2-replay.txt) · [证据](../../../clock-scatter--55f5--p01/docs/finite-gaussian.md) · [证据](../../../clock-scatter--55f5--p01/evidence/theory.csv) · [证据](../../../clock-scatter--55f5--p01/evidence/v3-verification.txt) · [示例](../../../clock-scatter--55f5--p01/examples) · [证据](../../../clock-scatter--55f5--p01/evidence) · [评审](reviews/P01-methods.md) · [评审](reviews/P01-replica.md) · [评审](reviews/P01-scholar.md)

项目记录 SHA-256 `b0198953cc54b69bc81fdde08aa11428132dc98a30353622f6791f0f8cda1119`

### P02 · TurnWitness

状态 awaiting-independent-retest　·　版本 V3

判断三个 binary64 平面点的精确转向，复现浮点抵消与溢出。

核心机制 带误差界的方向判定、带指数跨度证明的二次幂缩放、整数网格回退与独立有理数预言机

运行 ` python3 turnwitness.py 0 0 134217728 134217729 134217729 134217730 `

[源码](../../../turn-witness--55f5--p02) · [项目记录](../../../turn-witness--55f5--p02/project.json) · [运行说明](../../../turn-witness--55f5--p02/README.md) · [入口](../../../turn-witness--55f5--p02/turnwitness.py) · [证据](../../../turn-witness--55f5--p02/evidence/protocol.md) · [证据](../../../turn-witness--55f5--p02/evidence/v0.json) · [证据](../../../turn-witness--55f5--p02/evidence/v1-primary.json) · [证据](../../../turn-witness--55f5--p02/evidence/example.json) · [证据](../../../turn-witness--55f5--p02/STAGES.md) · [证据](../../../turn-witness--55f5--p02/evidence/v2-mixture.json) · [证据](../../../turn-witness--55f5--p02/evidence/v3-scaling.json) · [证据](../../../turn-witness--55f5--p02/evidence/scaling-plan.md) · [证据](../../../turn-witness--55f5--p02/evidence) · [评审](reviews/P02-methods.md) · [评审](reviews/P02-replica.md) · [评审](reviews/P02-scholar.md)

项目记录 SHA-256 `7773a4792608512198eec01ca07f5f050cf6a6316eaa71007ed1d3684707ea4b`

### P03 · DecayBench

状态 under\_review　·　版本 V3

从房间脉冲响应估计宽带 T20；用配对模拟检验尾噪补偿与原始反向积分。

核心机制 Schroeder energy regression versus tail-noise subtraction, intersection truncation and exponential residual integration

运行 ` python decay.py evidence/v1/example.wav `

[源码](../../../decay-bench--55f5--p03) · [项目记录](../../../decay-bench--55f5--p03/project.json) · [运行说明](../../../decay-bench--55f5--p03/README.md) · [证据](../../../decay-bench--55f5--p03/DESIGN.md) · [证据](../../../decay-bench--55f5--p03/STAGES.md) · [证据](../../../decay-bench--55f5--p03/evidence/v0.json) · [证据](../../../decay-bench--55f5--p03/evidence/v1/grid.csv) · [证据](../../../decay-bench--55f5--p03/evidence/v1/adverse.csv) · [证据](../../../decay-bench--55f5--p03/evidence/v1/summary.json) · [证据](../../../decay-bench--55f5--p03/evidence/v1/wav-result.json) · [证据](../../../decay-bench--55f5--p03/evidence/v1/tests.txt) · [证据](../../../decay-bench--55f5--p03/evidence/v2/before.txt) · [证据](../../../decay-bench--55f5--p03/evidence/v2/after.txt) · [证据](../../../decay-bench--55f5--p03/evidence/v2/reproduction.txt) · [证据](../../../decay-bench--55f5--p03/evidence/v3/shape-cases.csv) · [证据](../../../decay-bench--55f5--p03/evidence/v3/shape-summary.json) · [证据](../../../decay-bench--55f5--p03/evidence/v3/shape-profiles.png) · [证据](../../../decay-bench--55f5--p03/evidence/v3/measured-crops.json) · [证据](../../../decay-bench--55f5--p03/evidence/v3/tests.txt) · [证据](../../../decay-bench--55f5--p03/evidence/v3/reproduction.txt) · [证据](../../../decay-bench--55f5--p03/examples/ATTRIBUTION.md) · [示例](../../../decay-bench--55f5--p03/examples) · [证据](../../../decay-bench--55f5--p03/evidence) · [评审](reviews/P03-methods.md) · [评审](reviews/P03-replica.md) · [评审](reviews/P03-scholar.md)

项目记录 SHA-256 `dd98613d23d2214b07f90cd208dca31477f71eae847f3a41a939b77526bf50c1`

### P16 · Cam Folio

状态 项目记录未标注　·　版本 项目记录未标注

Design a centred translating roller cam, export physical-scale SVG and kinematic CSV, and reproduce a 36-case experiment on the mid-rise pressure-angle rule.

核心机制 Inverse kinematics of a piecewise driven disk cam with normal roller offsets, signed curvature and a paired pressure-peak approximation study

运行 ` python3 -B camfolio.py examples/index-wheel.json --out build/index-wheel `

[源码](../../../cam-folio--55f5--p16) · [项目记录](../../../cam-folio--55f5--p16/project.json) · [运行说明](../../../cam-folio--55f5--p16/README.md) · [证据](../../../cam-folio--55f5--p16/docs/protocol.md) · [证据](../../../cam-folio--55f5--p16/docs/iterations.md) · [证据](../../../cam-folio--55f5--p16/evidence/v0.json) · [证据](../../../cam-folio--55f5--p16/evidence/v1-tests.txt) · [证据](../../../cam-folio--55f5--p16/evidence/index-wheel-report.json) · [证据](../../../cam-folio--55f5--p16/evidence/short-stroke-report.json) · [证据](../../../cam-folio--55f5--p16/evidence/study/measurements.csv) · [证据](../../../cam-folio--55f5--p16/evidence/study/decisions.json) · [证据](../../../cam-folio--55f5--p16/evidence/study/pressure-study.png) · [示例](../../../cam-folio--55f5--p16/examples) · [证据](../../../cam-folio--55f5--p16/evidence) · [评审](reviews/P16-systemsqa.md)

项目记录 SHA-256 `820d93cc15c228a8b899a54b7728117b2ffe4f7fdc2333061c58f2654293949c`

## 基础系统

### P13 · Trace Lantern

状态 awaiting-independent-review　·　版本 V1

检查有限事件记录的时序约束，定位触发点和守卫断裂位置。

核心机制 共享子式反向求值，记录最早见证或阻断，按区间展开证明依赖

运行 ` python3 -B lantern.py 'G (request -> F ack)' examples/retry.json --proof `

[源码](../../../trace-lantern--55f5--p13) · [项目记录](../../../trace-lantern--55f5--p13/project.json) · [运行说明](../../../trace-lantern--55f5--p13/README.md) · [入口](../../../trace-lantern--55f5--p13/lantern.py) · [证据](../../../trace-lantern--55f5--p13/evidence/protocol.md) · [证据](../../../trace-lantern--55f5--p13/evidence/v0.json) · [证据](../../../trace-lantern--55f5--p13/evidence/v1.json) · [证据](../../../trace-lantern--55f5--p13/evidence/retry.txt) · [证据](../../../trace-lantern--55f5--p13/STAGES.md) · [示例](../../../trace-lantern--55f5--p13/examples) · [证据](../../../trace-lantern--55f5--p13/evidence) · [评审](reviews/P13-systemsqa.md)

项目记录 SHA-256 `740362b6aa6c8c8d9da9794cbcab1e9aeefea61f343f962aef854896c2f30436`

### P14 · UnitQuill

状态 candidate for independent retest　·　版本 V3

从一组物理方程反推未知变量的量纲、自由维度与有源码位置的矛盾证书。

核心机制 源码约束编译、带证书的有理数行消元、七个 SI 维度的同时求解

运行 ` python3 -B unitquill.py --constraints examples/rc.uq `

[源码](../../../unit-quill--55f5--p14) · [项目记录](../../../unit-quill--55f5--p14/project.json) · [运行说明](../../../unit-quill--55f5--p14/README.md) · [入口](../../../unit-quill--55f5--p14/unitquill.py) · [证据](../../../unit-quill--55f5--p14/STAGES.md) · [证据](../../../unit-quill--55f5--p14/evidence/v0-oracle.json) · [证据](../../../unit-quill--55f5--p14/evidence/v1-models.json) · [证据](../../../unit-quill--55f5--p14/test_unitquill.py) · [证据](../../../unit-quill--55f5--p14/oracle.py) · [证据](../../../unit-quill--55f5--p14/evidence/v3-suspension.json) · [示例](../../../unit-quill--55f5--p14/examples) · [证据](../../../unit-quill--55f5--p14/evidence) · [评审](reviews/P14-systemsqa.md)

项目记录 SHA-256 `8341b663e8c74f173643d980e242e341397d2c35a3d288dc464d9aee2a232c63`

## art

### P12 · Mirror Folio

状态 项目记录未标注　·　版本 项目记录未标注

选择多边形、发射角和种子，逐次积累反射轨迹，暂停并导出可重开的双色几何版画。

核心机制 Seeded point-ray bundles reflect on convex polygon edges and deposit contact-indexed line and ribbon impressions.

运行 ` python -m http.server 8012 --bind 127.0.0.1 `

[源码](../../../mirror-folio--55f5--p12) · [项目记录](../../../mirror-folio--55f5--p12/project.json) · [运行说明](../../../mirror-folio--55f5--p12/README.md) · [入口](../../../mirror-folio--55f5--p12/index.html) · [证据](../../../mirror-folio--55f5--p12/evidence/v0-model.json) · [证据](../../../mirror-folio--55f5--p12/evidence/v1-browser.json) · [证据](../../../mirror-folio--55f5--p12/evidence/desktop.png) · [证据](../../../mirror-folio--55f5--p12/evidence/mobile.png) · [证据](../../../mirror-folio--55f5--p12/stages.md) · [证据](../../../mirror-folio--55f5--p12/evidence) · [评审](reviews/P12-visualqa.md)

项目记录 SHA-256 `41a81d3458d2070d63b6280633db0633e823066c38565c9d4fdf6cde84a7448a`

## game

### P09 · Quarterfall

状态 项目记录未标注　·　版本 项目记录未标注

六乘六重力四连棋，每次落子后重力顺时针转向。可挑战电脑、查看终局与逐步回放。

核心机制 Fixed-grid rotating-gravity connect four with stable compaction after every drop

运行 ` python -m http.server 8000 `

[源码](../../../quarterfall--55f5--p09) · [项目记录](../../../quarterfall--55f5--p09/project.json) · [运行说明](../../../quarterfall--55f5--p09/README.md) · [入口](../../../quarterfall--55f5--p09/index.html) · [证据](../../../quarterfall--55f5--p09/docs/stages.md) · [证据](../../../quarterfall--55f5--p09/tests/spike.mjs) · [证据](../../../quarterfall--55f5--p09/evidence) · [截图](../../../quarterfall--55f5--p09/evidence/desktop.png) · [评审](reviews/P09-visualqa.md)

项目记录 SHA-256 `428c0b2dc6205cb82fb08004b3fd38788c9b0040e08584a69fd5242204f18dba`

## research

### P04 · SeatForge

状态 项目记录未标注　·　版本 项目记录未标注

在固定优先序与容量下比较两种分配机制的改报机会，以首轮优先人数计算 Boston 可达学校，并用全报告穷举复核。

核心机制 Paired unilateral adjacent-report audit of Boston immediate acceptance and student-proposing deferred acceptance

运行 ` python seatforge.py examples/crossing.json `

[源码](../../../seat-forge--55f5--p04) · [项目记录](../../../seat-forge--55f5--p04/project.json) · [运行说明](../../../seat-forge--55f5--p04/README.md) · [入口](../../../seat-forge--55f5--p04/seatforge.py) · [证据](../../../seat-forge--55f5--p04/evidence/witness.json) · [证据](../../../seat-forge--55f5--p04/evidence/summary.json) · [证据](../../../seat-forge--55f5--p04/evidence/panel.jsonl) · [证据](../../../seat-forge--55f5--p04/evidence/exhaustive.jsonl.gz) · [证据](../../../seat-forge--55f5--p04/docs/preregistration.md) · [证据](../../../seat-forge--55f5--p04/docs/stages.md) · [证据](../../../seat-forge--55f5--p04/evidence/missed-adjacent.json) · [证据](../../../seat-forge--55f5--p04/evidence/frontier-summary.json) · [证据](../../../seat-forge--55f5--p04/evidence/frontier-oracle.jsonl.gz) · [证据](../../../seat-forge--55f5--p04/evidence/frontier-panel.jsonl.gz) · [示例](../../../seat-forge--55f5--p04/examples) · [证据](../../../seat-forge--55f5--p04/evidence) · [评审](reviews/P04-methods.md) · [评审](reviews/P04-replica.md) · [评审](reviews/P04-scholar.md)

项目记录 SHA-256 `2387fde660bb77282a14a39b0c7fd76f52fcaddbd8013828548dfdf2c5eba3d3`

## tool

### P10 · KerfNest

状态 项目记录未标注　·　版本 项目记录未标注

从盒体内尺寸与实测板厚生成六块相配的指接板，预览排版和爆炸装配图，以毫米比例导出切割轮廓。

核心机制 Face-owned 3D shell partition with alternating edge segments, half-kerf contour offsets and dimensioned SVG sheet export

运行 ` python -m http.server 8000 --bind 127.0.0.1 `

[源码](../../../kerf-nest--55f5--p10) · [项目记录](../../../kerf-nest--55f5--p10/project.json) · [运行说明](../../../kerf-nest--55f5--p10/README.md) · [入口](../../../kerf-nest--55f5--p10/index.html) · [证据](../../../kerf-nest--55f5--p10/evidence/v0-plan.md) · [证据](../../../kerf-nest--55f5--p10/evidence/v0-solid.json) · [证据](../../../kerf-nest--55f5--p10/evidence/v1-browser.json) · [证据](../../../kerf-nest--55f5--p10/evidence/desktop.png) · [证据](../../../kerf-nest--55f5--p10/evidence/mobile.png) · [证据](../../../kerf-nest--55f5--p10/evidence/assembly.png) · [证据](../../../kerf-nest--55f5--p10/STAGES.md) · [证据](../../../kerf-nest--55f5--p10/evidence) · [评审](reviews/P10-visualqa.md)

项目记录 SHA-256 `09eb29ac255a172200a0afcb2e00300d2a004c0ad37836eaf797e473872b72e6`

[重建与核验方法](MAINTENANCE.md)
