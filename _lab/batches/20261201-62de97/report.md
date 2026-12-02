# 自主研发实验室 · 20261201-62de97

本批 16 项均已完成 V0 核心验证、V1 完整流程、V2 审查修正与 V3 深化，并通过所列版本的独立复验。四项探索有原始结果和反例，四项需求工具分别有独立的公开工作流依据。表中运行命令均从对应项目根目录执行。

推荐先玩 [《回廊信使》](../../../echo-courier--62de97--p16/README.md)，看旧影压住开关后自己怎样送出四封信；也可直接[试听《末班渡船的钥匙》](../../../foley-room--62de97--p14/evidence/ferry/master.wav)，再延长开门声，对照后续四个动作如何移动。想看研究依据，可以从[志愿顺位的两个相反例子](../../../roster-rank--62de97--p04/evidence/rank-witnesses.json)开始。

![四项研究的实验结果](figures/research-results.png)

| 槽位 | 作品与源码 | 类别 | 机制或实测结果 | 体验与证据 | 审查 |
|---|---|---|---|---|---|
| P01 | [缓冲装箱](../../../buffer-bin--62de97--p01/) | 研究 | 720 条试验，40 份互补流最优证书；B=8 平均少用 0.175–0.450 箱，部分输入反而多用。 | [演示](../../../buffer-bin--62de97--p01/evidence/budget-tradeoffs.csv) | [复验](../../../buffer-bin--62de97--p01/reviews/P01-final.md) |
| P02 | [等候的代价](../../../headway-lens--62de97--p02/) | 研究 | 144 组主实验。簇状示例的旧表乘客达 3/8 时平均收益消失，此时 5/16 等得更久。 | [演示](../../../headway-lens--62de97--p02/evidence/mixed.csv) | [复验](../../../headway-lens--62de97--p02/reviews/P02-final.md) |
| P03 | [逗差格](../../../comma-grid--62de97--p03/) | 研究 | 逐一核算 72 个等分数，71 对相邻取值中 34 对最坏误差回升。 | [演示](../../../comma-grid--62de97--p03/evidence/sensitivity.json) | [复验](../../../comma-grid--62de97--p03/reviews/P03-final.md) |
| P04 | [志愿顺位](../../../roster-rank--62de97--p04/) | 研究 | 1,920 组配对试次。给出同覆盖可保留首选的反例，也构造了满配必须牺牲首选的链。 | [演示](../../../roster-rank--62de97--p04/evidence/rank-witnesses.json) | [复验](../../../roster-rank--62de97--p04/reviews/P04-final.md) |
| P05 | [时区转场审计](../../../tzif-inspect--62de97--p05/) | 实用软件 | 与系统库比对 486 个时区文件、44,840 个边界时差值；可报告两版文件的转场增删与改变。 | [演示](../../../tzif-inspect--62de97--p05/evidence/revision.json) | [复验](../../../tzif-inspect--62de97--p05/reviews/P05-final.md) |
| P06 | [轨迹分享裁剪器](../../../trail-veil--62de97--p06/) | 实用软件 | 6 点样例拆成 3 条轨迹；可复查两个圆外端点之间的整条边是否进入保护区。 | [演示](../../../trail-veil--62de97--p06/evidence/shared.gpx) | [复验](../../../trail-veil--62de97--p06/reviews/P06-final.md) |
| P07 | [只发布忙时](../../../busy-veil--62de97--p07/) | 实用软件 | 跨时区事件合为 14:00–16:30 UTC，可向外按时间格取整并核对跨夏令时时长。 | [演示](../../../busy-veil--62de97--p07/examples/shared.ics) | [复验](../../../busy-veil--62de97--p07/reviews/P07-final.md) |
| P08 | [静态库成员架](../../../ar-shelf--62de97--p08/) | 实用软件 | 从同名 entry.o 中定位第二个实例，与 GNU ar xN 字节一致；复检可定位单字节更改。 | [演示](../../../ar-shelf--62de97--p08/evidence/pick-verify.txt) | [复验](../../../ar-shelf--62de97--p08/reviews/P08-final.md) |
| P09 | [潮汐档案庭](../../../tide-testimony--62de97--p09/) | 游戏 | 三案庭审可保存；84 案枚举检查唯一可驳证言。判后可逐份撤证观察反例。 | [演示](../../../tide-testimony--62de97--p09/evidence/selective.txt) | [复验](../../../tide-testimony--62de97--p09/reviews/P09-final.md) |
| P10 | [地形之声](../../../passage-altitude--62de97--p10/) | 艺术 | 12 秒原创立体声，三个地标的原始帧与逐个试听位置可对照。 | [演示](../../../passage-altitude--62de97--p10/examples/evening/journey.wav) | [复验](../../../passage-altitude--62de97--p10/reviews/P10-final.md) |
| P11 | [夜间接线员](../../../exchange-night--62de97--p11/) | 游戏 | 两个剧本。改变第一分钟接线后，同班表从 22 分降至 20 分，交班结果与独立重玩相符。 | [演示](../../../exchange-night--62de97--p11/evidence/branch.txt) | [复验](../../../exchange-night--62de97--p11/reviews/P11-final.md) |
| P12 | [三方稿本合并](../../../margin-merge--62de97--p12/) | 基础系统 | 3,375 组三稿的重构校验；手工修改保留原始换行，输入变更时拒绝旧裁决计划。 | [演示](../../../margin-merge--62de97--p12/evidence/manual.txt) | [复验](../../../margin-merge--62de97--p12/reviews/P12-final.md) |
| P13 | [归档建议台](../../../folder-vote--62de97--p13/) | AI 工作流 | 54 条合成路径留组评估，默认建议 31 条且均命中；统一前缀压力场景中 43 条仅 18 条正确。 | [演示](../../../folder-vote--62de97--p13/evidence/stress.json) | [复验](../../../folder-vote--62de97--p13/reviews/P13-final.md) |
| P14 | [无声放映](../../../foley-room--62de97--p14/) | 创作工具 | 两部原创声剧可编辑、独奏与分轨。9/6 轨重组逐样本误差均至多 1 个 PCM16 量化单位。 | [演示](../../../foley-room--62de97--p14/evidence/ferry/master.wav) | [复验](../../../foley-room--62de97--p14/reviews/P14-final.md) |
| P15 | [组合分片册](../../../choose-atlas--62de97--p15/) | 基础系统 | 七片合计 84 行与独立枚举一致，可核验断点、缺片、重片和有序母集身份。 | [演示](../../../choose-atlas--62de97--p15/evidence/combined-demo.txt) | [复验](../../../choose-atlas--62de97--p15/reviews/P15-final.md) |
| P16 | [回廊信使](../../../echo-courier--62de97--p16/) | 游戏 | 四章在桌面键盘和模拟触屏均通关，支持回放、撤销、刷新恢复，检查 320 像素窄屏。 | [演示](../../../echo-courier--62de97--p16/evidence/desktop-v3.png) | [复验](../../../echo-courier--62de97--p16/reviews/P16-final.md) |

