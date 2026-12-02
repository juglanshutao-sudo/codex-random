# 16 个项目的交付报告

批次 `20261201-55f5acddbf` 完成 16/16 项，覆盖 A–G 七类。5 项探索研发各由 3 名独立评审承担文献与范围、方法实现、复现与反例三项责任。其余 11 项各有 1 名独立评审，共 26 份项目审查。需求配额计入 9 项，其中 Cam Folio 同时计入研究。各自 README 保存了可核对的公开案例与工作流。每项有独立项目负责人。并发上限为主智能体加 6 个子智能体，项目分波开发，独立评审在代码固定后接手。

## 从哪里开始

- 想直接看结果，可打开 Mirror Folio 的 32° / 37° 双联版画，再进入项目冻结其中一张，改变另一张的角度。[双联画](../../../mirror-folio--55f5--p12/evidence/angle-study.svg) · [本地运行](../../../mirror-folio--55f5--p12/)
- 想试玩，可用 Quarterfall 的战术模式比较落子和沉降两个时刻，再落子重演双赢和局。[操作截图](../../../quarterfall--55f5--p09/evidence/move-study.png) · [本地运行](../../../quarterfall--55f5--p09/)
- 想查研究证据，可看 SeatForge 的预注册门槛与实测差距，或在 Cam Folio 运行 `examples/between-rows.json` 检查粗网格漏报的压力峰值。[SeatForge](../../../seat-forge--55f5--p04/) · [Cam Folio](../../../cam-folio--55f5--p16/)

|Quarterfall · 落子与转向|KerfNest · 分板排样|
|---|---|
|[![两阶段棋盘](../../../quarterfall--55f5--p09/evidence/move-study.png)](../../../quarterfall--55f5--p09/)|[![指接盒的板材与零件](../../../kerf-nest--55f5--p10/evidence/stock.png)](../../../kerf-nest--55f5--p10/)|
|**Flip Register · 飞蛾动画与调色**|**Mirror Folio · 冻结版与工作版**|
|[![逐帧像素与工具](../../../flip-register--55f5--p11/evidence/v3-desktop.png)](../../../flip-register--55f5--p11/)|[![不同角度的反射版画](../../../mirror-folio--55f5--p12/evidence/desktop-v3.png)](../../../mirror-folio--55f5--p12/)|

四幅图均来自运行中的桌面 Chromium，各项目也附移动视口截图。

## 逐项验收

