# 16 项作品与复验入口

批次 `20261202-856be5fa6d` 的 16 项均已通过独立复验。发布验收从干净提交执行了 53 条命令，全部成功。P01–P04 是四项探索研发；P05–P08 各以已发表的数据、规范或工作单为需求依据，独立满足四项需求配额。P09–P16 依其实际形态列出，配额没有重复计数。

**先体验**　想玩一局可从 P09 开始，走完后回看分叉点；想直接听到结果，可打开 P16 的移动声源 WAV；想核对一条研究结论，可从 P04 的 12 个候选入手，看增加哪一条史料最有价值。

项目名称通往独立源码目录，运行说明含命令和环境。网页作品可按各自说明在本地启动；浏览器截图、音频、纸样和研究图表均来自实际运行。

从批次交付包的顶层运行 `python3 -m http.server 8000 --bind 127.0.0.1`，再在浏览器打开 `http://127.0.0.1:8000/`，选择 P09、P10、P11 或 P12 的目录即可游玩。源代码和演示素材都在包内。研究实验依照各目录的依赖说明运行。

## 研究与可复现实验 · F 工程与科研

| 项目与源码 | 可以做什么，如何核对 | 运行、制品与证据 |
|---|---|---|
| F · P01 [共存线与失稳线之间](../../../miscibility-tangent--856be5--p01/) | 把两种成分的自由能、相分率和失稳边界画在同一相图上。χ=2.5 时，局部曲率判据漏掉共存区宽度的 37.05%。 | [运行](../../../miscibility-tangent--856be5--p01/README.md) · [现版相图](../../../miscibility-tangent--856be5--p01/evidence/v3/current/phase-map.png) · [独审](../../../miscibility-tangent--856be5--p01/reviews/README.md) |
| F · P02 [阶梯反转点会偏向哪里](../../../reversal-threshold--856be5--p02/) | 沿同一条模拟受试轨迹比较反转均值与似然拟合。300 条轨迹上，指定主条件下的均方根误差分别为 1.405 和 0.932。 | [运行](../../../reversal-threshold--856be5--p02/README.md) · [试次轨迹](../../../reversal-threshold--856be5--p02/demo/trace/trajectory.png) · [独审](../../../reversal-threshold--856be5--p02/reviews/README.md) |
| F · P03 [样线之外的漏检](../../../transect-shoulder--856be5--p03/) | 从与样线的垂直距离估计动物密度，再用双观察者数据校准。600 次模拟显示，两人共享漏检机会时，校准均值仍只有 24.39，设定真值为 30。 | [运行](../../../transect-shoulder--856be5--p03/README.md) · [密度比较](../../../transect-shoulder--856be5--p03/demo/study/density.png) · [独审](../../../transect-shoulder--856be5--p03/reviews/README.md) |
| F · P04 [从器型共存矩阵恢复相对年代](../../../assemblage-seriation--856be5--p04/) | 完整保留同分年代排序，并计算哪一条外部先后关系最能消除歧义。实料案例的 12 个候选可被下一次比较均分为 6 和 6。 | [运行](../../../assemblage-seriation--856be5--p04/README.md) · [下一对比较](../../../assemblage-seriation--856be5--p04/evidence/v3/next-pair.json) · [独审](../../../assemblage-seriation--856be5--p04/reviews/README.md) |

## 公开工作流中的实用软件 · C 实用独立软件

