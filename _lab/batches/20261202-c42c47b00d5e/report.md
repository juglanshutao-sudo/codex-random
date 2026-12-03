# 20261202-c42c47b00d5e · 16 项作品与实验

本批的 16 项作品均完成独立复验。其中 4 项为探索研究，每项由 3 位独立评审检查问题与已有工作、方法与实现、复现与反例。其余 12 项各有 1 位独立评审。按项目计数共 24 份初审和 24 份包含最终结论的复验报告。所有项目均比较了至少 3 个参照。

第一次体验可从 P10 开始，在手机上翻面穿针，再用纸卡记录恢复同一岔路。想直接检查真实数据，可打开 P05 的方解石逐峰清单。想复核一项研究，P04 的两组近重根反例给出了输入、实测偏转角、上界和高精度参照。

[交互展厅](index.html) · [桌面截图](gallery-desktop.png) · [手机截图](gallery-mobile.png) · [登记与复核过程](start.md) · [候选与参照](discovery.json) · [共享登记回读](registration.json) · [远端交付回执](https://github.com/juglanshutao-sudo/codex-random/blob/lab/coordination/registry/20261202-c42c47b00d5e/delivery.json)

## 运行

在仓库根目录或批次体验包解压后的根目录执行：

```sh
python3 -m http.server 3000 --bind 127.0.0.1
```

在浏览器打开 `http://127.0.0.1:3000/_lab/batches/20261202-c42c47b00d5e/index.html`。展厅可按类别与用途筛选。网页作品可直接操作。PDF、PNG、SVG 和文本可单独打开。要运行 CLI 或重做研究，请先按该项目 README 安装依赖，再从项目目录执行表内命令。

## 作品与证据

| 项目 | 可以做什么 | 体验与证据 | 如何运行 | 复验 |
|---|---|---|---|---|
| P01 · [弦模色散尺](../../../string-dispersion--c42c47--p01/README.md)<br>F · V5 | 选网格与容许偏差，比较有限元弦频率、解析解以及不规则网格上的误差。 | [体验](../../../string-dispersion--c42c47--p01/evidence/boundaries/boundary.png) · [单位与高频的 9 次观测](../../../string-dispersion--c42c47--p01/evidence/high-frequencies.csv) | <code>OPENBLAS_NUM_THREADS=1 python lab.py audit --out run-boundaries</code> | [3 位评审](../../../string-dispersion--c42c47--p01/reviews/acceptance.md) · [被验提交](https://github.com/juglanshutao-sudo/codex-random/commit/04bd91d5347b35537fcce5f34379d6a4b52f389b) |
| P02 · [相干阈线](../../../overlap-coherence--c42c47--p02/README.md)<br>F · V5 | 比较三种相干显著性阈值，用独立空白及共享成分记录核验误报率和检出率。 | [体验](../../../overlap-coherence--c42c47--p02/results/heldout/heldout.png) · [独立留出的误报和检出计数](../../../overlap-coherence--c42c47--p02/results/heldout/heldout.csv) | <code>python -B coherence_lab.py measure examples/pair.csv --fs 128</code> | [3 位评审](../../../overlap-coherence--c42c47--p02/reviews/acceptance.md) · [被验提交](https://github.com/juglanshutao-sudo/codex-random/commit/04bd91d5347b35537fcce5f34379d6a4b52f389b) |
| P03 · [摘句留印](../../../window-fingerprints--c42c47--p03/README.md)<br>G · V3 | 在两段文字中定位相同片段，实测稀疏指纹的长度保证、碰撞与平局代价。 | [体验](../../../window-fingerprints--c42c47--p03/DEMO.md) · [选窗位宽、重复和散列键对照](../../../window-fingerprints--c42c47--p03/DEMO.md) | <code>python ledger.py examples/left.txt examples/right.txt --passage examples/passage.txt --at 3 6 --take 7</code> | [3 位评审](../../../window-fingerprints--c42c47--p03/reviews/acceptance.md) · [被验提交](https://github.com/juglanshutao-sudo/codex-random/commit/6ab0998ce5c49115db50f317101864754b18dbaf) |
| P04 · [近重根的方向](../../../cluster-subspace--c42c47--p04/README.md)<br>F · V4 | 扰动一个近重根矩阵，分别测量单条特征方向和整个子空间可以偏转多少。 | [体验](../../../cluster-subspace--c42c47--p04/results/v4/figure.png) · [原始浮点输入的证书推导](../../../cluster-subspace--c42c47--p04/CERTIFICATION.md) | <code>python experiment.py case examples/mixed.json</code> | [3 位评审](../../../cluster-subspace--c42c47--p04/reviews/acceptance.md) · [被验提交](https://github.com/juglanshutao-sudo/codex-random/commit/015b7702cc80a990a088e11b5c7aac467adf7a88) |
| P05 · [粉晶对峰台](../../../powder-witness--c42c47--p05/README.md)<br>C · V4 | 把实测衍射峰和候选晶体逐峰对账，查看改动容差或零偏后哪些配对会改变。 | [体验](../../../powder-witness--c42c47--p05/review-demo/overlay.png) · [真实方解石的逐峰清单](../../../powder-witness--c42c47--p05/review-demo/sensitivity.md) | <code>python powder.py examples/review.json my-result</code> | [1 位评审](../../../powder-witness--c42c47--p05/reviews/acceptance.md) · [被验提交](https://github.com/juglanshutao-sudo/codex-random/commit/bb0d7a4d73be3aba12641b80bc4885b12d94c127) |
| P06 · [遮挡帧修复台](../../../marker-occlusion--c42c47--p06/README.md)<br>C · V3 | 用可见标记重建被遮挡的轨迹，按缺口审阅左右两侧的证据，再导出选中的帧。 | [体验](../../../marker-occlusion--c42c47--p06/demo/v3-selected/review.png) · [遮挡、两侧证据与选定的写入帧](../../../marker-occlusion--c42c47--p06/demo/v3-selected/review.png) | <code>python repair.py samples/masked.c3d --list</code> | [1 位评审](../../../marker-occlusion--c42c47--p06/reviews/acceptance.md) · [被验提交](https://github.com/juglanshutao-sudo/codex-random/commit/0043af85006c16ee2449543a41aafcaed6d1c603) |
| P07 · [路标说明卡排版台](../../../flag-description-desk--c42c47--p07/README.md)<br>D · V3 | 把路线和共用检查点编成方向赛说明卡，修改一处点位即可重排各路线的符号卡和文字卡。 | [体验](../../../flag-description-desk--c42c47--p07/index.html) · [路线草稿的印前检查](../../../flag-description-desk--c42c47--p07/evidence/draft-check.png) | <code>python3 tools/serve.py</code> | [1 位评审](../../../flag-description-desk--c42c47--p07/reviews/acceptance.md) · [被验提交](https://github.com/juglanshutao-sudo/codex-random/commit/0043af85006c16ee2449543a41aafcaed6d1c603) |
| P08 · [条板正反面工单](../../../stripboard-flipbook--c42c47--p08/README.md)<br>D · V3 | 在条板正反面设计断铜、跳线与元件，用逐孔通路定位故障并生成双面施工单。 | [体验](../../../stripboard-flipbook--c42c47--p08/index.html) · [三项故障的逐孔施工工单](../../../stripboard-flipbook--c42c47--p08/evidence/v3/three-faults/workorder.pdf) | <code>打开 index.html，或运行 python3 -m http.server 0 --bind 127.0.0.1</code> | [1 位评审](../../../stripboard-flipbook--c42c47--p08/reviews/acceptance.md) · [被验提交](https://github.com/juglanshutao-sudo/codex-random/commit/0043af85006c16ee2449543a41aafcaed6d1c603) |
| P09 · [对折以后，夜蛾醒了](../../../folded-night-moths--c42c47--p09/README.md)<br>A · V3 | 在纸页上落墨、对折和转印，翻阅六种原创夜蛾，再输出可双面装订的小志。 | [体验](../../../folded-night-moths--c42c47--p09/index.html) · [含读者手记的 A5 小志](../../../folded-night-moths--c42c47--p09/evidence/v3/personal-a5.pdf) | <code>python3 -m http.server 0 --bind 127.0.0.1</code> | [1 位评审](../../../folded-night-moths--c42c47--p09/reviews/acceptance.md) · [被验提交](https://github.com/juglanshutao-sudo/codex-random/commit/b327feec1c15935f992aee2ddd7fd1abb0c87bc5) |
| P10 · [一线两面 · 燕归](../../../swallow-stitch-card--c42c47--p10/README.md)<br>B · V3 | 沿卡片正反两面交替穿针，把燕子图案缝完整。可在屏幕解谜，也可打印题卡。 | [体验](../../../swallow-stitch-card--c42c47--p10/index.html) · [触屏、纸码与岔路恢复](../../../swallow-stitch-card--c42c47--p10/evidence/v3/final/revisions.json) | <code>python tools/open.py</code> | [1 位评审](../../../swallow-stitch-card--c42c47--p10/reviews/acceptance.md) · [被验提交](https://github.com/juglanshutao-sudo/codex-random/commit/b327feec1c15935f992aee2ddd7fd1abb0c87bc5) |
| P11 · [一杯到站](../../../cup-to-platform--c42c47--p11/README.md)<br>B · V4 | 用逐拍加减速车谱把水送到桌边，比较同一停车点下水面平稳与洒出的两种结果。 | [体验](../../../cup-to-platform--c42c47--p11/index.html) · [3.71 秒两趟水面的对读](../../../cup-to-platform--c42c47--p11/evidence/v3/comparison.png) | <code>python3 -m http.server 8111 --bind 127.0.0.1</code> | [1 位评审](../../../cup-to-platform--c42c47--p11/reviews/acceptance.md) · [被验提交](https://github.com/juglanshutao-sudo/codex-random/commit/a8fadd076109341de13703990d6236a0c2eb3636) |
| P12 · [凸线图净距尺](../../../tactile-clearance-proof--c42c47--p12/README.md)<br>D · V3 | 检查触图中点符号和线之间的实际毫米距离，在报告和矢量图上定位需要调整的几何对。 | [体验](../../../tactile-clearance-proof--c42c47--p12/examples/comparison/index.html) · [四组净距前后对照](../../../tactile-clearance-proof--c42c47--p12/examples/comparison/index.html) | <code>python compare.py examples/before.svg examples/after.svg new-comparison</code> | [1 位评审](../../../tactile-clearance-proof--c42c47--p12/reviews/acceptance.md) · [被验提交](https://github.com/juglanshutao-sudo/codex-random/commit/b327feec1c15935f992aee2ddd7fd1abb0c87bc5) |
| P13 · [墙角那一格 · Corner Sight](../../../corner-sight--c42c47--p13/README.md)<br>G · V3 | 给方格关卡指定射线和擦角规则，沿事件回放解释首个挡墙及预期是否成立。 | [体验](../../../corner-sight--c42c47--p13/examples/corner-difference.svg) · [两种规则改变的六个格子](../../../corner-sight--c42c47--p13/examples/corner-difference.png) | <code>python3 sight.py run examples/gallery.json</code> | [1 位评审](../../../corner-sight--c42c47--p13/reviews/acceptance.md) · [被验提交](https://github.com/juglanshutao-sudo/codex-random/commit/1faa0bdfa05c0ae3716a6c4d58d0a1feda1686da) |
| P14 · [折在哪里 · Doc Layout](../../../doc-layout--c42c47--p14/README.md)<br>G · V3 | 逐列改变文档可用宽度，追溯是哪一个词或组外后缀让一组文字折行。 | [体验](../../../doc-layout--c42c47--p14/examples/field-guide.txt) · [宽度切换两侧的拒绝与接受](../../../doc-layout--c42c47--p14/examples/width-transition.png) | <code>python3 doclayout.py examples/closing-suffix.json -w 1..8 -f table</code> | [1 位评审](../../../doc-layout--c42c47--p14/reviews/acceptance.md) · [被验提交](https://github.com/juglanshutao-sudo/codex-random/commit/1faa0bdfa05c0ae3716a6c4d58d0a1feda1686da) |
| P15 · [准备之后 · Prepared Room](../../../prepared-room--c42c47--p15/README.md)<br>G · V3 | 让事务协调者或参与者宕机，用持久日志和逐步回放观察两阶段提交怎样阻塞和恢复。 | [体验](../../../prepared-room--c42c47--p15/DEMO.md) · [6,197 种状态的可达性结果](../../../prepared-room--c42c47--p15/evidence/v3/reachability.json) | <code>python3 -B reachability.py</code> | [1 位评审](../../../prepared-room--c42c47--p15/reviews/acceptance.md) · [被验提交](https://github.com/juglanshutao-sudo/codex-random/commit/8009a7e4b277e906a2d5e61df2b5940a9a56a462) |
| P16 · [左右棋值册 · Partizan Desk](../../../partizan-desk--c42c47--p16/README.md)<br>G · V3 | 比较、相加和化简短有偏游戏，用可以独立核对的局面树判断棋值和先后手结果。 | [体验](../../../partizan-desk--c42c47--p16/examples/ruling.txt) · [可核对的区分上下文](../../../partizan-desk--c42c47--p16/examples/ruling.txt) | <code>python3 -B demo.py</code> | [1 位评审](../../../partizan-desk--c42c47--p16/reviews/acceptance.md) · [被验提交](https://github.com/juglanshutao-sudo/codex-random/commit/1faa0bdfa05c0ae3716a6c4d58d0a1feda1686da) |

## 选题、开发和复验

批次采用 create_batch，由本会话的主智能体独立负责。每项有自己的项目负责人。公共登记、目录和索引由批次负责人串行写入，并发上限为主智能体加 6 个子智能体。其他专项任务负责近邻与参照调研、界面与印样观察、公共展示和交付核验。各评审在与作者分开的任务中实际运行或检查指定版本，报告含身份、提交、输入及结果。

V0 先用最小实验验证关键机制。16 个 V1 同时可在同一冻结提交查阅。V2 按独立初审修正反例。V3 深化参照对照并保留完整复验材料。后续终验又发现数值尺度、丢弃尾样本、导出标识和异步检查的问题，P01、P02 推进至 V5。P04、P05、P11 推进至 V4。各版本的正反结论均保留。[V1 基线](v1-baselines.md) · [真实样本复核](practical-checks.md)

四项探索分别改变有限元质量离散、频谱分段与零模型、文档指纹选择规则、以及特征根间距和共同平移。各项目保留了不符合初始直觉的边界、原始数据和可重算的定量对照。

需求配额按五项有公开工作流程或规范的作品计数。P05 对应衍射实验的候选相逐峰核对，P06 对应光学动捕的遮挡填补与审阅，P07 对应定向赛的路线制卡与赛前检查，P08 对应条板施工从元件面翻到铜箔面的实际定位，P12 对应触图制版的间距预检和人工校样。原始来源、使用场景与产品取舍列在各自的 brief.json、README 和来源说明中。

## 验证范围

P05 实跑公开样品，P06 使用两次实测 C3D 记录。实验项目分别注明了合成输入、固定种子与有效范围。印刷品核对电子印样、正反几何和 PDF 内容。纸张吸墨、穿针手感、触读、具体打印机套准，以及条板焊接后的通断仍需实物验证。P11 的玩法通过桌面和触屏操作验证，首次玩家的学习效果尚无独立真人样本。P15 研究有限状态协议，P16 的穷举覆盖声明的生日、状态预算与递归范围。

使用 `python3 _lab/catalog/build.py --check` 核查全仓派生索引。在干净且已获取远端的 Git 检出中，向批次目录的 `check_release.py` 传入 `--ref origin/main`，可逐个比对本批文件、Git blob 和执行权限。远端提交与实际文件数记录在共享登记的交付回执中。