|槽位与成品入口|类别|用途与独特机制|验收与实测证据|
|---|---|---|---|
|[P01 ClockScatter](../../../clock-scatter--55f5--p01/)|F · 工程科研|比较重叠与分块 Allan 方差，并计算有限样本的高斯理论方差|V3 已完成。28,672 条模拟记录。白噪声 m=8 的方差比为 0.444，解析值为 0.464。[证据](../../../clock-scatter--55f5--p01/evidence/theory.csv)|
|[P02 TurnWitness](../../../turn-witness--55f5--p02/)|F · 工程科研|用带误差界的浮点过滤器判断三点方向，难例交给精确整数运算|V3 已完成。3,584 个主样本和 4,608 个压力样本均与独立符号判据一致。[证据](../../../turn-witness--55f5--p02/evidence/v3-scaling.json)|
|[P03 DecayBench](../../../decay-bench--55f5--p03/)|F · 工程科研|从脉冲响应估计 T20，并检查噪声底和衰减段是否支持该估计|V4 已完成。在 48 个中低信噪比配对样本中，中位相对绝对误差从 125.98% 降至 1.08%。[证据](../../../decay-bench--55f5--p03/evidence/v1/summary.json)|
|[P04 SeatForge](../../../seat-forge--55f5--p04/)|F · 工程科研|比较两种学位分配规则，枚举单个申请人改填志愿可获得的收益|V3 已完成。主效应为 4.14 个百分点，未达预注册的 10 点阈值；93,100 份小市场报告与完整前沿一致。[证据](../../../seat-forge--55f5--p04/evidence/frontier-summary.json)|
|[P05 LogStride](../../../log-stride--55f5--p05/)|C · 实用软件|从折行 LAS 测井数据还原深度，找出多条曲线同时可用的井段|V3 已完成。公开 KGS 摘录有 75 个空值。乱序样本核实 4 个深度全在，联合可用段为 103–104 ft。[证据](../../../log-stride--55f5--p05/evidence/V3.md)|
|[P06 MeterWalk](../../../meter-walk--55f5--p06/)|C · 实用软件|按谱面位置恢复多声部 MusicXML 的时间游标，逐小节核对时值|V3 已完成。公开 OpenScore 乐谱及 LilyPond 03c 通过重放，三组 divisions 变化后两小节均为 4 个四分音符。[证据](../../../meter-walk--55f5--p06/evidence/stages.md)|
|[P07 AscenderScope](../../../ascender-scope--55f5--p07/)|C · 实用软件|对照 OpenType 垂直度量窗口，并在指定字号栅格化相邻行的两个字形|V4 已完成。同一字体测试对在两种横移下均重叠 15 行像素，真正共享像素分别为 60 与 0。[证据](../../../ascender-scope--55f5--p07/evidence/raster-pair.png)|
|[P08 LicenseFork](../../../license-fork--55f5--p08/)|C · 实用软件|解释 SPDX 许可分支，逐包指出两套发布策略在哪里改变决定|V3 已完成。在 CPython 3.13.2 的 25 包 SBOM 上，只有 CPython 自身的决定改变，另 24 包仍需审查。[证据](../../../license-fork--55f5--p08/evidence/release-policy-comparison.json)|
|[P09 Quarterfall](../../../quarterfall--55f5--p09/)|B · 游戏|每次落子后重力转向 90°，分别判定落子和整盘沉降时的四连|V3 已完成。独立对照 320 局的 4,046 个棋位；可实际重放双赢和局、落子获胜和沉降获胜。[证据](../../../quarterfall--55f5--p09/evidence/move-study.png)|
|[P10 KerfNest](../../../kerf-nest--55f5--p10/)|D · 创作工具|将六块互锁指接面板分配到给定尺寸板材，保留纹理方向并导出毫米刀路|V4 已完成。105 × 165 mm 任务的五张 SVG 从 ZIP 重新打开，六面各出现一次；另测恰好容纳的板材边界。[证据](../../../kerf-nest--55f5--p10/evidence/stock.png)|
|[P11 Flip Register](../../../flip-register--55f5--p11/)|D · 创作工具|在索引色画板逐格画动画，整笔撤销并导出带透明帧的 PNG 图集|V3 已完成。三次调色改变六帧中的 1,119 个色点；独立解码核实 8,960 个索引及七帧共 1,073 ms。[证据](../../../flip-register--55f5--p11/examples/lunar-moth-atlas.zip)|
|[P12 Mirror Folio](../../../mirror-folio--55f5--p12/)|A · 视觉与交互|冻结一张反射轨迹版画，改变另一张的发射角，将双联画导出并重开|V3 已完成。19,440 次反射接触接受数值检查，双联 SVG 与 JSON 均可精确恢复两张中途停下的版画。[证据](../../../mirror-folio--55f5--p12/evidence/angle-study.svg)|
|[P13 Trace Lantern](../../../trace-lantern--55f5--p13/)|G · 基础系统|对有限事件轨迹做时序逻辑求值，按会话输出最早见证及原始事件位置|V3 已完成。170,272 个判断与 4,896 次证明重放吻合；交错日志按会话分开后能指出缺少确认的一方。[证据](../../../trace-lantern--55f5--p13/evidence/v3-interleaved.json)|
|[P14 UnitQuill](../../../unit-quill--55f5--p14/)|G · 基础系统|把含导数和积分的方程组编译为有理数量纲约束，并导出冲突来源|V4 已完成。729 个小系统含 200 个矛盾证书；悬挂模型推得刚度 kg/s²、阻尼 kg/s、冲量 kg·m/s。[证据](../../../unit-quill--55f5--p14/evidence/v3-suspension.json)|
|[P15 Cultivar Desk](../../../cultivar-desk--55f5--p15/)|E · AI 工作流|在独立训练、校准和测试分区上生成分类候选集，把空集送人工复核并保留历史|V3 已完成。UCI Wine 留出 36 条，真类落入集合 33 条。第三类只覆盖 7/10，即使最高分标签在留出集全部正确。[证据](../../../cultivar-desk--55f5--p15/evidence/v3-queue.json)|
|[P16 Cam Folio](../../../cam-folio--55f5--p16/)|F · 工程科研|从升停回程反求盘形凸轮轮廓，再求逐段压力角峰值和压力约束下的基圆下界|V3 已完成。36 套完整周期、22,272 行与 4,644 对镜像点可复现；粗采样漏掉的 56.6477° 峰值触发报警。[证据](../../../cam-folio--55f5--p16/evidence/between-rows-report.json)|

