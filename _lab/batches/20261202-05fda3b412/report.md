# 05fda3b412　研发与复验

[作品展示及运行入口](gallery.md) · [选题与共享登记](discovery.md)

本批以 `create_batch` 执行，批次号 **20261202-05fda3b412**。16 个稳定槽位各计一次，交付四个实验、五种行业软件、一种印刷创作工具、五款游戏和一个离散系统。四项探索均有三份独立评审；六项行业需求的公开来源、近邻产品和使用流程见[需求调研](research/workflow-evidence.md)。原 P16 声音作品另存档。

先试 **P12《两盏灯的纸戏》**，转动同一纸景、观察两幕同时改变，再调灯距下载实寸叠影。想从真实数据进入可看 **P10《掩星弦册》**，沿公开曝光记录查哪座观测站排除了某个模型。偏好短实验可读 **P03《截圆的可辨识边界》** 的两个极值见证，把它们各自正演便能看到同一张观测表为何容许不同组成。

### 谁开发、谁复验

16 个槽位的项目负责人分别为 p01 至 p16。批次主智能体维护登记、项目分支、比较样本和整合，其中 P01、P02、P04、P05、P06 的修订及深化也由批次主智能体实现。并发上限为七个运行中的智能体，含主智能体，分波接续。独立评审从冻结提交的另外副本出发，按项目保存其身份、环境、输入、反例和结果。

| 范围 | 独立复验 |
|---|---|
| P01–P04 | research_literature、research_methods、research_reproduction 分别复核来源与论断、方法边界、重算与独立基线。P03 重新登记后又因近重合半径导致秩判错而返工。 |
| P05–P08 | workflow_review 从原始输入走到结果，复核空筛选、重复测量列、校准离散度、单位换算及闭环脚程。 |
| P09、P10 | field_review 重建公开数据对照，使用正常 CLI 重现并核对十进制端点、相邻一个可表示值、曝光相切与零容差。 |
| P11–P15 | visual_blind 先看实际截图，再操作游戏。修订后以桌面、390 像素和额外 320 像素宽度核对，包括回放、提示、取证、导出和坏存档恢复。 |
| P16 | rings_audit 独立遍历小机关、检查最短性与不可达证书，并实际重现、复验输入输出同名的问题。 |

### 复跑和保存

