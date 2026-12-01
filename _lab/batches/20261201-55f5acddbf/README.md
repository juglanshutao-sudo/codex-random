# 批次 20261201-55f5acddbf

已收录 8 / 16 份项目记录。各项目的状态、版本和运行方式来自其元数据。

[立项比较与候选池](discovery.md)

## 游戏

### P09 · Quarterfall

状态 核心实验已验证，界面开发中　·　版本 V0

已验证四个方向稳定堆落及两步棋子的身份追踪。

核心机制 Fixed-grid rotating-gravity connect four with stable compaction after every drop

运行 ` node tests/spike.mjs `

[源码](../../../quarterfall--55f5--p09) · [项目记录](../../../quarterfall--55f5--p09/project.json) · [入口](../../../quarterfall--55f5--p09/tests/spike.mjs) · [证据](../../../quarterfall--55f5--p09/docs/stages.md)

项目记录 SHA-256 `b735d16e46e025bfab225cc1a33b87914ec67250b651635dfbcc332e308eef7d`

## 实用独立软件

### P05 · LogStride

状态 V1 ready for independent review　·　版本 V1

资料馆可将一份 LAS 测井文件变成分曲线缺测区间表、深度异常清单及带源文件指纹的工单。

核心机制 恢复折行记录并追踪测量值的物理行号，将声明空值与采样步差分开核查。

运行 ` python3 -B logstride.py examples/intake.las `

[源码](../../../log-stride--55f5--p05) · [项目记录](../../../log-stride--55f5--p05/project.json) · [运行说明](../../../log-stride--55f5--p05/README.md) · [入口](../../../log-stride--55f5--p05/logstride.py) · [证据](../../../log-stride--55f5--p05/evidence/V0.md) · [证据](../../../log-stride--55f5--p05/evidence/V1.md) · [证据](../../../log-stride--55f5--p05/evidence/V1-oracle.jsonl) · [示例](../../../log-stride--55f5--p05/examples) · [证据](../../../log-stride--55f5--p05/evidence)

项目记录 SHA-256 `fdcca1b0391a56511093e39399b288515bf2503bab6e1d5630883c4c269708f9`

### P06 · MeterWalk

状态 V1 已验证，待审查修订　·　版本 V1

乐谱编辑者按小节与声部定位越线、缺时及稀疏进入，查看对应 XML 子元素与分数拍位。

核心机制 Exact rational reconstruction of a MusicXML part cursor and per-voice interval union

运行 ` python3 meterwalk.py fixtures/volkslied.mxl --part P2 --measure 2 --timeline `

[源码](../../../meter-walk--55f5--p06) · [项目记录](../../../meter-walk--55f5--p06/project.json) · [运行说明](../../../meter-walk--55f5--p06/README.md) · [入口](../../../meter-walk--55f5--p06/meterwalk.py) · [证据](../../../meter-walk--55f5--p06/evidence/stages.md) · [证据](../../../meter-walk--55f5--p06/evidence/v0.py) · [证据](../../../meter-walk--55f5--p06/test_meterwalk.py) · [证据](../../../meter-walk--55f5--p06/evidence)

项目记录 SHA-256 `5d071ef72513e6a83aca421370b4935c3b7041a25370139b9852f83d05f38dbd`

### P07 · AscenderScope

状态 项目记录未标注　·　版本 项目记录未标注

定位静态字体越过 Win、Typo 与 hhea 窗口的字形、码点与上下越界量。

核心机制 Curve extrema of decomposed OpenType outlines versus three metric windows and a signed interline clearance witness.

运行 ` python ascenderscope.py examples/adversary.ttf `

[源码](../../../ascender-scope--55f5--p07) · [项目记录](../../../ascender-scope--55f5--p07/project.json) · [运行说明](../../../ascender-scope--55f5--p07/README.md) · [入口](../../../ascender-scope--55f5--p07/ascenderscope.py) · [证据](../../../ascender-scope--55f5--p07/evidence/stages.md) · [证据](../../../ascender-scope--55f5--p07/evidence/adversary.txt) · [证据](../../../ascender-scope--55f5--p07/evidence/dejavu.txt) · [证据](../../../ascender-scope--55f5--p07/evidence/tests.txt) · [示例](../../../ascender-scope--55f5--p07/examples) · [证据](../../../ascender-scope--55f5--p07/evidence)

项目记录 SHA-256 `b7b96d5e3e3156fd7796507a8630f00cee4bfeb3ba5c8d79e7237a0149e33324`

## 工程与科研

### P01 · ClockScatter

状态 V1 已验证，待审查修订　·　版本 V1

An indexed fractional-frequency CSV analyzer and preregistered Monte Carlo experiment measuring estimator bias and across-trace variance.

核心机制 Paired finite-trace comparison of overlapping and conventional aligned Allan variance estimates

运行 ` python -B clockscatter.py analyze examples/frequency.csv --period 0.25 --m 1 2 8 `