## 结果的适用范围

- **ClockScatter**　随机游走 m=64 的解析比为 1.231，重叠没有在所有尺度降低方差。实验使用仿真时钟。 [运行与来源](../../../clock-scatter--55f5--p01/README.md)
- **TurnWitness**　可逆缩放免去 1,024 次不必要的整数回退；耗时依赖输入构成和处理器。 [运行与来源](../../../turn-witness--55f5--p02/README.md)
- **DecayBench**　高信噪比组没有改善。32 个多斜率样本检出 17 个，真实房间录音没有标定真值。 [运行与来源](../../../decay-bench--55f5--p03/README.md)
- **SeatForge**　只尝试相邻交换会遗漏 426 次可获利情形中的 49 次，结论限于所测市场。 [运行与来源](../../../seat-forge--55f5--p04/README.md)
- **LogStride**　将采集次序跳变与声明网格上的实际缺口分别报告。 [运行与来源](../../../log-stride--55f5--p05/README.md)
- **MeterWalk**　可定位长短小节和跨声部回退；重复演奏路线与印刷排版属于另外的任务。 [运行与来源](../../../meter-walk--55f5--p06/README.md)
- **AscenderScope**　以真实 DejaVu 字符对复算出 145 个共享像素。目标应用的整形和渲染仍会影响结果。 [运行与来源](../../../ascender-scope--55f5--p07/README.md)
- **LicenseFork**　自定义许可证同时绑定文档命名空间和条文散列。演示策略由本批选定。 [运行与来源](../../../license-fork--55f5--p08/README.md)
- **Quarterfall**　从战术题开始，可先看两个阶段的棋盘，再决定是否落子。 [运行与来源](../../../quarterfall--55f5--p09/README.md)
- **KerfNest**　排板使用启发式方法，未验证最少板数，也未进行实物切割。 [运行与来源](../../../kerf-nest--55f5--p10/README.md)
- **Flip Register**　透明停顿占 373 ms，仍可在导出后恢复。适合短篇单轨像素动画。 [运行与来源](../../../flip-register--55f5--p11/README.md)
- **Mirror Folio**　32° 与 37° 的并排样张可直接观看。回返检测限于选定阈值及可见历史。 [运行与来源](../../../mirror-folio--55f5--p12/README.md)
- **Trace Lantern**　适用于已给定的有限事件序列。分组键由日志生产方提供。 [运行与来源](../../../trace-lantern--55f5--p13/README.md)
- **UnitQuill**　可检查量纲一致性、自由变量及矛盾，物理参数数值需另行求解。 [运行与来源](../../../unit-quill--55f5--p14/README.md)
- **Cultivar Desk**　适合教学和可追溯复核。三个空集保留在记录里，不外推到实际葡萄酒鉴定。 [运行与来源](../../../cultivar-desk--55f5--p15/README.md)
- **Cam Folio**　预设高升程子集有 14/24 个超过 0.5° 低估。压力角有精细求解，曲率仍按网格检查，未上台架。 [运行与来源](../../../cam-folio--55f5--p16/README.md)

## 真实需求的计数依据

