# 批次 20261201-c1d9afb7 · 16 项交付

本批共有 16 名项目负责人，16 项成品，覆盖说明书全部七类。5 项按探索研发审查，7 项有公开工作流程、数据或教材支撑实际需求。所有项目经独立操作或复现实验。以下表格从作品入口连接到可读的成品、复现说明和审查记录。

## 先体验这三项

- **和声渡口 P09** 适合从浏览器开始。选一张和弦票，先听低音如何移动，再检查一个声部为何可以原地保持。
- **节奏裁谱 P11** 可以先打开成谱 PDF、试听 Ogg，再编辑一小节并导出对应的 MIDI、左右分轨 WAV 和裁切卡。
- **饱和之后 P03** 适合想看反例的人。观察图显示，同一控制设置只改变不可达目标的持续时间，积分策略带来的好处会翻转。

## 作品与验收

| 槽位 | 源码及用法 | 类别 | 核心体验 | 关键证据 | 状态与入口 |
|---|---|---|---|---|---|
| P01 | [薄膜余纹 · Fringe Wash](../../../fringe-wash--c1d9afb7--p01/) | 工程科研 | 在连续带宽下核对理想透明薄膜的反射谱。 | 厚膜的固定采样可跨整周期而漏检条纹；加入连续相位平均参考和输入保护。7 个留出条件的最大误差 1.87×10⁻⁹。 | [已完成 · 复验](../../../fringe-wash--c1d9afb7--p01/REVIEW.md) · [成品](../../../fringe-wash--c1d9afb7--p01/evidence/fringes.png) |
| P02 | [排队的代价 · Queue Orbit](../../../queue-orbit--c1d9afb7--p02/) | 工程科研 | 在同一到达轨迹重放 FIFO、严格优先和等待老化。 | 修正轨迹数值往返摘要。128 条留出轨迹产生 1,792 次调度；服务时长不一时总等待差可改变符号。 | [已完成 · 复验](../../../queue-orbit--c1d9afb7--p02/REVIEW.md) · [成品](../../../queue-orbit--c1d9afb7--p02/evidence/example/dispatch.csv) |
| P03 | [饱和之后 · Steady Slew](../../../steady-slew--c1d9afb7--p03/) | 工程科研 | 测量受限加热器在不可达设定值解除后的恢复。 | 新增可选跟踪时间和 2,016 个配对试验。跟踪时间 15 秒时，由保持 30 秒延至 60 秒，32 项条件的结果全部反向。 | [已完成 · 复验](../../../steady-slew--c1d9afb7--p03/REVIEW.md) · [成品](../../../steady-slew--c1d9afb7--p03/evidence/sensitivity/map.png) |
| P04 | [编辑走廊 · Edit Corridor](../../../edit-corridor--c1d9afb7--p04/) | 基础系统 | 用精确阈值查询定位两段文本的编辑距离。 | 刻画固定带退化为全格计算的边界。全部字符不同的 1,024 对 1,024、阈值 4 样例早停只递推 35 格，原带状法需 9,196 格。 | [已完成 · 复验](../../../edit-corridor--c1d9afb7--p04/REVIEW.md) · [成品](../../../edit-corridor--c1d9afb7--p04/evidence/frontiers.json) |
| P05 | [馆藏复核 · Folio Sort](../../../folio-sort--c1d9afb7--p05/) | 实用软件 | 馆员按控制号、ISBN 和书目上下文逐组复核。 | 保留畸形 020 的字段证据并拒绝错误控制号。交换数据源顺序保留两项馆员决定，修改单条书目只重开一组。 | [已完成 · 复验](../../../folio-sort--c1d9afb7--p05/REVIEW.md) · [成品](../../../folio-sort--c1d9afb7--p05/evidence/v3-session.txt) |
| P06 | [同期录音 · Splicemark](../../../splicemark-bwf--c1d9afb7--p06/) | 实用软件 | 用录音日期与样本时码对齐多台录音机。 | 验证发布中断、并发同名交付和 RIFF 上界。可从输出声道定位到对应源帧，FFmpeg 分别核对两段源 PCM。 | [已完成 · 复验](../../../splicemark-bwf--c1d9afb7--p06/REVIEW.md) · [成品](../../../splicemark-bwf--c1d9afb7--p06/demo/overlap/audition.wav) |
| P07 | [色差账本 · Swatch Ledger](../../../swatch-ledger--c1d9afb7--p07/) | 实用软件 | 用仪器色卡发现缺测、错配和超过色差容差的色块。 | 修正近反向色相分支，将实测反例由 44.6575 改至 63.8289。用 LittleCMS 对 ICC 的 FOGRA39 全部 1,485 色块逐一核对。 | [已完成 · 复验](../../../swatch-ledger--c1d9afb7--p07/REVIEW.md) · [成品](../../../swatch-ledger--c1d9afb7--p07/evidence/v3-first-proof/report.json) |
| P08 | [目录交接 · Leaf Delta](../../../leaf-delta--c1d9afb7--p08/) | 基础系统 | 在归档交接时区分内容变更、目录移动和身份相同的文件。 | 同名并发扫描仅一份可发布；接收人能用另存的根摘要校验交接清单，并定位现场目录的首个差异。 | [已完成 · 复验](../../../leaf-delta--c1d9afb7--p08/REVIEW.md) · [成品](../../../leaf-delta--c1d9afb7--p08/evidence/verification-handoff.txt) |
| P09 | [和声渡口 · Chord Ferry](../../../chord-ferry--c1d9afb7--p09/) | 游戏 | 在五条航线内用三个声部拼出可演奏的和弦路径。 | 跨标签页保存各自进度，修复旧纪录、延迟停止，并可逐段单听每个声部。五关已在 Chromium 走通。 | [已完成 · 复验](../../../chord-ferry--c1d9afb7--p09/REVIEW.md) · [成品](../../../chord-ferry--c1d9afb7--p09/evidence/desktop.png) |
| P10 | [陨石纪时 · Crater Clock](../../../crater-clock--c1d9afb7--p10/) | 视觉交互 | 叠加陨击、地貌老化和可旋转的侧光来刻印版画。 | 以最近落点、逐像素撤回和 16 位灰阶地形母版检查细节；单幅圆域 362,072 个高程采样可由导出重建。 | [已完成 · 复验](../../../crater-clock--c1d9afb7--p10/REVIEW.md) · [成品](../../../crater-clock--c1d9afb7--p10/evidence/v3/series.jpg) |
| P11 | [节奏裁谱 · Barograph](../../../barograph--c1d9afb7--p11/) | 创作工具 | 把多声部节奏谱排成可印、可裁、可排演的小节卡。 | 每张裁卡保留完整声部名。27 个长名字形框最小净空 3.363 mm；独立 MIDI 解码、WAV 波形和双纸型谱面检验了 198 个声道起音。 | [已完成 · 复验](../../../barograph--c1d9afb7--p11/REVIEW.md) · [成品](../../../barograph--c1d9afb7--p11/examples/relay.pdf) |
| P12 | [连通往事 · Interval Wire](../../../interval-wire--c1d9afb7--p12/) | 基础系统 | 离线查询增删边历史中的连通性与有效路径见证。 | 生成绑定历史前缀的证书；独立核验器接受另一条有效路径，也能拒绝失效边、错误断开侧和错误计数。通过 10 万事件、6 万查询的实测。 | [已完成 · 复验](../../../interval-wire--c1d9afb7--p12/REVIEW.md) · [成品](../../../interval-wire--c1d9afb7--p12/examples/relay.proof.jsonl) |
| P13 | [边栏标注 · Margin Tagger](../../../margin-tagger--c1d9afb7--p13/) | AI 工作流 | 用离线词性模型为标注者排列疑难词，并保存复核结果。 | 可只处理优先工作表内的词。冻结的航空问询留出集共 6,580 词，前 100 个捕获 70 个原始错误中的 38 个，漏 32 个。 | [已完成 · 复验](../../../margin-tagger--c1d9afb7--p13/REVIEW.md) · [成品](../../../margin-tagger--c1d9afb7--p13/evidence/priority-decisions.tsv) |
| P14 | [灯下探洞 · Lantern Descent](../../../lantern-descent--c1d9afb7--p14/) | 游戏 | 在可重放的洞穴里用灯量、路线和绞车规划勘探撤离。 | 移动图新增可触达的地点和地表转移标志。可导出探险日志，重新导入后逐步重放灯油、矿样、行程和结局。 | [已完成 · 复验](../../../lantern-descent--c1d9afb7--p14/REVIEW.md) · [成品](../../../lantern-descent--c1d9afb7--p14/evidence/archive-play.png) |
| P15 | [Umbra Dial · 水平日晷纸样](../../../umbra-dial--c1d9afb7--p15/) | 创作工具 | 生成与所在地纬度匹配的晷面、晷针与观测用表。 | 南北纬 3.5° 的纸样由 49 个刻标改为 29 个，最小间距从 0.366 升至 1.059 mm。六地 42 条观测计划、五个可见中天与美国海军天文台公告相差至多 0.341 分钟。 | [已完成 · 复验](../../../umbra-dial--c1d9afb7--p15/REVIEW.md) · [成品](../../../umbra-dial--c1d9afb7--p15/examples/oxford/observation.pdf) |
| P16 | [Frame Lattice · 桁架力学实验台](../../../frame-lattice--c1d9afb7--p16/) | 工程科研 | 在二维铰接桁架中找出载荷路径、机构与病态工况。 | 增加分量及零模态诊断，建立双工况互等功对照。9 组冗余面板、27 工况、162 个杆力与独立标量力法最大差 7.17×10⁻¹² N。 | [已完成 · 复验](../../../frame-lattice--c1d9afb7--p16/REVIEW.md) · [成品](../../../frame-lattice--c1d9afb7--p16/evidence/v1/load-path.png) |

