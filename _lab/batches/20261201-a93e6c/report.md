# 16 个可运行的作品与实验

批次 `20261201-a93e6c` 已验收 16/16 项，覆盖 A–G 七类。P01–P04 为 4 项探索实验，均由三位独立评审者分别核查。P05、P06、P07、P08、P11、P13 共 6 项按公开的原始问题或行业工作流程计入需求配额。其余项目按自己的创作、游戏或工程目标验收。

## 先体验三项

- **玩一盘 Seed Circuit。** 先在推演面板选播种起点，再把预测与实际八轮订单逐轮对照。[下载游戏](downloads/seed-circuit.zip)
- **看《齿间盐》。** 留意第 21 秒钥匙离场后的一点铜色，末镜的盐字从它碰到的横笔长出。[播放 27 秒成片](../../../type-tide--a93e6c--p15/film/salt-in-the-teeth.mp4)
- **复算 Cellar Heat。** 在相同的 18 组墙体上改变容差，就能看见单热容近似的适用范围怎样变化。[方法、数据与命令](../../../cellar-heat--a93e6c--p02/README.md)

| Seed Circuit 的播种棋盘 | 《齿间盐》的抽帧海报 | Cellar Heat 的扫频数据 |
|---|---|---|
| ![实际对局棋盘](../../../seed-circuit--a93e6c--p09/evidence/desktop-v3.png) | ![从实际成片提取的海报](../../../type-tide--a93e6c--p15/film/ebb-poster.jpg) | ![频响与容差计数](../../../cellar-heat--a93e6c--p02/evidence/v3/phase-and-thresholds.png) |

五个 ZIP 都是可离线运行的浏览器版。下载并解压，在解压目录运行 `python3 -m http.server 8000 --bind 127.0.0.1`，再打开 `http://127.0.0.1:8000/`。五份压缩包均在本机回环 HTTP 环境做过[解压操作测试](verification/offline-editions.txt)。影片可直接播放。命令行项目与实验的安装依赖、示例和输入范围见各自首页。

说明书的 A–G 分类分别为 A 视觉与交互作品，B 完整游戏，C 实用软件，D 创作工具，E AI 工作流，F 工程与科研，G 基础系统。