[源码](../../../clock-scatter--55f5--p01) · [项目记录](../../../clock-scatter--55f5--p01/project.json) · [运行说明](../../../clock-scatter--55f5--p01/README.md) · [证据](../../../clock-scatter--55f5--p01/docs/protocol.md) · [证据](../../../clock-scatter--55f5--p01/docs/iterations.md) · [证据](../../../clock-scatter--55f5--p01/evidence/frozen/replicates.csv.gz) · [证据](../../../clock-scatter--55f5--p01/evidence/frozen/summary.csv) · [证据](../../../clock-scatter--55f5--p01/evidence/frozen/decisions.json) · [证据](../../../clock-scatter--55f5--p01/evidence/study.png) · [示例](../../../clock-scatter--55f5--p01/examples) · [证据](../../../clock-scatter--55f5--p01/evidence) · [评审](reviews/P01-methods.md) · [评审](reviews/P01-replica.md) · [评审](reviews/P01-scholar.md)

项目记录 SHA-256 `352df980b4582a411c9f3d657fc476e9acd791e611082a01e5ddc952033792e1`

### P02 · TurnWitness

状态 awaiting-independent-review　·　版本 V1

判断三个 binary64 平面点的精确转向，复现浮点抵消与溢出。

核心机制 带范围防护的误差过滤器、整数网格回退和独立有理数鞋带公式

运行 ` python3 turnwitness.py 0 0 134217728 134217729 134217729 134217730 `

[源码](../../../turn-witness--55f5--p02) · [项目记录](../../../turn-witness--55f5--p02/project.json) · [运行说明](../../../turn-witness--55f5--p02/README.md) · [入口](../../../turn-witness--55f5--p02/turnwitness.py) · [证据](../../../turn-witness--55f5--p02/evidence/protocol.md) · [证据](../../../turn-witness--55f5--p02/evidence/v0.json) · [证据](../../../turn-witness--55f5--p02/evidence/v1-primary.json) · [证据](../../../turn-witness--55f5--p02/evidence/example.json) · [证据](../../../turn-witness--55f5--p02/STAGES.md) · [证据](../../../turn-witness--55f5--p02/evidence) · [评审](reviews/P02-methods.md) · [评审](reviews/P02-replica.md) · [评审](reviews/P02-scholar.md)

项目记录 SHA-256 `8957543290fa4bc0d966e9eb51c686d2768e70a45b2736f0bebc4c6fcf738760`

### P03 · DecayBench

状态 under\_review　·　版本 V1

从房间脉冲响应估计宽带 T20；用配对模拟检验尾噪补偿与原始反向积分。

核心机制 Schroeder energy regression versus tail-noise subtraction, intersection truncation and exponential residual integration

运行 ` python decay.py evidence/v1/example.wav `

[源码](../../../decay-bench--55f5--p03) · [项目记录](../../../decay-bench--55f5--p03/project.json) · [运行说明](../../../decay-bench--55f5--p03/README.md) · [证据](../../../decay-bench--55f5--p03/DESIGN.md) · [证据](../../../decay-bench--55f5--p03/STAGES.md) · [证据](../../../decay-bench--55f5--p03/evidence/v0.json) · [证据](../../../decay-bench--55f5--p03/evidence/v1/grid.csv) · [证据](../../../decay-bench--55f5--p03/evidence/v1/adverse.csv) · [证据](../../../decay-bench--55f5--p03/evidence/v1/summary.json) · [证据](../../../decay-bench--55f5--p03/evidence/v1/wav-result.json) · [证据](../../../decay-bench--55f5--p03/evidence/v1/tests.txt) · [证据](../../../decay-bench--55f5--p03/evidence) · [评审](reviews/P03-methods.md) · [评审](reviews/P03-replica.md) · [评审](reviews/P03-scholar.md)

项目记录 SHA-256 `2295d300e6e6500aa7c9ac592c7385943636f7240d6d511fa2104e62d314c5a9`

### P04 · SeatForge

状态 V1 已验证，待审查修订　·　版本 V1

在固定优先序和学位容量下测量相邻志愿改报机会，复核真实名次、阻挡对及有限市场中的提议方最优性。

核心机制 Paired unilateral adjacent-report audit of Boston immediate acceptance and student-proposing deferred acceptance

运行 ` python seatforge.py examples/crossing.json `

[源码](../../../seat-forge--55f5--p04) · [项目记录](../../../seat-forge--55f5--p04/project.json) · [运行说明](../../../seat-forge--55f5--p04/README.md) · [入口](../../../seat-forge--55f5--p04/seatforge.py) · [证据](../../../seat-forge--55f5--p04/evidence/witness.json) · [证据](../../../seat-forge--55f5--p04/evidence/summary.json) · [证据](../../../seat-forge--55f5--p04/evidence/panel.jsonl) · [证据](../../../seat-forge--55f5--p04/evidence/exhaustive.jsonl.gz) · [证据](../../../seat-forge--55f5--p04/docs/preregistration.md) · [证据](../../../seat-forge--55f5--p04/docs/stages.md) · [示例](../../../seat-forge--55f5--p04/examples) · [证据](../../../seat-forge--55f5--p04/evidence) · [评审](reviews/P04-methods.md) · [评审](reviews/P04-replica.md) · [评审](reviews/P04-scholar.md)

项目记录 SHA-256 `e45363940ef0aa18e6efa55ff26adfea4c1e253f383ce36811975f44f839096a`

## 尚无项目记录的槽位

P08、P10、P11、P12、P13、P14、P15、P16

[重建与核验方法](MAINTENANCE.md)