|项目|观察到的工作问题|本批可检查的改善|
|---|---|---|
|P05 LogStride|USGS 资料归档需要识别测井曲线的可用井段|公开 LAS 样例能分别列出乱序跃迁、缺失深度和多曲线联合区间。[需求来源及数据](../../../log-stride--55f5--p05/README.md)|
|P06 MeterWalk|MuseScore 的导入工单追溯某个声部多出的休止|审校者可定位声部、拍位和 divisions 变化。[工单与公开谱例](../../../meter-walk--55f5--p06/README.md)|
|P07 AscenderScope|Geologica 字体的发布检查曾遇到轮廓与垂直度量的偏差|定位越界字形，按字号和偏移生成可查看的相交像素证据。[工单与字体](../../../ascender-scope--55f5--p07/README.md)|
|P08 LicenseFork|发行策略要处理包清单中的未知许可和策略调整|在正式发行的清单上指出具体受到调整的包和条款。[上游讨论及清单](../../../license-fork--55f5--p08/README.md)|
|P10 KerfNest|Fab Academy 2016 年的装配记录显示手动逐面导出和排版后仍有零件不合|一次改动重算全套互补轮廓并导出分板 SVG。[装配记录与比较](../../../kerf-nest--55f5--p10/README.md)|
|P11 Flip Register|Aseprite 用户分别报告透明帧时长缺失和可变时长难以移交游戏开发者|导出后可核对 373 ms 透明停顿与逐帧时序。[用户讨论与重开样例](../../../flip-register--55f5--p11/README.md)|
|P13 Trace Lantern|JPL 测试工程师从离线日志核查事件关系，需要解释触发和阻断的位置|同一条记录可追溯到请求及失效事件，再按会话拆开检查。[文献与可重放示例](../../../trace-lantern--55f5--p13/README.md)|
|P14 UnitQuill|JSim 研究记录了模型审阅中的单位遗漏与方程错误|电路算例从三处注解推得其余四处量纲，并可输出冲突行。[论文与算例](../../../unit-quill--55f5--p14/README.md)|
|P16 Cam Folio|凸轮教学和工程讨论中有实际的轮廓取点、转入计算软件及欠切检查任务|由运动表产生毫米坐标、压力角及带风险标记的 CSV。[教学与工程讨论](../../../cam-folio--55f5--p16/README.md)|

以上计数指公开工作场景和可观察的本地改善。Cultivar Desk 另有真实教学场景，人工复核留痕是本项目的设计假设。项目未调查采用率或实际节省的工时。

## 整批实测

16 项共执行 58 条命令，覆盖 156 个 Python 单元测试和 9 个真实 Chromium 桌面或模拟触屏流程，并核对 27 份归档输出。研究表和校验值按项目规定进行逐字节、解压内容、JSON 数值或去除计时字段的比较。SPDX 样例的退出码 1 表示需要人工审查，实测同时比较了逐包决定。[逐命令结果与比较方式](verification.json)

## 执行、去重与保存

项目源码位于表中独立目录，每项 README 提供从本目录运行的方法、依赖、样例和来源。界面作品可在本机检出后按各项目指引运行。Linux Chromium 实际操作覆盖桌面和模拟触屏，使用的屏幕尺寸与交互步骤见各项目报告。实体手机、实物切割及机械台架均未经本批实测。

从默认分支初始提交 `36bfbe02` 清点 63 份历史项目记录；在 352 个已接纳选题后，本批经普通快进重试占用 353–368 号。研究判断保留原预注册阈值和未通过的假设。26 份审查保留了最初发现与最终复验，版本和源码的对应关系也可由脚本核对。[初始登记](https://github.com/juglanshutao-sudo/codex-random/tree/019a6b1f661f78007c60ed1e27e4188c284744c2/registry/20261201-55f5acddbf) · [立项与备选](discovery.md) · [环境和分工](environment.md) · [全部独立评审](reviews/)

如需复现，可从已核验的提交检出项目，使用逐项 README 和实测记录中的命令；整批重跑会使用临时副本。维护入口列出重建展示和检查版本绑定的方法。[开发阶段提交](progress.md) · [版本与评审清单](releases.json) · [整批实测记录](verification.json) · [重跑脚本](run_checks.py) · [展示与索引维护](MAINTENANCE.md)

[已合入 main 的提交、逐项 GitHub 回读和共享登记回执](receipt.md)
