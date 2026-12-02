# 批次 20261201-7f42d6a9

## 登记回执

规范登记分支在提交 [303e058](https://github.com/juglanshutao-sudo/codex-random/tree/303e0586a4ca26ce331d4f6aa68608c3780433b1/registry/20261201-7f42d6a9) 接纳了 P01–P16，登记序号为 1090–1105。普通推送曾被并发写入拒绝。重新读取并对照新机制后，跨批重复的渗流连通、观测时隙消歧、动态工作簿和字体覆盖方向分别退出。登记中的题目和路径为本批依据。

## 选题与资料

四份发现记录保存原候选、需求及参照。候选文档的“拟选”与“备选”描述研究当时的判断，最终归属见下表。四项探索检验模拟条件下的命题。P05–P08 有公开工作流或用户记录作为需求依据。P15 是带验证证书的数学系统。资料核查、角色派发和登记序号均不计入成品数。

[科学计算](research.md) · [需求与制作流程](demand.md) · [创作候选](creative.md) · [系统研究](systems.md)

## 项目与执行入口

本次清单已有 16/16 项通过研发验收和独立复验，其中探索 4 项、按原定需求配额计 4 项。类别沿用说明书：A 视觉与交互作品，B 完整游戏，C 实用独立软件，D 创作工具，F 工程与科研，G 基础系统。

| 槽位 | 项目与源码 | 类别 | 独特机制 | 体验与实测结果 | 状态 | 交付及复验 |
|---|---|---|---|---|---|---|
| P01 | [光子停表 · Photon Stop](../../../photon-stop--7f42--p01/README.md) | F | 计数二项抽稀、盲留出泊松偏差和 Richardson–Lucy 迭代，在失配模糊核下比较停点 | 用同一份低光计数比较迭代停止准则，匹配核宽时预设的 5% 改善未达成。 | 已通过 | [体验](../../../photon-stop--7f42--p01/README.md) · [证据](../../../photon-stop--7f42--p01/evidence/main/summary.json) · [评审](../../../photon-stop--7f42--p01/reviews/README.md) |
| P02 | [车流记忆 · Jam Memory](../../../jam-memory--7f42--p02/README.md) | F | 在周期路上用慢启动和标准同步更新做成对运行，对照相同车数的自由与聚簇初值 | 两个环长各补 4,096 个种子后，稀有持续拥堵仍未推高平均差至 0.05。 | 已通过 | [体验](../../../jam-memory--7f42--p02/results/memory.png) · [证据](../../../jam-memory--7f42--p02/results/result.json) · [评审](../../../jam-memory--7f42--p02/reviews/README.md) |
| P03 | [八度轨 · Octave Rails](../../../octave-rails--7f42--p03/README.md) | F | 用非谐性部分频率模型比较十二平均律、二对一与多泛音拍频折衷，留出泛音对测试泛化 | 试听伸展八度并查看失谐曲线，18 个预设条件中仅 9 个达标，门槛为 12 个。 | 已通过 | [体验](../../../octave-rails--7f42--p03/evidence/pair-4.wav) · [证据](../../../octave-rails--7f42--p03/evidence/summary.json) · [评审](../../../octave-rails--7f42--p03/reviews/README.md) |
| P04 | [纹理偏角 · Grain Direction](../../../grain-direction--7f42--p04/README.md) | F | 正方和各向异性长方分层抖动，使用正弦的解析像素积分量化方向失配 | 与解析积分对照，可区分固定偏角和均匀方向误差两种不同的优势翻转。 | 已通过 | [体验](../../../grain-direction--7f42--p04/results/holdout.png) · [证据](../../../grain-direction--7f42--p04/results/population-crossings.json) · [评审](../../../grain-direction--7f42--p04/reviews/README.md) |
| P05 | [声场交班单 · Take Roll](../../../take-roll--7f42--p05/README.md) | C | 在 RIFF 块中解析 iXML 与 bext，展开多轨元数据并标记冲突和缺项 | 双机同名录音仍可分辨；从每一条现场备注和展开声道回查 iXML 来源。 | 已通过 | [体验](../../../take-roll--7f42--p05/examples/report/clips.csv) · [证据](../../../take-roll--7f42--p05/evidence/v3-tests.txt) · [评审](../../../take-roll--7f42--p05/reviews/README.md) |
| P06 | [曝光包围清单 · Bracket Manifest](../../../bracket-manifest--7f42--p06/README.md) | C | 按相机隔离和 EXIF 偏移证据重建包围序列、保留缺帧与同刻歧义 | 按机身隔离曝光组，缺帧、重复和容差边界均可回查到输入照片。 | 已通过 | [体验](../../../bracket-manifest--7f42--p06/evidence/manifest.json) · [证据](../../../bracket-manifest--7f42--p06/evidence/v3-tests.txt) · [评审](../../../bracket-manifest--7f42--p06/reviews/README.md) |
| P07 | [断迹簿 · Trace Breaks](../../../trace-breaks--7f42--p07/README.md) | C | 对 GPX 轨迹段做时间和球面距离连续性检查，保留扩展和非轨迹对象 | 104 个实测轨迹点可先审查再切段，重开导出检查点的原始顺序和扩展。 | 已通过 | [体验](../../../trace-breaks--7f42--p07/evidence/drive-both.json) · [证据](../../../trace-breaks--7f42--p07/evidence/v3-tests.txt) · [评审](../../../trace-breaks--7f42--p07/reviews/README.md) |
| P08 | [经纬提综单 · Loom Lift](../../../loom-lift--7f42--p08/README.md) | D | 解析穿综、绑脚与踏盘，展开升降梭口并定位经纬浮长 | 同一交叉点可从纸单定位回穿综、踏盘、系结和提综记录；24×24 外部织谱逐格核对。 | 已通过 | [体验](../../../loom-lift--7f42--p08/examples/packet/pick-sheet.pdf) · [证据](../../../loom-lift--7f42--p08/evidence/v3-check.txt) · [评审](../../../loom-lift--7f42--p08/reviews/README.md) |
| P09 | [静水泊地 · Stillwater Moorings](../../../stillwater-moorings--7f42--p09/README.md) | B | 交替潮汐驱移与系泊动作，离散状态求解器验证可达性和解长 | 六张航图可逐回合试航、撤销和复盘，最短解分别为 5、9、7、15、16、19 步。 | 已通过 | [体验](../../../stillwater-moorings--7f42--p09/index.html) · [证据](../../../stillwater-moorings--7f42--p09/evidence/browser.json) · [评审](../../../stillwater-moorings--7f42--p09/reviews/README.md) |
| P10 | [开口字样 · Meter Type](../../../meter-type--7f42--p10/README.md) | A | 兼容轮廓母版插值，生成可在排印软件中使用的可变展示字体 | 安装 TTF 后调 APER 轴，或对照网页和两页嵌字 PDF；同一数字在四档开口有不同轮廓。 | 已通过 | [体验](../../../meter-type--7f42--p10/index.html) · [证据](../../../meter-type--7f42--p10/evidence/v3-font.txt) · [评审](../../../meter-type--7f42--p10/reviews/README.md) |
| P11 | [楼有一张嘴 · Carrier Letters](../../../carrier-letters--7f42--p11/README.md) | A | 分析原作朗诵的多频带包络，向原创载波移植节律与发音谱，编排可重放的分节转场 | 在电梯、雨槽和通风管三个场景中听载波传递原诗，另附干声、载波、合成声对听。 | 已通过 | [体验](../../../carrier-letters--7f42--p11/release/captioned.mp4) · [证据](../../../carrier-letters--7f42--p11/evidence/playback-v3.json) · [评审](../../../carrier-letters--7f42--p11/reviews/README.md) |
| P12 | [第九只信封 · The Ninth Envelope](../../../ninth-envelope--7f42--p12/README.md) | B | 物证路由改变各角色掌握的事实、证词与结局 | 四件原物可交给不同证人，81 条路线与四个结局构成 108 个合法组合，还可从封存回执分叉。 | 已通过 | [体验](../../../ninth-envelope--7f42--p12/index.html) · [证据](../../../ninth-envelope--7f42--p12/evidence/browser.json) · [评审](../../../ninth-envelope--7f42--p12/reviews/README.md) |
| P13 | [迁移见证 · SuiteShift](../../../suite-shift--7f42--p13/README.md) | G | 处理声明范围内的 Debian 依赖、冲突和版本排序，以穷举小迁移集给出子集极小失败见证 | 用真实 Debian 索引定位单包升级引起的破坏，能导出混合仓库供 Dose 独立重放。 | 已通过 | [体验](../../../suite-shift--7f42--p13/evidence/paired-libraries.json) · [证据](../../../suite-shift--7f42--p13/evidence/summary.json) · [评审](../../../suite-shift--7f42--p13/reviews/README.md) |
| P14 | [实根证书 · RootBox](../../../root-box--7f42--p14/README.md) | G | 有理区间雅可比、预条件映射和收缩界的独立精确重放 | 复验公开方程的四个分离根箱；在病态混合族中，先合并多项式使认证从 9/24 提高到 24/24。 | 已通过 | [体验](../../../root-box--7f42--p14/evidence/mixed.combined.replay.json) · [证据](../../../root-box--7f42--p14/evidence/v3/summary.json) · [评审](../../../root-box--7f42--p14/reviews/README.md) |
| P15 | [整数饰带图册 · Frieze Atlas](../../../frieze-atlas--7f42--p15/README.md) | G | 用耳消去和精确整除建立 Conway–Coxeter 饰带与带标签多边形对角线的双向变换及失败定位 | 从一条标号弦读出整数 34 的两种推导，三角形到十边形的 2,055 种剖分均有对照。 | 已通过 | [体验](../../../frieze-atlas--7f42--p15/examples/decagon-proof.txt) · [证据](../../../frieze-atlas--7f42--p15/evidence/v3-tests.txt) · [评审](../../../frieze-atlas--7f42--p15/reviews/README.md) |
| P16 | [证明切片 · ProofSlice](../../../proof-slice--7f42--p16/README.md) | G | 在声明支持的 VIPR 证书规则内进行有理推导重放、依赖切片和编号重写 | 从 8 条推导提取独立成立的 5 条，交给上游 VIPR 检查器再次验证。 | 已通过 | [体验](../../../proof-slice--7f42--p16/evidence/combined.vipr) · [证据](../../../proof-slice--7f42--p16/evidence/crosscheck.json) · [评审](../../../proof-slice--7f42--p16/reviews/README.md) |

## 实际运行条件

独立主智能体使用 Linux、Python、Node、Git、Chromium 和本机 C/C++ 编译器。宿主并发上限为主智能体加六个子智能体，槽位在每次交接后回收。每项负责人只写自己的目录，主智能体串行操作 Git，独立评审获得固定提交的单项目副本。每份评审记录列出真实任务、输入、命令、问题及复验。

初始工作区为空，根目录没有 AGENTS.md。先查根 README 和 63 个历史目录，再核对共同登记和恢复时已有的公共索引。统一展示复用仓库的 [_lab/catalog](../../catalog/README.md)。界面项目参考 codex-designer 的 feat/codex-wish-native 分支提交 8485e3bc873d5c6395afc0cfbcbae52560ca8ce3。模拟科学结果仅在各自协议范围内成立。

源码和证据先非强制推送至 [本批工作分支](https://github.com/juglanshutao-sudo/codex-random/tree/batch/20261201-7f42d6a9)，通过验收的成果在最新 main 上整合。接续时使用原登记身份、槽位和项目目录。

## 优先体验

1. **静水泊地**。按 README 启动本地游戏。首关顺潮送信，第三关必须候潮，最后一关还需安排送件顺序和返港时机。[游戏与操作](../../../stillwater-moorings--7f42--p09/README.md)
2. **经纬提综单**。先读纸单的第 20、21 梭，再用命令回查第 1 梭第 12 经端，纸上动作和原始谱行能逐项对应。[纸单 PDF](../../../loom-lift--7f42--p08/examples/packet/pick-sheet.pdf) · [原谱行号](../../../loom-lift--7f42--p08/evidence/v3-crossing.json)
3. **车流记忆**。先看两种初始车流的对照，再读评审者发现罕见持续拥堵后补做的实验，可复验原研究结论的边界。[实验与图](../../../jam-memory--7f42--p02/README.md) · [独立复现](../../../jam-memory--7f42--p02/reviews/README.md)

## 验收、已知边界与复现

16 个项目各有一名具名子智能体负责人。P01–P04 每项由文献、方法和复现三个不同的独立角色检查，P05–P16 每项有一份独立产品审查，共 24 份逐项目报告。同一评审智能体可分波负责不同项目；源码提交号及真实任务名均记录在各项目评审页。

界面在桌面和模拟手机视口运行。字体经 Linux 字体栈与 PDF 软件检验。声音诗经解码、播放器输出及双语字幕画面检查，人耳可懂度尚无测评。织单可打印并已重新栅格化，尚无实物织机试样。四项探索的结论受制于各自的有限模型和预设条件。

从表中打开任意项目 README，可按所列环境重建示例并运行验算；评审页保留失败输入、修正及复验记录。前六项先进入 [main 的首次整合提交](https://github.com/juglanshutao-sudo/codex-random/commit/2d1452371f1d59b7e9bbacdb149d135b35ef72df)。共同登记保留全部槽位的 [远端状态与进度证据](https://github.com/juglanshutao-sudo/codex-random/tree/lab/coordination/registry/20261201-7f42d6a9)。

[独立批次抽查：逐项启动命令、实际结果、368 处本地引用及抽查边界](batch-audit.md)