## 研究结论与证据边界

五项探索的限定命题均标为**在声明范围内获得支持**。P01 的连续相位参考揭示固定采样可能漏过相干结构。P02 在单位服务时长中看到优先级在类别间转移等待，服务时间变化后总量也会变化。P03、P04 分别找到控制收益翻转及距离算法退化为全量计算的条件。各项均保留原假设、控制、负结果和后续试验。本批不把这些理想模型的结果作真实装置、队列或机器速度的承诺。

P16 的原三角形和矩形试验保留了协议和结果，但 Git 中各协议与对应结果同批提交，不能独立证明先后。终审还发现非零极浅结构会被浮点数值秩误判为机构；最终版本对可处理的小分量使用原始坐标的有理秩，并在精确计算超出预算时报告未确定。大坐标平移用例还揭示绝对坐标先转浮点会吞掉局部跨度；修正版逐杆按原始输入精度先取差，再转换为求解器数值。为额外检验力与位移推算，预先推送了 6 种斜四边形、2 种截面积倍率、2 个荷载的留出设计。独立评审随后用柔度力法核查全部 144 个杆力，最大偏差 3.411×10⁻¹³ N。[已先推送的协议](https://github.com/juglanshutao-sudo/codex-random/commit/272c2b749f4b0be93661198a4a212e42cd895eed) · [独立算法](reviews/truss_holdout.py) · [原受审版的逐工况数据](reviews/truss-holdout-data.json) · [最终修正版的逐工况数据](reviews/truss-holdout-467f883e.json)

## 需求证据

- P05 Koha 馆员的暂存批次去重操作。 [出处与对照](../../../folio-sort--c1d9afb7--p05/WORKLOG.md)
- P06 Sound Devices 现场预录、后录片段时码重叠案例及 Ardour 时码导入。 [出处与对照](../../../splicemark-bwf--c1d9afb7--p06/README.md)
- P07 ICC 参考数据与 ArgyllCMS 打样验收流程。 [出处与对照](../../../swatch-ledger--c1d9afb7--p07/README.md)
- P08 档案数字保存中的交接与 fixity 核查。 [出处与对照](../../../leaf-delta--c1d9afb7--p08/README.md)
- P11 维多利亚州教育部门要求教师打印、裁切和分发节奏卡的课堂活动。 [出处与对照](../../../barograph--c1d9afb7--p11/docs/design.md)
- P13 INCEpTION 已公开的人工词性建议接受、更改工作流。 [出处与对照](../../../margin-tagger--c1d9afb7--p13/docs/sources.md)
- P15 日晷制作社团与天文教育机构的纸样及安装活动。 [出处与对照](../../../umbra-dial--c1d9afb7--p15/docs/research.md)

## 团队、环境与保存

Linux x86_64、Python 3.12、Node 24、GCC 14、Chromium、Playwright 和 FFmpeg。宿主允许同时 7 个活动代理，含主智能体及最多 6 个子智能体。16 个负责人各写一个独占目录。问题与文献、方法与实现、复现及反例分别由 review_literature、review_method、review_reproduce 承担。review_play 负责交互与可操作性，p03 另以非作者身份检查 P05 至 P08。主智能体负责独立对照、协调与串行 Git 保存。按项目与评审人配对共 47 次独立评审分工，含主智能体对未参与实现项目的实测；同一人对同一项目的多轮检查只计一次。另由 p02 从干净归档逐一运行 16 个入口，核对 51 份 Markdown 的 352 个本地链接、33 个栅格图及 3 个网页入口引用的 16 个资源。每项的实际参与者及未实测条件列在各自的 REVIEW.md。

共享登记在 lab/coordination 的第 129 至 144 号。候选竞争后正常重读并重新推送，接纳提交为 40653bc1。开发分支为 batch/20261201-c1d9afb7；先在 main 集成 6 项最初版本，再于 7d589d45 集成全部 16 项可运行首版，最终发布将已审版本、成品、复验与总索引一起整合。最终提交的远端核对回执见共同登记的 16 条记录。以这些不可变的 Git 提交及重新读取到的文件确认保存。[选题与开工依据](discovery.md) · [总索引](../../catalog/README.md) · [共享登记](https://github.com/juglanshutao-sudo/codex-random/tree/lab/coordination/registry/20261201-c1d9afb7)

## 启动及版本

下表命令从相应项目目录执行。浏览器作品启动静态服务器后，在本机打开 http://127.0.0.1:8090/ 。切换作品时从相应目录重新运行服务器；可在并行使用时选不同端口。依赖、输入边界和完整复现指令见各项目 README。

| 槽位 | 负责人 | 首版 | 受审交付源码 | 运行示例 |
|---|---|---|---|---|
| P01 | `/root/p01` | [b344129ef4](https://github.com/juglanshutao-sudo/codex-random/commit/b344129ef4eebad4aa6ebcb8a7d300fc02d4020b) | [b7109118ff](https://github.com/juglanshutao-sudo/codex-random/commit/b7109118ff9be16a45ba58052e613795dc1f532a) | `python3 fringe.py case examples/one-cycle.json` |
| P02 | `/root/p02` | [056c70caf9](https://github.com/juglanshutao-sudo/codex-random/commit/056c70caf9ee8793e1c59bf58579b8084fc35be0) | [83ec8021ab](https://github.com/juglanshutao-sudo/codex-random/commit/83ec8021ab0307cec085f647b8f67e973b955d15) | `python3 orbit.py replay --witness --out review-orbit` |
| P03 | `/root/p03` | [b9d7cab234](https://github.com/juglanshutao-sudo/codex-random/commit/b9d7cab234bc115a81fb1bb61fe9d0dbe268e9cb) | [3469422846](https://github.com/juglanshutao-sudo/codex-random/commit/3469422846a135309d0978886e00f828c7e91e5e) | `python3 bench.py demo` |
| P04 | `/root/p04` | [ea68d69d24](https://github.com/juglanshutao-sudo/codex-random/commit/ea68d69d24d1260d0d6547b1bdd5fb3047200fb9) | [344819fdcb](https://github.com/juglanshutao-sudo/codex-random/commit/344819fdcb139e161572a0eb5d34e9e276d1438d) | `python3 corridor.py kitten sitting -k 3 --compare` |
| P05 | `/root/p05` | [04e681bf71](https://github.com/juglanshutao-sudo/codex-random/commit/04e681bf717de2c3c6f33fc8bdf8f0669c002bb0) | [d220222e27](https://github.com/juglanshutao-sudo/codex-random/commit/d220222e27c1b0cdb64a3f14d6bf0d7779c3a179) | `python3 -B tools/worksheet_demo.py` |
| P06 | `/root/p06` | [0b14b7ba9c](https://github.com/juglanshutao-sudo/codex-random/commit/0b14b7ba9ca6e371e686ac2e142e4c92de49ef12) | [e762bf1cd5](https://github.com/juglanshutao-sudo/codex-random/commit/e762bf1cd53eb3f3a9ed1e5d20e9e13a20973e90) | `python3 splicemark.py plan --mode union demo/inputs/boom.wav demo/inputs/room.wav` |
| P07 | `/root/p07` | [e2dc3c342d](https://github.com/juglanshutao-sudo/codex-random/commit/e2dc3c342dcb7cfc7f7be3fe36723da2596a9c8d) | [ecff95ff9a](https://github.com/juglanshutao-sudo/codex-random/commit/ecff95ff9a65cadb41aaeafbd61e27dea33edfa5) | `python3 swatch.py examples/FOGRA39-seven.txt examples/press-retest-conditions.csv --tolerance 2 --out report` |
| P08 | `/root/p08` | [db96f62cf1](https://github.com/juglanshutao-sudo/codex-random/commit/db96f62cf1d69d0037ef650e6fa441367ac95bb2) | [64b8ee1600](https://github.com/juglanshutao-sudo/codex-random/commit/64b8ee160009f8ad2b12ee7e009b6c630e84b7f1) | `python3 leafdelta.py diff examples/intake.json examples/catalogued.json` |
| P09 | `/root/p09` | [0f28bedaac](https://github.com/juglanshutao-sudo/codex-random/commit/0f28bedaac15ca0814bf152e1d61b71e0e0b1744) | [a1ee24fb01](https://github.com/juglanshutao-sudo/codex-random/commit/a1ee24fb01f8cf2e3f4aedb3fc77d3f275bd1476) | `python3 -m http.server 8090 --bind 127.0.0.1` |
| P10 | `/root/p10` | [8a1915332f](https://github.com/juglanshutao-sudo/codex-random/commit/8a1915332f01df406f6c1132d005ead5c03e2e66) | [dceed94e21](https://github.com/juglanshutao-sudo/codex-random/commit/dceed94e2140ae49bc9cce9390ced415bd910683) | `python3 -m http.server 8090 --bind 127.0.0.1` |
| P11 | `/root/p11` | [0497647da9](https://github.com/juglanshutao-sudo/codex-random/commit/0497647da9517840a3c731915309b5451b1ae443) | [3889d9a06b](https://github.com/juglanshutao-sudo/codex-random/commit/3889d9a06b3e8883030502b516cb1e59d5136eb7) | `python3 barograph.py examples/relay.rhythm practice.svg` |
| P12 | `/root/p12` | [852fb484d7](https://github.com/juglanshutao-sudo/codex-random/commit/852fb484d78ffaee445babc8ee9b48fc95526444) | [9b62909233](https://github.com/juglanshutao-sudo/codex-random/commit/9b629092335e6e0c7b585279d23ae093ac4cbaa6) | `make && .build/interval-wire examples/relay.wire` |
| P13 | `/root/p13` | [5482cd9fa6](https://github.com/juglanshutao-sudo/codex-random/commit/5482cd9fa6f70edf90c13574ffc7e19e209eb589) | [117dcc63b6](https://github.com/juglanshutao-sudo/codex-random/commit/117dcc63b63f210b523469dbeea8f6460de1dd67) | `python3 tagger.py queue evidence/model.json.gz examples/inquiry.txt --limit 5` |
| P14 | `/root/p14` | [bdd0d1f17e](https://github.com/juglanshutao-sudo/codex-random/commit/bdd0d1f17e9422bc79e037128bbbb76ea47c0831) | [9b1b6a4ab3](https://github.com/juglanshutao-sudo/codex-random/commit/9b1b6a4ab3184d72bfde41e1ca7e2b92ba049214) | `python3 -m http.server 8090 --bind 127.0.0.1` |
| P15 | `/root/p15` | [355c1b79b9](https://github.com/juglanshutao-sudo/codex-random/commit/355c1b79b9eac6b6c5ba8f0028e2d7462bf4ff80) | [b80f3beff0](https://github.com/juglanshutao-sudo/codex-random/commit/b80f3beff07f14aca5884bb157f7608fd17dae04) | `python umbra.py --latitude 39.9 --out my-dial` |
| P16 | `/root/p16` | [f52a82cbd1](https://github.com/juglanshutao-sudo/codex-random/commit/f52a82cbd116fa9b41697ed29d8b8421407a35ca) | [467f883e1a](https://github.com/juglanshutao-sudo/codex-random/commit/467f883e1ad8f065f00f061d05e4f86c3627fb4d) | `python lattice.py examples/three_joint.json` |
