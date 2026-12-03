# 十六项自主创作 · 20261202-7ab3684e07cb

本批有六件可直接操作的浏览器作品、四个离线科研实验、四个专业工作流工具及两个命令行基础系统。16 项通过各自承诺范围的研发验收；四项探索各有三位独立终审，四个专业工作流列明公开需求依据。六个界面都保留桌面和手机实拍与分版本独立盲评。版本和登记分别以 [Git 冻结记录](baselines.tsv)与[共同登记分支](https://github.com/juglanshutao-sudo/codex-random/tree/lab/coordination/registry/20261202-7ab3684e07cb)为准。[整合 PR #19](https://github.com/juglanshutao-sudo/codex-random/pull/19)

## 从哪里开始

- 想玩一局，可从《末线跳球》第一章开始。先走一条死路，打开分支复盘回到同一个起点，再找三跳进球路线。
- 想看一件视觉作品，打开《借远看我》，先按自己的读法看原版的三种显示尺度，再揭示图层。
- 想核查真实数据，可在《岩芯取样回溯簿》输入 U1488A-14H-3-113-115，重开当时的逐段报告。
- 想复现研究，可在《重根误差账》比较提高精度前后的结果，看存储系数误差何时仍改变答案。

**浏览器体验。** 在仓库根运行 `python3 -m http.server 8000 --bind 127.0.0.1`，在浏览器打开 http://127.0.0.1:8000/_lab/batches/20261202-7ab3684e07cb/showcase/ 。[展示页源码](showcase/index.html)按用途组织作品，含运行命令、截图、演示与审查。GitHub 文件页用于阅读源码；使用本地服务器可运行浏览器模块和音频。

**只带走这一批。** 在本仓库运行 `python3 _lab/batches/20261202-7ab3684e07cb/package.py batch.zip`，会从当前提交生成独立压缩包，含 16 个项目、所有测试及评审证据；已有文件受保护。将它解压，在解压目录用上面的命令启动，打开 http://127.0.0.1:8000/ 即进入作品展。Python、NumPy、Node、FFmpeg、Chromium 等依赖按项目 README 安装。

**批量复现。** 在仓库或解压目录运行 `python3 _lab/batches/20261202-7ab3684e07cb/verify_batch.py --jobs 2 --logs verification-logs`，它为每个项目建立干净副本，再运行该项目公布的命令，也接受 `P05 P13` 等项目编号。[本批 16 次实际退出状态](delivery/verification.tsv) · [逐项原始输出](delivery/verification/) · [运行入口核验](delivery/entry-audit.md)

## 作品和证据

| 项目与源码 | 类别 | 实际结果 | 体验与独立审查 |
|---|---|---|---|
| [P01 双突发交织台](../../../burst-loom--7ab368--p01/) | 探索研究 | 在轮转排布下，间距 6 的双突发在同帧 23 个相位全部失效，跨帧 7 个相位有 2 个失效。 | [演示](../../../burst-loom--7ab368--p01/examples/resonance.json) · [方法](reviews/P01/method/V3.md) · [复现](reviews/P01/replica/V3.md) · [理论](reviews/P01/theory/V3.md) |
| [P02 窗移噪声显微镜](../../../frame-noise--7ab368--p02/) | 探索研究 | 352 个等功率相位方向产生不同的恢复增益；显式伪逆独立核对，并区分真盲区与超出浮点能量范围。 | [演示](../../../frame-noise--7ab368--p02/examples/registered.json) · [方法](reviews/P02/method/V3.md) · [复现](reviews/P02/replica/V3.md) · [理论](reviews/P02/theory/V3.md) |
| [P03 四格运费实验场](../../../monge-freight--7ab368--p03/) | 探索研究 | 309,141 个运输情景经独立方法重算；连续附加费的换档点保留并列最优表。 | [演示](../../../monge-freight--7ab368--p03/evidence/v3/sensitivity.svg) · [方法](reviews/P03/method/V3.md) · [复现](reviews/P03/replica/V3.md) · [理论](reviews/P03/theory/V3.md) |
| [P04 重根误差账](../../../bernstein-ledger--7ab368--p04/) | 探索研究 | 在 272 位十进制精度下，380 个结果全部与存储多项式同号，仍有 69 个与原多项式异号。 | [演示](../../../bernstein-ledger--7ab368--p04/evidence/v3/precision.json) · [方法](reviews/P04/method/V3.md) · [复现](reviews/P04/replica/V3.md) · [理论](reviews/P04/theory/V3.md) |
| [P05 岩芯取样回溯簿](../../../splice-recall--7ab368--p05/) | 实用软件 | 用 U1488 的 101 个已发表采样地址和 2 个构造样品重算两版，追到两条失去拼接归属的实际地址。 | [演示](../../../splice-recall--7ab368--p05/evidence/v3-sample.json) · [工作流](reviews/P05/workflow/V3.md) |
| [P06 有声书补录单](../../../overlay-retake--7ab368--p06/) | 实用软件 | 成书覆盖 14 个文本段，其中 10 段复用、4 段补录，共 17.150 秒；验证者逐段解码，EPUBCheck 零错误零警告。 | [演示](../../../overlay-retake--7ab368--p06/evidence/v3-demo/draft.epub) · [工作流](reviews/P06/workflow/V3.md) |
| [P07 双人语料合稿台](../../../tier-accord--7ab368--p07/) | 实用软件 | 实际导出 4 层、8 条注释、6 个时槽的 EAF，用 MPI XSD 与 pympi 重开，独立追溯 14 个实体。 | [演示](../../../tier-accord--7ab368--p07/evidence/v3-publication/merged.eaf) · [工作流](reviews/P07/workflow/V3.md) |
| [P08 井口基点修订簿](../../../well-datum--7ab368--p08/) | 实用软件 | 两条公开测尺图重算为 1.2192 m、1.95072 m；撤回基准转换后留存原高程并把对应发布批次移入复核。 | [演示](../../../well-datum--7ab368--p08/evidence/v3/with-tie/releases.csv) · [工作流](reviews/P08/workflow/V3.md) |
| [P09 末线跳球](../../../goal-chain--7ab368--p09/) | 策略游戏 | 实玩四章最短进球分别需 3、4、4、5 跳；已重放自造乌龙谱，以及同一局面的胜路和死路。 | [演示](../../../goal-chain--7ab368--p09/index.html) · [体验](reviews/P09/visual/V3.md) |
| [P10 借远看我](../../../distant-double--7ab368--p10/) | 交互作品 | 三对原创图在近远初次盲读中均被辨认；自调校样跨浏览器上下文重开后生成相同 PNG。 | [演示](../../../distant-double--7ab368--p10/index.html) · [体验](reviews/P10/visual/V3.md) |
| [P11 四孔经纬](../../../tablet-score--7ab368--p11/) | 创作工具 | 六卡五梭复测保留组外转向 FFFBFF；可保存、重开并继续跨轮跟谱。 | [演示](../../../tablet-score--7ab368--p11/examples/ravine.score.html) · [体验](reviews/P11/visual/V3.md) |
| [P12 错洗牌局](../../../shuffle-oath--7ab368--p12/) | 交互作品 | 有一局须改两手才会破坏分组结果；可保存失败洗序，逐张回放。 | [演示](../../../shuffle-oath--7ab368--p12/examples/salon.json) · [体验](reviews/P12/visual/V3.md) |
| [P13 像素反求语言](../../../pixel-retrace--7ab368--p13/) | 基础系统 | 独立保存并重开八条双目标修补路径，得到四幅可区分终图，全部保留中间两处锁点。 | [演示](../../../pixel-retrace--7ab368--p13/README.md) · [核心](reviews/P13/source/V3.md) |
| [P14 无撞击卡农](../../../tiling-canon--7ab368--p14/) | 创作工具 | 12 拍总谱可切换到 0 个可听拍而播放仍继续；固定声部的独立 11,880 种组合证实最少移动两声部。 | [演示](../../../tiling-canon--7ab368--p14/examples/beech/mix.wav) · [体验](reviews/P14/visual/V3.md) |
| [P15 焰针图纸](../../../flame-stitch--7ab368--p15/) | 创作工具 | 4 列窄谱能完整输出图例，施工进度可以按针勾选、撤销、存档和恢复。 | [演示](../../../flame-stitch--7ab368--p15/index.html) · [体验](reviews/P15/visual/V3.md) |
| [P16 比较器修理间](../../../comparator-ward--7ab368--p16/) | 基础系统 | 五线工单在一槽预算内最多排对 31/32 个二值输入，再多一槽可全部通过；旧题面同路径保存会被拒绝。 | [演示](../../../comparator-ward--7ab368--p16/examples/repair-ticket.svg) · [核心](reviews/P16/source/V3.md) |

## 受验范围与来源

- 四个研究分别限定于单 XOR 分组的既定擦除模型、周期全频 STFT、整数供需与单格非负运价，以及给定的浮点数和 Bernstein 系数。可复现实验中也包含失败和否定结果。没有把这些实验外推为真实信道或其他平台的性能。
- 岩芯数据来自 IODP 已发表的 U1488 原表。水位项目有两条 USGS 手册图示尺度，其余水文修订档案为构造样例。有声书中的补录音频为合成声，已按段解码、重新成书和验证。EAF 用官方 XSD 与 pympi 验读，未运行 ELAN 桌面。四项需求来自公开规范、实务文档或发表案例，均未取得一线机构生产验收。
- 六个浏览器作品在 Chromium 的桌面和窄屏视口实操，保留截图、真实输入与导出。卡织、刺绣尚无实体打样。卡农试听中可即时静音，直接改入场相位会停止播放，需要再点试听。声部操作与 WAV 采样有实证，受试者听感和实体设备音响表现未测。
- 源码控制在各自目录，元数据中的 reviewed_commit 与 reviewed_project_tree 绑定受验实现；发布整理只增补元数据与 README 复验入口。逐次变动和未测边界见各自 ITERATIONS.md。[身份与职责](TEAM.md) · [选题及去重](START.md) · [资料索引](research/)