| 槽位 | 源码与说明 | 类别 | 结果 | 可以体验或复算什么 | 入口 |
|---|---|---|---|---|---|
| P01 | [Interval Forge](../../../interval-forge--a93e6c--p01/) | G | V3 已验收 | 比较三种半开区间连接。SQLite 逐对核对，三次各 162 项计时；宽窗下 10% 优势的假设未成立。 | [演示](../../../interval-forge--a93e6c--p01/README.md) · [证据](../../../interval-forge--a93e6c--p01/evidence/v3-verification.txt) · [评审](../../../interval-forge--a93e6c--p01/docs/reviews/README.md) |
| P02 | [Cellar Heat](../../../cellar-heat--a93e6c--p02/) | F | V3 已验收 | 以连续解、有限体积与单热容互校。18 组墙体中有 6 组同时满足 10% 振幅与 2% 周期峰时容差，另核对了 164 个频率。 | [演示](../../../cellar-heat--a93e6c--p02/evidence/v3/phase-and-thresholds.png) · [证据](../../../cellar-heat--a93e6c--p02/docs/iterations.md) · [评审](../../../cellar-heat--a93e6c--p02/docs/reviews/README.md) |
| P03 | [Quorum Dice](../../../quorum-dice--a93e6c--p03/) | F | V3 已验收 | 用吸收态递推比较无放回抽样的查看日程。将单次阈值沿用到逐张查看，误报率为 6.68153%，超过目标 5%。 | [演示](../../../quorum-dice--a93e6c--p03/evidence/first-hits.png) · [证据](../../../quorum-dice--a93e6c--p03/evidence/verification-v3.txt) · [评审](../../../quorum-dice--a93e6c--p03/docs/reviews/README.md) |
| P04 | [Pitch Ledger](../../../pitch-ledger--a93e6c--p04/) | F | V3 已验收 | 对同段音频比较三种周期选取规则。三种子共 1,116 条读数；一个条件下早取相近峰使正确数从 12/30 升至 30/30，在弱奇次谐波组则降至 0/15。 | [演示](../../../pitch-ledger--a93e6c--p04/evidence/sensitivity.md) · [证据](../../../pitch-ledger--a93e6c--p04/evidence/sensitivity.md) · [评审](../../../pitch-ledger--a93e6c--p04/docs/reviews/README.md) |
| P05 | [Glaze Balance](../../../glaze-balance--a93e6c--p05/) | C | V3 已验收 | 将原料换批引起的 SiO₂ UMF 变化 +0.26014，分解为成分 +0.09770 和熔剂归一化 +0.16244；与独立十进制复算一致。 | [演示](../../../glaze-balance--a93e6c--p05/evidence/v3-comparison.txt) · [证据](../../../glaze-balance--a93e6c--p05/evidence/v3-tests.txt) · [评审](../../../glaze-balance--a93e6c--p05/docs/reviews/README.md) |
| P06 | [Calendar Fold](../../../calendar-fold--a93e6c--p06/) | C | V3 已验收 | 比较两种换钟策略下同班次的 UTC 实例。纽约班次延后后与伦敦交接新增 15 分钟重叠；历史 30 秒交叠及 ICS/CSV 往返均已验。 | [演示](../../../calendar-fold--a93e6c--p06/evidence/v3-policy.txt) · [证据](../../../calendar-fold--a93e6c--p06/evidence/v3-tests.txt) · [评审](../../../calendar-fold--a93e6c--p06/docs/reviews/README.md) |
| P07 | [Sieve Passport](../../../sieve-passport--a93e6c--p07/) | C | V3.2 已验收 | 从逐筛和底盘去皮称量推回通过曲线，能从 D50 跳至两个依据点。核对两张公开样表，并完成 128 层大报告读写。 | [下载](downloads/sieve-passport.zip) · [证据](../../../sieve-passport--a93e6c--p07/evidence/v3.2/verification.txt) · [评审](../../../sieve-passport--a93e6c--p07/docs/reviews/README.md) |
| P08 | [CF Lens](../../../cf-lens--a93e6c--p08/) | C | V3 已验收 | 先在 NetCDF 原码域判断缺测，再缩放并签出可复查的样点报告。独立扫描实际 3,869,000 个气温格点，篡改报告可检出。 | [演示](../../../cf-lens--a93e6c--p08/README.md) · [证据](../../../cf-lens--a93e6c--p08/evidence/v3-air-verification.json) · [评审](../../../cf-lens--a93e6c--p08/docs/reviews/README.md) |
| P09 | [Seed Circuit](../../../seed-circuit--a93e6c--p09/) | B | V3 已验收 | 播种、末粒收获与交付订单连成八轮。推演只读取公开信息；同种交换先后手的 48 局中，双层策略 36 胜、2 平、10 负。 | [下载](downloads/seed-circuit.zip) · [证据](../../../seed-circuit--a93e6c--p09/evidence/browser-v3.json) · [评审](../../../seed-circuit--a93e6c--p09/docs/reviews/README.md) |
| P10 | [Vein Garden](../../../vein-garden--a93e6c--p10/) | A | V3 已验收 | 在生长中的叶脉局部投放养分，与同种同帧的原生叶片叠印。第 38 帧首次分岔，第 75 帧两版分别有 119 和 45 段独有线段。 | [下载](downloads/vein-garden.zip) · [证据](../../../vein-garden--a93e6c--p10/evidence/v3/desktop.png) · [评审](../../../vein-garden--a93e6c--p10/docs/reviews/README.md) |
| P11 | [Sprite Quilt](../../../sprite-quilt--a93e6c--p11/) | D | V3 已验收 | 裁边、合并重复图块并恢复像素与帧时长。对 1,472 个曾误拒的合法帧时长重新编码，独立逐帧检查通过。 | [演示](../../../sprite-quilt--a93e6c--p11/example/compiled/preview.png) · [证据](../../../sprite-quilt--a93e6c--p11/evidence/v3-edges.txt) · [评审](../../../sprite-quilt--a93e6c--p11/docs/reviews/README.md) |
| P12 | [Ink Neighbor](../../../ink-neighbor--a93e6c--p12/) | E | V3 已验收 | 给手写数字加拒答阈值，逐格查看像素贡献。相同门槛下两种模型均回答 319 张干净图，线性模型错 6 张、1-NN 错 1 张。 | [下载](downloads/ink-neighbor.zip) · [证据](../../../ink-neighbor--a93e6c--p12/evidence/v3/paired-metrics.json) · [评审](../../../ink-neighbor--a93e6c--p12/docs/reviews/README.md) |
| P13 | [Unit Forge](../../../unit-forge--a93e6c--p13/) | G | V3 已验收 | 把绝对温度、温差和单位写进可执行的精确等式。DOE 热水算例复得约 11.74 kW，错误单位或温标类型能定位到表达式。 | [演示](../../../unit-forge--a93e6c--p13/evidence/v3-contract.txt) · [证据](../../../unit-forge--a93e6c--p13/evidence/v3-verification.txt) · [评审](../../../unit-forge--a93e6c--p13/docs/reviews/README.md) |
| P14 | [Deadline Glass](../../../deadline-glass--a93e6c--p14/) | F | V3 已验收 | 比较单核 EDF 和固定优先级的逐作业账单。回归样例在时刻 4 首次失约，到时刻 5 才出现需求 7、容量 5 的过载证据。 | [演示](../../../deadline-glass--a93e6c--p14/evidence/review-fp-h13.json) · [证据](../../../deadline-glass--a93e6c--p14/evidence/v3-verification.txt) · [评审](../../../deadline-glass--a93e6c--p14/docs/reviews/README.md) |
| P15 | [Type Tide](../../../type-tide--a93e6c--p15/) | A | V3 已验收 | 27 秒版画诗让门字的一点随退潮落入钥匙，再长成盐字。交付 H.264 成片；同机独立重印两次，全部 648 帧与发行片一致。 | [演示](../../../type-tide--a93e6c--p15/film/salt-in-the-teeth.mp4) · [证据](../../../type-tide--a93e6c--p15/evidence/v3/handoff.jpg) · [评审](../../../type-tide--a93e6c--p15/docs/reviews/README.md) |
| P16 | [Graft Table](../../../graft-table--a93e6c--p16/) | B | V3.1 已验收 | 选骰、转枝和每季签约共同决定果园收益。40 个同种对局的两条路线取得 28 胜、10 负、2 平；同一 IndexedDB 事务比较并保存版本，18 轮独立双标签实玩每轮只接受一手。 | [下载](downloads/graft-table.zip) · [证据](../../../graft-table--a93e6c--p16/evidence/v3/transfer.json) · [评审](../../../graft-table--a93e6c--p16/docs/reviews/README.md) |