在项目说明中可找到各自依赖和最短运行命令。批次负责人在临时副本重跑了 33 条回归与浏览器命令，全部退出 0。批次回归脚本在临时副本中运行，以保留发行图和数据；其 `--browser` 选项会启动五款游戏对应的 Chromium 操作流程。复跑环境为 Linux x86-64、Python 3.12、Node 24、Chromium 156。需要的科学计算、图像与浏览器包见各项目说明。首轮 V1 登记、进度以及 P03、P16 两次改题的原记录均可回看。[源码与数据来源](sources.md) · [批次复跑程序](replay.py) · [逐项原始结果](evidence/replay.json) · [十个命令行入口的实测](evidence/sample-runs.json) · [共享登记](https://github.com/juglanshutao-sudo/codex-random/tree/lab/coordination/registry/20261202-05fda3b412) · [批次工作分支](https://github.com/juglanshutao-sudo/codex-random/tree/lab/20261202-05fda3b412)

### 未验证的现实条件

纸样分版使用公开胶印实测色表。砂锥、踏板、路面和掩星工具分别给出测点算例、逐梭证明、公开道路对照和公开曝光；使用者的实际纸墨、施工现场、织机、测量设备及未枚举天体模型仍需各自验证。五款游戏经过浏览器操作，手机宽度使用触控模拟。纸张的半影与回弹、真实绳张力、玩家学习效果没有实物或人群测量。多排连环求解的是离散接线，未制造实体机构。

旧 P16 的两张 15 秒立体声 WAV、四组消融、匿名换序盲听包、源码和主持说明均保留。技术评审实测播放和声部变化，五人听感判据迄今收到 **0 份答卷**，识别率无法计算。未把旧项目再计为第 17 项。恢复听众研究时可用原主持包，按换序规则保存五份独立答卷，再对照预先写明的四人门槛。[声音作品与运行方法](attempts/two-passengers--05fda3--p16/README.md) · [独立阻塞判断](attempts/two-passengers--05fda3--p16/reviews/final.md)

| 槽位 | 项目 | 类别 | 研发与审查 | 代码依据与体验 |
|---|---|---|---|---|
| P01 | [错格积分](../../../alias-quadrature--05fda3--p01/README.md) | F | 已通过独立复验 | [400f8911](https://github.com/juglanshutao-sudo/codex-random/commit/400f891132616240ba08d2d6ce8888180d53aaa0) · [体验](../../../alias-quadrature--05fda3--p01/examples/common-blind.png) |
| P02 | [孔数反推](../../../hole-census--05fda3--p02/README.md) | F | 已通过独立复验 | [400f8911](https://github.com/juglanshutao-sudo/codex-random/commit/400f891132616240ba08d2d6ce8888180d53aaa0) · [体验](../../../hole-census--05fda3--p02/demo/partial-witnesses.json) |
| P03 | [截圆的可辨识边界](../../../section-urn--05fda3--p03/README.md) | F | 已通过独立复验 | [aad8ab38](https://github.com/juglanshutao-sudo/codex-random/commit/aad8ab38e1417f5f0b7e5a44593f039bb2eb2cb9) · [体验](../../../section-urn--05fda3--p03/examples/design/report.json) |
| P04 | [圆窗里的点](../../../window-grain--05fda3--p04/README.md) | F | 已通过独立复验 | [400f8911](https://github.com/juglanshutao-sudo/codex-random/commit/400f891132616240ba08d2d6ce8888180d53aaa0) · [体验](../../../window-grain--05fda3--p04/results/comparisons.csv) |
| P05 | [错打复核台](../../../punch-verdict--05fda3--p05/README.md) | C | 已通过独立复验 | [7e11db40](https://github.com/juglanshutao-sudo/codex-random/commit/7e11db406b284c70119e561bed7213c7007acccc) · [体验](../../../punch-verdict--05fda3--p05/examples/decision-certainty.txt) |
| P06 | [纸样反求色版](../../../ink-inverse--05fda3--p06/README.md) | D | 已通过独立复验 | [7e11db40](https://github.com/juglanshutao-sudo/codex-random/commit/7e11db406b284c70119e561bed7213c7007acccc) · [体验](../../../ink-inverse--05fda3--p06/examples/demo/contact.jpg) |
| P07 | [砂锥测点复核](../../../cone-density--05fda3--p07/README.md) | C | 已通过独立复验 | [0e1328df](https://github.com/juglanshutao-sudo/codex-random/commit/0e1328df2b08f89eee522e19e1f7a72bc3626388) · [体验](../../../cone-density--05fda3--p07/demo/dispersion.txt) |
| P08 | [踏板配系编译](../../../treadle-cover--05fda3--p08/README.md) | C | 已通过独立复验 | [7e11db40](https://github.com/juglanshutao-sudo/codex-random/commit/7e11db406b284c70119e561bed7213c7007acccc) · [体验](../../../treadle-cover--05fda3--p08/demo/tim-cycle/score.csv) |
| P09 | [里程平整度](../../../profile-quartercar--05fda3--p09/README.md) | C | 已通过独立复验 | [bdaf0c28](https://github.com/juglanshutao-sudo/codex-random/commit/bdaf0c286c1de9af158e23ffb038692a4efbb66d) · [体验](../../../profile-quartercar--05fda3--p09/examples/report.json) |
| P10 | [掩星弦册](../../../occultation-chords--05fda3--p10/README.md) | C | 已通过独立复验 | [3d4de54a](https://github.com/juglanshutao-sudo/codex-random/commit/3d4de54aa52edfdf95e2631fde5b53fd46283358) · [体验](../../../occultation-chords--05fda3--p10/demo/projection/summary.json) |
| P11 | [废法成墙](../../../statute-rubble--05fda3--p11/README.md) | B | 已通过独立复验 | [f9c363ce](https://github.com/juglanshutao-sudo/codex-random/commit/f9c363ceb03b3041eed5ebd37fdfbd0cde947a3b) · [体验](../../../statute-rubble--05fda3--p11/index.html) |
| P12 | [两盏灯的纸戏](../../../hinge-shadows--05fda3--p12/README.md) | B | 已通过独立复验 | [68dafea8](https://github.com/juglanshutao-sudo/codex-random/commit/68dafea847628c552b67549d48b036d61c5e1807) · [体验](../../../hinge-shadows--05fda3--p12/index.html) |
| P13 | [方言失物处](../../../dialect-locker--05fda3--p13/README.md) | B | 已通过独立复验 | [0d55d51f](https://github.com/juglanshutao-sudo/codex-random/commit/0d55d51f2bffea0fc0ae353b696cd62e4c6f7ec4) · [体验](../../../dialect-locker--05fda3--p13/index.html) |
| P14 | [余字回信](../../../remainder-letter--05fda3--p14/README.md) | B | 已通过独立复验 | [69708c9e](https://github.com/juglanshutao-sudo/codex-random/commit/69708c9ed4ff64661d2d0abe202b4d0b3e3ce78d) · [体验](../../../remainder-letter--05fda3--p14/index.html) |
| P15 | [绳图修复师](../../../peg-isotopy--05fda3--p15/README.md) | B | 已通过独立复验 | [4731e3ec](https://github.com/juglanshutao-sudo/codex-random/commit/4731e3ecf247c779954dc1c12258201caef7859a) · [体验](../../../peg-isotopy--05fda3--p15/index.html) |
| P16 | [共闩九连环](../../../linked-ring-latches--05fda3--p16/README.md) | G | 已通过独立复验 | [589190b0](https://github.com/juglanshutao-sudo/codex-random/commit/589190b0c7aad33cdd5683bbce209c255c6d17a6) · [体验](../../../linked-ring-latches--05fda3--p16/demo/three-pairs.json) |