| 项目与源码 | 可以做什么，如何核对 | 运行、制品与证据 |
|---|---|---|
| C · P05 [红外相机检出历史整理器](../../../station-occasion--856be5--p05/) | 从相机部署、故障和观察记录生成逐站检出矩阵。保留没有观察机会的缺测窗；公开 camtrapR 三站的 21 个检出值和 21 个努力量均吻合。 | [运行](../../../station-occasion--856be5--p05/README.md) · [调查矩阵](../../../station-occasion--856be5--p05/evidence/wetland/history.csv) · [独审](../../../station-occasion--856be5--p05/reviews/README.md) |
| C · P06 [长途骑行检查站工作单](../../../brevet-window--856be5--p06/) | 生成检查站时窗、骑手卡和志愿者班表。复验中同一志愿者兼任两项服务，跨站冲突仍准确合计为 60 和 30 分钟。 | [运行](../../../brevet-window--856be5--p06/README.md) · [实际工作单](../../../brevet-window--856be5--p06/demo/mill-duty.txt) · [独审](../../../brevet-window--856be5--p06/reviews/README.md) |
| C · P07 [古生态花粉计数核算簿](../../../pollen-sumbook--856be5--p07/) | 对比两套花粉分母，追溯至制样、计数和批次原行。更换分母后，一个样品由缺测恢复为 80%，浓度保持不变。 | [运行](../../../pollen-sumbook--856be5--p07/README.md) · [核算示例](../../../pollen-sumbook--856be5--p07/demo/transcript.txt) · [独审](../../../pollen-sumbook--856be5--p07/reviews/README.md) |
| C · P08 [显晶岩模态计数鉴名卡](../../../plutonic-fieldcard--856be5--p08/) | 为取整后的矿物百分比求出仍可成立的 QAPF 图域，并标出跨界样本。独立线性规划核对了 510 个域判定。 | [运行](../../../plutonic-fieldcard--856be5--p08/README.md) · [取整分类图](../../../plutonic-fieldcard--856be5--p08/demo/rounding.svg) · [独审](../../../plutonic-fieldcard--856be5--p08/reviews/README.md) |

## 可玩的作品 · A 视觉与交互、B 完整游戏

| 项目与源码 | 可以做什么，如何核对 | 运行、制品与证据 |
|---|---|---|
| B · P09 [借步过街](../../../borrowed-stride--856be5--p09/) | 每手从两张步票选一张给自己，剩下的一张驱动对手；复盘可改选并预演双方最优续局。第 9 手的反事实落点与实际改走吻合。 | [运行](../../../borrowed-stride--856be5--p09/README.md) · [复盘画面](../../../borrowed-stride--856be5--p09/evidence/replay-mobile.png) · [独审](../../../borrowed-stride--856be5--p09/reviews/README.md) |
| A · P10 [倒针二重奏](../../../cue-cut-duet--856be5--p10/) | 用音门和搓碟录制双轨乐句，试听并倒转选中区段。导出的五秒单声道 WAV 能逐帧与谱面回放核对。 | [运行](../../../cue-cut-duet--856be5--p10/README.md) · [听实际导出](../../../cue-cut-duet--856be5--p10/evidence/reverse-duet.wav) · [独审](../../../cue-cut-duet--856be5--p10/reviews/README.md) |
| A · P11 [夜班词典](../../../dictionary-night-shift--856be5--p11/) | 逐词展开作者谱，将选中的词取入自己的另一份稿件，再把双稿印成诗笺。两枚纸码均可还原原稿。 | [运行](../../../dictionary-night-shift--856be5--p11/README.md) · [双稿诗笺](../../../dictionary-night-shift--856be5--p11/evidence/parallel-poem.pdf) · [独审](../../../dictionary-night-shift--856be5--p11/reviews/README.md) |
| B · P12 [只许一声](../../../one-ring-only--856be5--p12/) | 把有限敲击排列成目标回声，可从尾拍追溯原敲击，并比较不同首击的最省谱。六幕均有实玩通关记录。 | [运行](../../../one-ring-only--856be5--p12/README.md) · [最省谱对照](../../../one-ring-only--856be5--p12/evidence/alternate-scores.png) · [独审](../../../one-ring-only--856be5--p12/reviews/README.md) |

## 可验证的计算系统与声音工具 · G 基础系统、D 创作工具