## 来源、团队与验收范围

六项需求证据分别来自陶艺师实测长石换批、Opsgenie 值班者的换钟问题、交通部门筛分记录规程、SciPy 缺测码回归、动画导出工具的帧信息需求，以及美国能源部热水器选型算例。具体来源保存在各项目 `project.json` 的 `demand_sources` 及立项材料。这里没有按下载量、用户访谈数或节省工时计算采用率。

主智能体先从 63 项已存项目提取机制，再检查同时开工团队的共同登记。避开先登记的同类题目后，以同一事务取得序号 65 至 80。16 位负责人分别承担一个项目。宿主同时允许主智能体与 6 个子智能体运行。开发、独立初审、修正与复验均分波派发。5 位普通评审者分担 12 个项目，另 3 位研究评审者分别承担 4 项研究的不同职责。合计 24 份逐项目独立终审，覆盖 41 个基础角色任务。P05、P06、P11、P13 的后两轮由主智能体协作实现，并由原作者复跑接受。研究立项时点可证范围、探索结论未达门槛的案例和修订过程都保留在对应评审中。

研究数字来自合成样本、公开数据或模型，适用范围见每份报告。P12 的配对比较使用已经查看过的测试集。两款游戏的胜负统计来自列明的启发式对局。浏览器验收在 Linux Chromium 上覆盖桌面、窄屏和触屏模拟。影片重印一致性限于记录的本机编码栈。

## 独立复跑与恢复

源码、固定输入、作者证据和项目依赖清单都在对应项目目录。批次回归从各项记录的 Git 树解包至不同临时目录，按元数据中的命令运行。需要 Git、Python 3.12、Node、Chromium、Playwright、FFmpeg，以及各 README 的科学计算或图像依赖。

```sh
python3 _lab/batches/20261201-a93e6c/check_release.py
python3 _lab/batches/20261201-a93e6c/verify_projects.py P03 P08
python3 _lab/batches/20261201-a93e6c/build_downloads.py --check
python3 _lab/batches/20261201-a93e6c/check_downloads.py
```

省略槽位可复跑全批。在并发推进的仓库中，如需重建确切交付版本，请检出保存回执标明的默认分支提交。下表的源码提交与评审提交有时不同；发布检查逐项比较两棵 Git 树，允许追加元数据和评审原件，要求其余项目内容完全一致。