## 运行与版本

Linux 工作机使用 Python 3.12、Node、Chromium、FFmpeg、GNU binutils 和 SQLite。多数项目只用 Python 标准库。地形声景需要 NumPy，研究独立核对脚本还使用 SciPy；各项目 README 标有实际依赖与命令。[全批复验脚本](verify.py) · [运行原始记录](test-results.txt) · [研究独立数值对照](research-oracles.py)

| 项目 | 运行示例 | 受审代码提交 |
|---|---|---|
| P01 | `python lab.py pack demo.json --capacity 10 --batch 4 --exact` | [8b9ddfc95](https://github.com/juglanshutao-sudo/codex-random/commit/8b9ddfc95ec0d3cc956e8ed498fb1803d3360148) |
| P02 | `python mixture.py --scan 12` | [a32eaf9cc](https://github.com/juglanshutao-sudo/codex-random/commit/a32eaf9cca0a6632a07a0d502ef039813d5b88bf) |
| P03 | `python grid.py inspect 22` | [2ffedc9ab](https://github.com/juglanshutao-sudo/codex-random/commit/2ffedc9ab6792ae2e9cbfc36a6ac86d5d8c117d4) |
| P04 | `python roster.py examples/clinic.json --order examples/priority.json` | [6621013a1](https://github.com/juglanshutao-sudo/codex-random/commit/6621013a11086633172990f922efb69d8bd4bf13) |
| P05 | `python tzif.py examples/Example/Harbour --json` | [72503aaaa](https://github.com/juglanshutao-sudo/codex-random/commit/72503aaaa15725fb5d028e3f3ed0f031c7f9e81f) |
| P06 | `python trailveil.py examples/fieldwalk.gpx shared.gpx --zones-file examples/demo-zones.json` | [72503aaaa](https://github.com/juglanshutao-sudo/codex-random/commit/72503aaaa15725fb5d028e3f3ed0f031c7f9e81f) |
| P07 | `python busyveil.py examples/team.ics public.ics --from 20261102T140000Z --until 20261102T180000Z` | [72503aaaa](https://github.com/juglanshutao-sudo/codex-random/commit/72503aaaa15725fb5d028e3f3ed0f031c7f9e81f) |
| P08 | `python demo.py` | [ceaeb2d3e](https://github.com/juglanshutao-sudo/codex-random/commit/ceaeb2d3ed05b1079e2f0b412a9144acfd26b992) |
| P09 | `python court.py --seed 7` | [0b8879ffa](https://github.com/juglanshutao-sudo/codex-random/commit/0b8879ffab13dc2ea862e4859da87b43860e8e0a) |
| P10 | `python passage.py mountain --profile examples/shoulder.csv --seconds 12 --relief 35 --audition 1 3` | [ceaeb2d3e](https://github.com/juglanshutao-sudo/codex-random/commit/ceaeb2d3ed05b1079e2f0b412a9144acfd26b992) |
| P11 | `python exchange.py --story snow --seed 17` | [0fee57727](https://github.com/juglanshutao-sudo/codex-random/commit/0fee5772764a9f393dc73d7c8b183164b1c349b2) |
| P12 | `python merge.py examples/base.txt examples/left.txt examples/right.txt --plan examples/plan.json` | [6621013a1](https://github.com/juglanshutao-sudo/codex-random/commit/6621013a11086633172990f922efb69d8bd4bf13) |
| P13 | `python folder_vote.py evaluate examples/labelled.json heldout.json` | [59c93cebb](https://github.com/juglanshutao-sudo/codex-random/commit/59c93cebbf6ddcf6737f3fe6d5169892745837af) |
| P14 | `python foley.py scores/last-key.json take-01` | [ceaeb2d3e](https://github.com/juglanshutao-sudo/codex-random/commit/ceaeb2d3ed05b1079e2f0b412a9144acfd26b992) |
| P15 | `python atlas.py unrank 8 3 41` | [0fee57727](https://github.com/juglanshutao-sudo/codex-random/commit/0fee5772764a9f393dc73d7c8b183164b1c349b2) |
| P16 | `python -m http.server 8765 --bind 127.0.0.1` | [ceaeb2d3e](https://github.com/juglanshutao-sudo/codex-random/commit/ceaeb2d3ed05b1079e2f0b412a9144acfd26b992) |

## 审查与适用范围

16 个原始负责人分别为 /root/p01 至 /root/p16，实际最高并发为主智能体加六个子任务。四个研究项目各由 literature、method、reproduce 首审，普通项目每项至少一名独立初审。回廊信使另有截图盲审。共 25 份初审、16 份最终复验，报告及版本都在各项目 reviews/ 下。项目元数据列出开发助手与复验者。宿主恢复后沿用原批次、工作树和登记序号，按已保存的证据接续。

P05–P08 依据 IANA/GNU 等工具文档、Strava 的位置隐私工作流和 Google Calendar 的忙闲共享选项计入需求配额。四项研究基于声明的数学模型或合成样本。归档模型的分类率来自合成清单，声景和声剧验证了实际解码、时间与声道数据，未进行真人辨听试验。移动操作使用 Chromium 触屏模拟。未进行外部部署或实体硬件试验。

本批共同比对先到选题后才立项；登记事务序号为 273–288。根目录统一索引从当前交付分支的全部可收录项目重新生成。[启动与查重依据](launch.md) · [共享登记](https://github.com/juglanshutao-sudo/codex-random/tree/lab/coordination/registry/20261201-62de97) · [全仓库作品索引](../../catalog/README.md)