| 项目与源码 | 可以做什么，如何核对 | 运行、制品与证据 |
|---|---|---|
| G · P13 [权序列等价台](../../../rational-word-witness--856be5--p13/) | 为两个有理加权自动机给出等价证书或区别词，另可精简模型并独立核验映射。复验识别七步见证，拒绝同长伪证。 | [运行](../../../rational-word-witness--856be5--p13/README.md) · [可运行演示](../../../rational-word-witness--856be5--p13/demo/run.py) · [独审](../../../rational-word-witness--856be5--p13/reviews/README.md) |
| G · P14 [Region Step](../../../region-step--856be5--p14/) | 逐微步显示 SCXML 正交区域的退出、转移、进入与内部队列。一个事件能同时恢复两个显式目标，并让第三个区域进入默认叶。 | [运行](../../../region-step--856be5--p14/README.md) · [并行回放](../../../region-step--856be5--p14/evidence/paired-targets.json) · [独审](../../../region-step--856be5--p14/reviews/README.md) |
| G · P15 [无界网覆盖树](../../../omega-marking-tree--856be5--p15/) | 用符号树与具体变迁轨迹回答 Petri 网覆盖问题。重开单根存档，无需新增采样即可对六个目标给出四项已覆盖、两项未决。 | [运行](../../../omega-marking-tree--856be5--p15/README.md) · [树与查询示例](../../../omega-marking-tree--856be5--p15/evidence/demo.txt) · [独审](../../../omega-marking-tree--856be5--p15/reviews/README.md) |
| D · P16 [Azimuth Scene](../../../azimuth-scene--856be5--p16/) | 让单声源沿水平轨迹运动，以双耳脉冲响应生成耳机音频。重新渲染后核对 13 件输入和 132,347 帧成品。 | [运行](../../../azimuth-scene--856be5--p16/README.md) · [听移动声源](../../../azimuth-scene--856be5--p16/demo/travel/stereo.wav) · [独审](../../../azimuth-scene--856be5--p16/reviews/README.md) |

## 执行与边界

本批以 create_batch 独立运行。16 个槽位各自登记负责人，项目开发、专项修订和独立评审分波进行；并发上限为一个主智能体加六个子任务。四项研究分别保留文献、方法、复现三份独立报告。公共登记、近邻比对、各项目冻结提交和复跑记录可分别核查。[实际分工](team.md) · [选题登记](selection.md) · [版本映射](progress.json) · [设计依据](designer.md) · [干净副本复跑](release-checks.json)

验收环境为 Linux、Python 3.12、Node.js 24 和 Chromium 156。触屏操作通过浏览器模拟；音频检查覆盖导出文件与数值波形，纸样检查覆盖 PDF 内容和还原码。真人听辨、实体移动设备、纸张印刷仍缺现场验证。四项研究的材料模型、心理物理模拟、种群模拟与年代候选分别受各自协议限制。真实材料性能、真人阈值、野外密度和绝对年代均需要外部测量。

P08 的普通写入失败可恢复，但双文件发布在断电时仍可能留下需恢复的暂存内容。P12 可迁移旧存档的最后一份草稿；旧版本曾经覆盖的更早快照无法从该档恢复。

## 保存与来源

本批按仓库 4.1 说明书的 create_batch 模式启动，使用独立分支 `batch/20261202-856be5fa6d`。按项目列出的被审代码提交见 [progress.json](progress.json)。完成登记中的 delivery 字段记录主分支合入提交、项目代码及证据位置。[共同登记记录](https://github.com/juglanshutao-sudo/codex-random/tree/lab/coordination/registry/20261202-856be5fa6d) · [仓库公共索引](https://github.com/juglanshutao-sudo/codex-random/blob/main/_lab/catalog/README.md)

四款网页采用本批开工时实读的 Wish 设计分支。其余作品按文件、程序或实验的实际使用方式交付。各项目目录内附源码、依赖、适用范围和许可证；引用的公开数据与第三方组件以各自来源的说明为准。