| 槽位 | 负责人 | 源码提交 | 终审者 | 批次回归 |
|---|---|---|---|---|
| P01 | /root/p01 | [1765d224ff](https://github.com/juglanshutao-sudo/codex-random/commit/1765d224ff3e30454f2b5b1b9c2dd2c7e25abae8) | /root/research_sources、/root/research_methods、/root/research_repro | [复跑原始输出](verification/P01.txt) |
| P02 | /root/p02 | [ba1cfdb051](https://github.com/juglanshutao-sudo/codex-random/commit/ba1cfdb0518f93a053353281649110ea3180b521) | /root/research_sources、/root/research_methods、/root/research_repro | [复跑原始输出](verification/P02.txt) |
| P03 | /root/p03 | [ff629eefc0](https://github.com/juglanshutao-sudo/codex-random/commit/ff629eefc091019cf0058508bb37de7a0675ed7b) | /root/research_sources、/root/research_methods、/root/research_repro | [复跑原始输出](verification/P03.txt) |
| P04 | /root/p04 | [7873ac902a](https://github.com/juglanshutao-sudo/codex-random/commit/7873ac902a6914818489aa81cd0b91e7ac5ab6be) | /root/research_sources、/root/research_methods、/root/research_repro | [复跑原始输出](verification/P04.txt) |
| P05 | /root/p05 | [747a4df093](https://github.com/juglanshutao-sudo/codex-random/commit/747a4df09395b5f285e7e752f404a2e52ac244fb) | /root/review_tools | [复跑原始输出](verification/P05.txt) |
| P06 | /root/p06 | [e6b1382af8](https://github.com/juglanshutao-sudo/codex-random/commit/e6b1382af87cac414c7d0d36cbaad286db2e187a) | /root/review_tools | [复跑原始输出](verification/P06.txt) |
| P07 | /root/p07 | [f58d94dff8](https://github.com/juglanshutao-sudo/codex-random/commit/f58d94dff8777ed92d8949ba27da67be69f043f2) | /root/visual_a | [复跑原始输出](verification/P07.txt) |
| P08 | /root/p08 | [f3acc51b60](https://github.com/juglanshutao-sudo/codex-random/commit/f3acc51b6072461c028a220166e521252b306ae3) | /root/review_tools | [复跑原始输出](verification/P08.txt) |
| P09 | /root/p09 | [f3acc51b60](https://github.com/juglanshutao-sudo/codex-random/commit/f3acc51b6072461c028a220166e521252b306ae3) | /root/visual_a | [复跑原始输出](verification/P09.txt) |
| P10 | /root/p10 | [3767496048](https://github.com/juglanshutao-sudo/codex-random/commit/3767496048182aa7f4aa88e3e286e2ca3dd2beb7) | /root/visual_b | [复跑原始输出](verification/P10.txt) |
| P11 | /root/p11 | [2f17d6db38](https://github.com/juglanshutao-sudo/codex-random/commit/2f17d6db3852e349772438cf938545712cd26be5) | /root/review_runtime | [复跑原始输出](verification/P11.txt) |
| P12 | /root/p12 | [3767496048](https://github.com/juglanshutao-sudo/codex-random/commit/3767496048182aa7f4aa88e3e286e2ca3dd2beb7) | /root/visual_b | [复跑原始输出](verification/P12.txt) |
| P13 | /root/p13 | [0ada8a9f5e](https://github.com/juglanshutao-sudo/codex-random/commit/0ada8a9f5e5b9891192e85f504e6509d2b28e8b6) | /root/review_runtime | [复跑原始输出](verification/P13.txt) |
| P14 | /root/p14 | [e85730127f](https://github.com/juglanshutao-sudo/codex-random/commit/e85730127f3029986a3fda0f5f3e0ec0fadcfea2) | /root/review_runtime | [复跑原始输出](verification/P14.txt) |
| P15 | /root/p15 | [18975e72b9](https://github.com/juglanshutao-sudo/codex-random/commit/18975e72b98a4f40a439850be8627bcd2831e0d4) | /root/visual_c | [复跑原始输出](verification/P15.txt) |
| P16 | /root/p16 | [bf8320526e](https://github.com/juglanshutao-sudo/codex-random/commit/bf8320526e6711fcfdca7a6f999106e547afa811) | /root/visual_c | [复跑原始输出](verification/P16.txt) |

[全仓分类索引](../../catalog/README.md) · [选题与开工记录](run.md) · [共同登记](https://github.com/juglanshutao-sudo/codex-random/tree/lab/coordination/registry/20261201-a93e6c)

## 远端保存回执

| 可重建的记录 | 已回读的提交 | 核对结果 |
|---|---|---|
| 批次源码、评审和发布回归 | [68b72ba7c6c1](https://github.com/juglanshutao-sudo/codex-random/commit/68b72ba7c6c189a302b69d21bfcf23e2ede496a4) | 16 份规范元数据、24 份独立终审、16 份源码复跑输出、5 个可操作下载包 |
| 默认分支首次包含全部验收成果 | [af4c8a2f1bd1](https://github.com/juglanshutao-sudo/codex-random/commit/af4c8a2f1bd19628c85db54fb7b62c234e638571) | 本批 16 个完整项目目录与发布提交一致，共同索引当时有 824 项 |
| 独立共同登记分支 | [58a71bc05f34](https://github.com/juglanshutao-sudo/codex-random/commit/58a71bc05f343f4603a43fc125cc294d50f874b2) | 序号 65–80 均为 delivered，各槽指向已核验的默认分支提交 |

本回执追加在上述首次完整保存之后，后续其他批次仍可正常推进分支。
