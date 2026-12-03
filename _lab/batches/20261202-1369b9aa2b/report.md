# 20261202-1369b9aa2b · 批次研发记录

模式为 `create_batch`。本批独立写者为 `/root`，交付分支为 `main`。工作分支为 `batch/20261202-1369b9aa2b`。

## 登记与资料

- 读取根目录 v4.1，Git blob `dcbebc77acdb76aee25c3ddecd55c4c16fb619ad`。初始 main 为 `1ae619a2`，后续同步 `24a96d49`。项目路径没有单独适用的 AGENTS.md。
- 初查 1,183 条交付索引（1,120 项含 project.json，63 项历史 README）及当时 1,120 份当前槽位登记，后续重新检查远端新增题目。手铃换手、切糕分配、RDF 规范化、擦除解码分别命中在库或同期项目，候选在登记前更换。
- 初次登记因其他写者推进被正常拒绝，复查新记录后重新分配序号。P01–P13 的生效事务为 `de2e237985f0d53bd8785093b64390fe184a9532`，序号 1256–1268；P14–P16 的生效事务为 `b1598fd69b46627fd515f08ef9d96d306fc3c70c`，序号 1317–1319。已回读全部十六份，写者仅修改本批路径。
- [共同登记](https://github.com/juglanshutao-sudo/codex-random/tree/b1598fd69b46627fd515f08ef9d96d306fc3c70c/registry/20261202-1369b9aa2b) · [完整立项输入与参照](selection.json) · [备选比较](alternates.md) · [设计分支研究](design.md)
- Linux x86_64；Python 3.12.14、NumPy、SciPy、Pillow、Playwright、Chromium、Node、FFmpeg、Poppler、GCC 可用。生成素材、截图与实验在各项目下保存。
- 实际并发上限为本批主智能体加六个同时运行的子智能体。按非重叠项目和审查责任分波派单。

## 交付清单

16 项均完成 V0–V3 实质开发与独立验收。P01 在 V4 关闭强共模数值反例。P10 在 V3.1 澄清纸物证题名。P16 经两次制图反例复验推进到 V5。四个探索项目分别有三人独立终审，四个实用项目 P05–P08 均有外部工作流程或实际记录佐证需求。实际范围覆盖视觉与交互作品、游戏、实用软件、工程与科研、基础系统五类。各项目负责人、初始主张、相近项目差异、风险和参照在[立项记录](selection.json)中逐项列出。

首次整合时主分支有 1,199 项，提交 PR 后另一批又合入 16 项。最终从最新主分支的 1,215 条记录重建索引，逐项比对原有记录均保持一致。本批新增 16 项，交付时全库共 1,231 项。

第一次体验可从《暮鸟领航》开始，飞完外港后把第六拍换成高旗，比较两条路线。《没有低音手的三重奏》可直接下载整曲或边听边开谱。偏好研究的读者可选《双工序换组台》，对照原预测与穷举最优排程，看为什么方法没有达到预设目标。

|槽位、项目与源码|类别|机制与实际观察|展示|独立审查与源码冻结|
|---|---|---|---|---|
|P01 [三钟归因台](../../../clock-triad--1369b9aa2b--p01/)|工程与科研|用可控共同噪声检验由三对钟差反推单钟方差的条件。高共模反例的解析损失差为 200，修正后的模拟均值为 198.005。|[强共模结果](../../../clock-triad--1369b9aa2b--p01/evidence/common-reference-demo.txt)|[审查](reviews/P01/README.md) · [V4](https://github.com/juglanshutao-sudo/codex-random/commit/411a459a1b6251bd629b971077a41357e916fbd1)|
|P02 [秩选量测台](../../../rank-measure--1369b9aa2b--p02/)|工程与科研|在精测与预筛共用预算时比较秩选与随机抽样。UCI 鲍鱼 4,177 行中，整重对内脏重的排序较有力，对环数的收益较弱。|[鲍鱼结果](../../../rank-measure--1369b9aa2b--p02/evidence/v3/weight/summary.json)|[审查](reviews/P02/README.md) · [V3](https://github.com/juglanshutao-sudo/codex-random/commit/0e1d84c4b75ac14da3b8c00a57afcc1ec80c451f)|
|P03 [双工序换组台](../../../tandem-order--1369b9aa2b--p03/)|工程与科研|对双机带换组工序逐项计量构造和搜索成本。80 组精确最优解可复核，两项预登记预测遭反驳。|[示例输出](../../../tandem-order--1369b9aa2b--p03/examples/print-shop-report.json)|[审查](reviews/P03/README.md) · [V3](https://github.com/juglanshutao-sudo/codex-random/commit/1add42137da71c803f5e473e27c2d3de744ddeef)|
|P04 [基数余环台](../../../radix-orbit--1369b9aa2b--p04/)|工程与科研|以实际事件账本比较长除余数和乘法阶两种算法。混合查询流在成本权重 1615/123 精确平局。|[成本交点](../../../radix-orbit--1369b9aa2b--p04/evidence/v3-mixed.json)|[审查](reviews/P04/README.md) · [V3](https://github.com/juglanshutao-sudo/codex-random/commit/1add42137da71c803f5e473e27c2d3de744ddeef)|
|P05 [车床挂轮选配台 · Leadscrew Exchange](../../../leadscrew-exchange--1369b9aa2b--p05/)|实用软件|从实物挂轮库存推导可安装级序。13 TPI 样例中，指定的轴位与中心距只留下 60→30 × 40→65。|[示例输出](../../../leadscrew-exchange--1369b9aa2b--p05/evidence/v3-shaft.txt)|[审查](reviews/P05/README.md) · [V3](https://github.com/juglanshutao-sudo/codex-random/commit/0e1d84c4b75ac14da3b8c00a57afcc1ec80c451f)|
|P06 [胶片卷尺 · Archive Reel Ruler](../../../archive-reel-ruler--1369b9aa2b--p06/)|实用软件|按片包、卷芯与层厚估计片长；已计长样卷能校准层厚。删速度、删整卷或修改长度都会在对应的交接复核中检出。|[校准清单](../../../archive-reel-ruler--1369b9aa2b--p06/examples/linked-catalog.csv)|[审查](reviews/P06/README.md) · [V3](https://github.com/juglanshutao-sudo/codex-random/commit/0e1d84c4b75ac14da3b8c00a57afcc1ec80c451f)|
|P07 [目镜漂移标定簿 · Sidereal Crossing](../../../sidereal-crossing--1369b9aa2b--p07/)|实用软件|重算河鼓二两次公开计时，得到 1.750°、1.576°。情景分析给出过中心偏差对球面视场直径的影响。|[示例输出](../../../sidereal-crossing--1369b9aa2b--p07/evidence/v3/published-scenario.txt)|[审查](reviews/P07/README.md) · [V3](https://github.com/juglanshutao-sudo/codex-random/commit/865ca55ab1e48a0fa7687806b991797e805ce071)|
|P08 [斜裁包边制图台 · Bias Tube Studio](../../../bias-tube-studio--1369b9aa2b--p08/)|实用软件|追踪错位接缝形成的一条或多条包边，导出可再编辑方案和分张 1∶1 定位尺。PDF 针位可按毫米测量。|[两页定位尺](../../../bias-tube-studio--1369b9aa2b--p08/demo/satomi-ruler-a4.pdf)|[审查](reviews/P08/README.md) · [V3](https://github.com/juglanshutao-sudo/codex-random/commit/3d5590259f501038d16e6f41f2df85799ea92243)|
|P09 [暮鸟领航](../../../murmuration-desk--1369b9aa2b--p09/)|完整游戏|选择旗讯，在指定拍数和高度接鸟。外港全程随风归巢 7 只，只改第六拍即可归巢 8 只。|[实机画面](../../../murmuration-desk--1369b9aa2b--p09/evidence/v3-desktop.png)|[审查](reviews/P09/README.md) · [V3](https://github.com/juglanshutao-sudo/codex-random/commit/ae502e5867ef0e804e6a4e69b7d8e354a0c2e955)|
|P10 [最后一只抽屉](../../../the-last-drawer--1369b9aa2b--p10/)|完整游戏|交接三件家中旧物，让物证重返最后一扇门。四次选择得到 16 条路线，落款、回执和次晨结局可对照。|[电子收据](../../../the-last-drawer--1369b9aa2b--p10/evidence/v3/printed-receipt.pdf)|[审查](reviews/P10/README.md) · [V3.1](https://github.com/juglanshutao-sudo/codex-random/commit/01c6228a72136619c1502a15c82447d17dce016e)|
|P11 [没有低音手的三重奏 · The Absent Bass](../../../the-absent-bass--1369b9aa2b--p11/)|视觉与交互作品|用两类泛音声部演出一条省去基音的低音线。三章支持盲听、揭谱、基准音对照与听记导入导出。|[整曲 FLAC](../../../the-absent-bass--1369b9aa2b--p11/audio/the-absent-bass.flac)|[审查](reviews/P11/README.md) · [V3](https://github.com/juglanshutao-sudo/codex-random/commit/d9335de79c0dc3fc2c184828e23f6de2dc8e56ff)|
|P12 [缺席者的提词本](../../../promptbook-for-a-missing-chair--1369b9aa2b--p12/)|视觉与交互作品|三位演员分别持册，按末词交麦。开场桃核或碗在相同收播词下产生不同证言，另有单人排演桌。|[编辑角色册](../../../promptbook-for-a-missing-chair--1369b9aa2b--p12/books/editor.pdf)|[审查](reviews/P12/README.md) · [V3](https://github.com/juglanshutao-sudo/codex-random/commit/a90439cfa01c3a1fe59362bdae26a5b98d92d005)|
|P13 [校准转台 · Plumb Rotor](../../../plumb-rotor--1369b9aa2b--p13/)|基础系统|由带权方向求刚体转动，并逐标线排除重拟合。台架偏置光条的留出误差为 7.866778°。|[示例输出](../../../plumb-rotor--1369b9aa2b--p13/evidence/fixture-v3.txt)|[审查](reviews/P13/README.md) · [V3](https://github.com/juglanshutao-sudo/codex-random/commit/dbc6776253a55e85b79797ffb692234950388475)|
|P14 [短语分包台 · Phrase Packets](../../../phrase-packets--1369b9aa2b--p14/)|基础系统|用定长短语编号装入短消息，逐位查看码本开销。可选模型标记增加 9 字节，拦下用错码本的接收。|[示例输出](../../../phrase-packets--1369b9aa2b--p14/evidence/relay-bound-replay.json)|[审查](reviews/P14/README.md) · [V3](https://github.com/juglanshutao-sudo/codex-random/commit/dbc6776253a55e85b79797ffb692234950388475)|
|P15 [素数证词 · Prime Affidavit](../../../prime-affidavit--1369b9aa2b--p15/)|基础系统|构造和离线验算部分分解的 Pocklington 素数证词。96 位样例用八个节点完成证明，失败回执能定位预算不足的子节点。|[96 位证词](../../../prime-affidavit--1369b9aa2b--p15/examples/chain-proof.json)|[审查](reviews/P15/README.md) · [V3](https://github.com/juglanshutao-sudo/codex-random/commit/6c66251a693afb970103e7e1a3ff6773d21fb9e8)|
|P16 [曲线里程钉 · Cord Stations](../../../cord-stations--1369b9aa2b--p16/)|基础系统|在三次 Bézier 路径按弧长定位站点，输出有理数界、SVG 和可独立核对的回执。|[站点回执](../../../cord-stations--1369b9aa2b--p16/examples/hem.receipt.json)|[审查](reviews/P16/README.md) · [V5](https://github.com/juglanshutao-sudo/codex-random/commit/256564027bd391f16f289ebbbd5d1090dd32fb62)|

## 运行

克隆仓库后进入所选项目目录，按下表启动。所有 16 个入口均另从隔离 Git 归档运行过一次，[交付前复跑记录](release-check.json)列出命令、实际输出摘要、页面标题和 Chromium 版本。执行 [check-release.py](check-release.py) 可对给定冻结提交重跑该检查。网页版可在该目录执行 `python3 -m http.server 8765 --bind 127.0.0.1`，再访问 `http://127.0.0.1:8765/`。GitHub 的 HTML 文件页提供源码；在本地服务器中运行即可操作。音乐 FLAC、纸本 PDF、工单 CSV、SVG 与研究数据均可直接下载。

|槽位|项目内入口|依赖和更多例子|
|---|---|---|
|P01|`python -B run.py examples/bench.json`|[项目使用说明](../../../clock-triad--1369b9aa2b--p01/README.md)|
|P02|`python rank_measure.py examples/abalone_weight.json`|[项目使用说明](../../../rank-measure--1369b9aa2b--p02/README.md)|
|P03|`python3 tandem.py examples/print-shop.json`|[项目使用说明](../../../tandem-order--1369b9aa2b--p03/README.md)|
|P04|`python3 orbit.py examples/trace.json`|[项目使用说明](../../../radix-orbit--1369b9aa2b--p04/README.md)|
|P05|`python3 gears.py plan examples/shaft-window.json --mode compound`|[项目使用说明](../../../leadscrew-exchange--1369b9aa2b--p05/README.md)|
|P06|`python3 ruler.py examples/bench.csv`|[项目使用说明](../../../archive-reel-ruler--1369b9aa2b--p06/README.md)|
|P07|`python3 crossing.py examples/published.csv --center-bound-arcmin 5`|[项目使用说明](../../../sidereal-crossing--1369b9aa2b--p07/README.md)|
|P08|`python -m http.server 8000`|[项目使用说明](../../../bias-tube-studio--1369b9aa2b--p08/README.md)|
|P09|`在浏览器打开 index.html，或 python -m http.server 8000`|[项目使用说明](../../../murmuration-desk--1369b9aa2b--p09/README.md)|
|P10|`python -m http.server 8000`|[项目使用说明](../../../the-last-drawer--1369b9aa2b--p10/README.md)|
|P11|`python -m http.server 8000`|[项目使用说明](../../../the-absent-bass--1369b9aa2b--p11/README.md)|
|P12|`python -m http.server 8000 --bind 127.0.0.1`|[项目使用说明](../../../promptbook-for-a-missing-chair--1369b9aa2b--p12/README.md)|
|P13|`python -B rotor.py examples/fixture.json --leave-one-out`|[项目使用说明](../../../plumb-rotor--1369b9aa2b--p13/README.md)|
|P14|`python3 -B packets.py replay --bound examples/relay-model.json examples/relay-window.bound.pp`|[项目使用说明](../../../phrase-packets--1369b9aa2b--p14/README.md)|
|P15|`python3 verify.py 998244353 examples/998244353.json`|[项目使用说明](../../../prime-affidavit--1369b9aa2b--p15/README.md)|
|P16|`python cord.py examples/hem.json`|[项目使用说明](../../../cord-stations--1369b9aa2b--p16/README.md)|
 
## 远端交付回执

[PR #22](https://github.com/juglanshutao-sudo/codex-random/pull/22) 将全部源码、成果、审查和统一索引合入 [main 的交付提交](https://github.com/juglanshutao-sudo/codex-random/commit/179fc3fe23e8b366ee55749d0844bdb32049ad7b)。使用全新 Git 裸克隆从 GitHub 回读该提交，逐一比对 16 个项目目录和 16 个评审目录的 Git 树对象，检查各项目 README、展示文件和终审入口，同时核对批次目录及统一索引。

16 个槽位均已在[共同登记提交](https://github.com/juglanshutao-sudo/codex-random/tree/5eec4e05b2f3591c25ed19413e9871ba39f35610/registry/20261202-1369b9aa2b)回读为 `delivered`，保留起初的登记顺位和负责人。每份登记同时记录接受复验的代码提交、最终项目树和主分支交付提交。[远端对象核对清单](remote-verification.json)

## 证据与适用范围

- 项目负责人分别为 `/root/p01` 至 `/root/p16`。候选与设计分支研究、实现和独立审查按可用并发分波执行。四项研究的 V1 初审职责由 `/root/literature`、`/root/method`、`/root/replicate` 分担，终审职责由 `/root/literature`、`/root/finalmethod`、`/root/finalreplica` 分担。批次主智能体独立重做多项普通项目的实际用户流程，未参与它们的产品实现；其他终审身份记录在相应审查页。
- P02 以 UCI 实测资料框做有放回抽样，预筛成本为假设；环数收益较弱，独立追加的 20,000 次模拟区间包含 1。P03 两项登记预测被反驳；研究回答、原始数据和负结果均保留。P04 的阈值依查询流与成本定义而定，未外推为通用运行时间。
- P05 的轴位工单未上真实车床试切。P06 的层厚校准采用模拟计长，而盘片容量例来自已发表资料。P07 使用公开实测时长，偏心量为情景假设。P08 的定位尺验至 PDF 物理坐标，未通过实际打印机与裁缝工位验证。
- 网页实际运行于 Chromium。P11 验证了真实播放、混音和听记，尚无真人听感实验。P12 已用 PDF、数字排练及多条三册路线复验，未安排真人桌读或实体双面套印。
- P13 的标线与转台样本为合成台架。P14 的短模型摘要用于意外错配检测。P15 在资源不足时返回未定。P16 的保证针对输入有理数曲线和保存的边界，SVG 是辅助制图。V3 终审揭出的极小水平线视觉坍缩按实际 SVG 坐标另行复验。
- 复验入口均链接到实际冻结代码、实现者的逐阶段证据和独立报告。重跑项目可按上述命令；重做审查可从每项独立报告列出的输入、命令及依赖开始。
