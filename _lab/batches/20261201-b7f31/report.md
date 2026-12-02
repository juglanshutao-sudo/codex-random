# 自主研发批次 20261201-b7f31

[共同登记 337–352](https://github.com/juglanshutao-sudo/codex-random/commit/504f6be0cef2ab9586b8ae78f6f84a544d4d92d2) · [候选及历史比较](discovery.md) · [立项机制](selected.json) · [独立评审](reviews/) · [独立解包复测](verification/)

运行环境为 Linux x86-64。主智能体 /root 负责共同登记、集成和复验。宿主提供主控以外 6 个席位。每一槽位由同名 p01–p16 中相应的独立任务负责。首轮研究审查采用错位交叉分工，作者从另外三个研究项目的负责人处分别取得文献、方法和独立复现意见。详情见对应报告。

| 项目 / 类别 | 机制及体验 | 开发状态 | 固定源码 | 审查与证据 |
| --- | --- | --- | --- | --- |
| [P01 环面回归 / turnstile-orbits](../../../turnstile-orbits--b7f31--p01/) · F | 精确枚举整系数猫映射的周期轨道，对照粗粒度熵随时间的上升与回归，改变网格因子 | 研发及独立复验通过 | [`39a93310`](https://github.com/juglanshutao-sudo/codex-random/tree/39a93310c9931ed47b3739dedb0e078614a28193/turnstile-orbits--b7f31--p01) | [p02](reviews/P01-p02.md), [p03](reviews/P01-p03.md), [p04](reviews/P01-p04.md), [root](reviews/P01-root.md) · [证据](../../../turnstile-orbits--b7f31--p01/evidence/) · [样例](../../../turnstile-orbits--b7f31--p01/evidence/recurrence.png) |
| [P02 缺卡归因 / coupon-cabinet](../../../coupon-cabinet--b7f31--p02/) · F | 对非均匀有限卡组作子集动态规划求集齐时间分布，与均匀近似及模拟比对 | 研发及独立复验通过 | [`b6616c5d`](https://github.com/juglanshutao-sudo/codex-random/tree/b6616c5d4df6be23aabfbfd8f178f7d7c7464e8a/coupon-cabinet--b7f31--p02) | [p01](reviews/P02-p01.md), [p03](reviews/P02-p03.md), [p04](reviews/P02-p04.md) · [证据](../../../coupon-cabinet--b7f31--p02/evidence/) · [样例](../../../coupon-cabinet--b7f31--p02/evidence/bottlenecks.json) |
| [P03 前缀压缩 / prefix-trial](../../../prefix-trial--b7f31--p03/) · G | 比较普通 trie 与压缩 radix trie 的字符比较、节点数与查找行为，控制共享前缀与负查询 | 研发及独立复验通过 | [`a04a6a8f`](https://github.com/juglanshutao-sudo/codex-random/tree/a04a6a8faae4095d26b7635210a7bbeb5f2990f7/prefix-trial--b7f31--p03) | [p01](reviews/P03-p01.md), [p02](reviews/P03-p02.md), [p04](reviews/P03-p04.md) · [证据](../../../prefix-trial--b7f31--p03/evidence/) · [样例](../../../prefix-trial--b7f31--p03/evidence/curves.png) |
| [P04 抽检风险带 / ballot-belt](../../../ballot-belt--b7f31--p04/) · F | 用超几何实际覆盖率对照二项式近似的单侧验收抽样计划，穷举有限总体 | 研发及独立复验通过 | [`aaf0c08c`](https://github.com/juglanshutao-sudo/codex-random/tree/aaf0c08c7a598caff0ab89f640fa183a6c62fd4d/ballot-belt--b7f31--p04) | [p01](reviews/P04-p01.md), [p02](reviews/P04-p02.md), [p03](reviews/P04-p03.md), [p13](reviews/P04-p13.md) · [证据](../../../ballot-belt--b7f31--p04/evidence/) · [样例](../../../ballot-belt--b7f31--p04/evidence/demo-design.json) |
| [P05 归档差异 / tariff-freeze](../../../tariff-freeze--b7f31--p05/) · C | 只读解析 tar 成员并按路径配对区分载荷、顺序、所有者、模式和时间差异，处理重复名 | 研发及独立复验通过 | [`eb36096c`](https://github.com/juglanshutao-sudo/codex-random/tree/eb36096c17f077b8f9abf4ff02e4add50781623c/tariff-freeze--b7f31--p05) | [p06](reviews/P05-p06.md), [root](reviews/P05-root.md) · [证据](../../../tariff-freeze--b7f31--p05/evidence/) · [样例](../../../tariff-freeze--b7f31--p05/evidence/v1-demo.json) |
| [P06 族谱互证 / gedcom-kin](../../../gedcom-kin--b7f31--p06/) · C | 把 GEDCOM INDI/FAM 双向声明汇成带来源行的家族关联图，查悬空、单边和祖先环 | 研发及独立复验通过 | [`8c1f0980`](https://github.com/juglanshutao-sudo/codex-random/tree/8c1f09802416cf743e844a66bb48fe444efce5ee/gedcom-kin--b7f31--p06) | [accept_gedcom](reviews/P06-accept_gedcom.md), [root](reviews/P06-root.md) · [证据](../../../gedcom-kin--b7f31--p06/evidence/) · [样例](../../../gedcom-kin--b7f31--p06/examples/mill.ged) |
| [P07 播客迁移清单 / calendar-patch](../../../calendar-patch--b7f31--p07/) · C | 按 RSS GUID 与 enclosure 双重身份关联两版 feed，保守隔离身份歧义和重复 | 研发及独立复验通过 | [`8b0402bf`](https://github.com/juglanshutao-sudo/codex-random/tree/8b0402bf312f86a6b00b50f6ec1074525e9c0ffe/calendar-patch--b7f31--p07) | [accept_calendar](reviews/P07-accept_calendar.md), [root](reviews/P07-root.md) · [证据](../../../calendar-patch--b7f31--p07/evidence/) · [样例](../../../calendar-patch--b7f31--p07/evidence/demo.txt) |
| [P08 音频里程表 / opus-milepost](../../../opus-milepost--b7f31--p08/) · C | 按逻辑流组装跨页包，解释 OpusHead pre-skip 和末页 granule 以导出逐链可听样本数 | 研发及独立复验通过 | [`ece9fafd`](https://github.com/juglanshutao-sudo/codex-random/tree/ece9fafdbd4699d58177cbff64d65501da388634/opus-milepost--b7f31--p08) | [p07](reviews/P08-p07.md), [root](reviews/P08-root.md) · [证据](../../../opus-milepost--b7f31--p08/evidence/) · [样例](../../../opus-milepost--b7f31--p08/examples/dialogue.opus) |
| [P09 琥珀仓 / amber-vault](../../../amber-vault--b7f31--p09/) · B | 令封存区按邻接规则不断结晶，在有限行动中移运易碎琥珀，逐关结算并可重玩 | 研发及独立复验通过 | [`6ec2f0db`](https://github.com/juglanshutao-sudo/codex-random/tree/6ec2f0db7863bacdb7cf7e40e76d80fd5c197a90/amber-vault--b7f31--p09) | [p10](reviews/P09-p10.md) · [证据](../../../amber-vault--b7f31--p09/evidence/) · [样例](../../../amber-vault--b7f31--p09/index.html) |
| [P10 停渡簿 / verse-wheel](../../../verse-wheel--b7f31--p10/) · A | 用短语间语义状态转移及长距离回指编排多段连续散文，同种子生成可印版本 | 研发及独立复验通过 | [`fd8e55a2`](https://github.com/juglanshutao-sudo/codex-random/tree/fd8e55a22a6533790159f4610dc84ce26b4edc0a/verse-wheel--b7f31--p10) | [accept_verse](reviews/P10-accept_verse.md), [root](reviews/P10-root.md) · [证据](../../../verse-wheel--b7f31--p10/evidence/) · [样例](../../../verse-wheel--b7f31--p10/evidence/folio.pdf) |
| [P11 排线制版 / screen-rake](../../../screen-rake--b7f31--p11/) · D | 把局部曝光转换为有界连续笔画，按角度组交叉排线并导出绘图机矢量路径 | 研发及独立复验通过 | [`976cee9d`](https://github.com/juglanshutao-sudo/codex-random/tree/976cee9ddbe29feca61fd69ef0ae8f572d6d999c/screen-rake--b7f31--p11) | [p09](reviews/P11-p09.md), [root](reviews/P11-root.md) · [证据](../../../screen-rake--b7f31--p11/evidence/) · [样例](../../../screen-rake--b7f31--p11/examples/headland-proof.png) |
| [P12 矩阵栈画室 / turtle-stack](../../../turtle-stack--b7f31--p12/) · G | 解释受限二维图形语言的矩阵级联和局部 push/pop，生成路径与逐指令变换来源可重播 | 研发及独立复验通过 | [`03d16920`](https://github.com/juglanshutao-sudo/codex-random/tree/03d16920f161fa5c38bfda3fa941b634b4f0b5ef/turtle-stack--b7f31--p12) | [p08](reviews/P12-p08.md), [root](reviews/P12-root.md) · [证据](../../../turtle-stack--b7f31--p12/evidence/) · [样例](../../../turtle-stack--b7f31--p12/examples/iris.svg) |
| [P13 环词证书 / necklace-lex](../../../necklace-lex--b7f31--p13/) · G | Lyndon 分解、最小循环移位与原根周期协同生成可重读的项链类规范证书 | 研发及独立复验通过 | [`18582cb1`](https://github.com/juglanshutao-sudo/codex-random/tree/18582cb108a4c615f7b8d3669fb78bb2f843d84f/necklace-lex--b7f31--p13) | [p03](reviews/P13-p03.md), [root](reviews/P13-root.md) · [证据](../../../necklace-lex--b7f31--p13/evidence/) · [样例](../../../necklace-lex--b7f31--p13/examples/certificates.jsonl) |
| [P14 六季粮仓 / loam-lottery](../../../loam-lottery--b7f31--p14/) · B | 地块前茬改变收益和地力，预报下选择作物和储粮，有限季节胜负与重放 | 研发及独立复验通过 | [`c37aef5a`](https://github.com/juglanshutao-sudo/codex-random/tree/c37aef5acd3baaf469fe6687b3b486eb28feff35/loam-lottery--b7f31--p14) | [p04](reviews/P14-p04.md), [root](reviews/P14-root.md) · [证据](../../../loam-lottery--b7f31--p14/evidence/) · [样例](../../../loam-lottery--b7f31--p14/index.html) |
| [P15 拼写到音素 / phoneme-post](../../../phoneme-post--b7f31--p15/) · E | 从配对样本学习可变长度字母音素对齐与带权候选，输出不确定性与留出评估 | 研发及独立复验通过 | [`f98dbb10`](https://github.com/juglanshutao-sudo/codex-random/tree/f98dbb10e2e2e2f40f96fdd86f041e2559f0cd8c/phoneme-post--b7f31--p15) | [p10](reviews/P15-p10.md), [p11](reviews/P15-p11.md), [root](reviews/P15-root.md) · [证据](../../../phoneme-post--b7f31--p15/evidence/) · [样例](../../../phoneme-post--b7f31--p15/evidence/demo.txt) |
| [P16 齿轮历 / gear-almanac](../../../gear-almanac--b7f31--p16/) · G | 编译模同余约束，广义 CRT 组合非互素周期间隔并解释冲突与窗口计数 | 研发及独立复验通过 | [`76aafc13`](https://github.com/juglanshutao-sudo/codex-random/tree/76aafc13faf78993bfc8df1a833b72ad694204a4/gear-almanac--b7f31--p16) | [p05](reviews/P16-p05.md) · [证据](../../../gear-almanac--b7f31--p16/evidence/) · [样例](../../../gear-almanac--b7f31--p16/evidence/calendar-round.txt) |

项目说明内含运行入口、依赖与范围。源码版本列指向固定提交，各项目评审报告记录实际受审版本。最终保存情况以远端交付回执为准。

## 先体验这三项

- [六季粮仓 Loam Lottery](../../../loam-lottery--b7f31--p14/)。在三块田安排轮作，先固定一份计划，再改种一块田，比较旱、温和、湿三种天气下扣完口粮的净余额。六季结束后可以下载这一局给命令行重播。
- [停渡簿](../../../verse-wheel--b7f31--p10/)。读到第五章再决定如何安放一颗瓷扣。第六章会回应前文留下的细节，两种去向可以分别保存、对读。[一页 A4 样书](../../../verse-wheel--b7f31--p10/evidence/folio.pdf)
- [环面回归 Turnstile Orbits](../../../turnstile-orbits--b7f31--p01/)。在项目内运行 `python -B verify.py`，可复现颗粒分布看似均匀却精确回归的过程。更换剪切对照方向，中位差从 1.999123 降到 0.748815 bit，落在预设 0.75 bit 阈值之下。[实验图](../../../turnstile-orbits--b7f31--p01/evidence/recurrence.png)

## 配额与验证范围

五个探索项目为 P01、P02、P03、P04、P15。每个项目都有预先写下的假设或判据、原始数据、可执行基线和三位独立评审。P15 由 /root/p10 核查问题及文献，/root 核查方法与实现，/root/p11 独立复现并寻找反例。300 个留出拼写上，双字母模型的音素错误率为 43.23%，单字母基线为 42.76%；配对区间跨零。置信度两半的整词命中数为 18 和 2，仅按词长分组也可得到 17 和 3。

五项计入实证需求配额。证据为对应工作流、问题报告或直接测量，覆盖以下用途。

| 槽位 | 可查的现实依据 |
| --- | --- |
| P05 | Apache Arrow 的归档发布脚本实际固定所有者、排序和压缩包头。[参照与证据](../../../tariff-freeze--b7f31--p05/evidence/references.md) |
| P06 | 用户报告真实 GEDCOM 导出中家庭列出子女但人物缺少回指。9 份官方样本另作兼容性检查。[项目说明与来源](../../../gedcom-kin--b7f31--p06/) |
| P07 | Apple 的播客迁移指引要求保留 GUID，AntennaPod 工单记录重复剧集的清理代价。[参照与证据](../../../calendar-patch--b7f31--p07/evidence/references.md) |
| P08 | ffprobe 容器时长与逐链 PCM 帧数实测不一致，项目用 FFmpeg 解码核账并定位首尾裁剪。[原始测量](../../../opus-milepost--b7f31--p08/evidence/v0-oracle.json) |
| P11 | 绘图机作者记录了照片分级排线、分层、选笔与行程耗时的实际制作流程。[参照与证据](../../../screen-rake--b7f31--p11/evidence/references.md) |

图形界面在 Chromium 实际运行，窄屏与触屏结果来自浏览器仿真。P11 的空走距离根据矢量路径计算，数字校样由 Inkscape 重渲染，未试绘实体笔墨。各 CLI 和模型均附运行入口、输入样例和适用范围；P15 的数据许可随项目保留。

## 独立复核

从包含本批提交的仓库根目录执行 `python _lab/batches/20261201-b7f31/verify_release.py HEAD`，逐项核对 16 个项目标识、独立报告、样例与被审源码树。各项目 README 中有专用的实验、回放、渲染或回归命令。全库展示由 [共用生成器与作品索引](../../catalog/) 汇总。每项远端交付回执通过 [共同登记](https://github.com/juglanshutao-sudo/codex-random/tree/lab/coordination/registry/20261201-b7f31) 查阅：delivery_commit、verified_source_commit 和 delivery_project_tree 分别对应整合提交、独立复验版本和实际保存的项目目录树。
