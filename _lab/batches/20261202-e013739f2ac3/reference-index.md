# 参照与需求证据索引

下表列出每项设计实际查阅的三项参照及其用途。每行最后一列可追到具体资料、阅读范围和实现取舍。

| 项目 | 三项参照 | 在项目中怎样使用 | 原始记录 |
| --- | --- | --- | --- |
| P01 迟报分流台 | Mitzenmacher 的旧信息论文、二选负载均衡论文、Lipshutz 的延迟信息问题 | 区分共享旧队长造成的同步选择与派单传输延迟。 | [参照记录](../../../lagged-dispatch--e013--p01/README.md) |
| P02 整簇换签 | Wang 与 De Gruttola 的试验论文摘要及图注、Cochrane Handbook 第 23 章、SciPy 的 permutation_test 文档 | 分别核对置换单位、设计效应和精确枚举的双侧尾数。 | [参照记录](../../../intact-labels--e013--p02/README.md) |
| P03 热步竞时 | Alexiades 等的超时间步原论文、Driscoll 与 Braun 的绝对稳定性课本、SciPy 的矩阵指数文档 | 用阶段根、欧拉稳定区间和独立矩阵指数参照复核推进。 | [参照记录](../../../heat-supersteps--e013--p03/README.md) |
| P04 岔口长链 | Rosenbluth 生长抽样原文、OEIS A001411 官方数据导出、Jensen 方格游走枚举论文 | 用权重估计对照精确计数。OEIS 和 Jensen 的结果有来源联系。 | [参照记录](../../../branching-walk--e013--p04/README.md) |
| P05 四边齿度检尺 | Mystic Stamp 测齿指南及读者讨论、EzPerf 使用者 FAQ、《The Federated Philatelist》232 期第 7 页 | 对照每 20 毫米齿数、残齿的读取困难及扫描尺的换算。 | [参照记录](../../../perf-four--e013--p05/README.md) |
| P06 默认值账本 | Weka ARFF 规范和读取器、OpenML Python 数据集实现、scikit-learn 的 fetch_openml | 比较原始稀疏条目、名义标签与密集化后留下的信息。 | [参照记录](../../../arff-unfold--e013--p06/SOURCES.md) |
| P07 磷光检片 | cdgtools 抓轨说明、Siglos 播放说明、FFmpeg CDGraphics 解码源码 | 核对图形轨的来源、播放器定位能力，以及滚屏和边框的解码差异。 | [参照记录](../../../phosphor-cue--e013--p07/README.md) |
| P08 单舞决赛记分台 | DanceSport Australia 计分教程、Kansas City Dance Classic 赛事规则及指南、AAU 2024 手册 | 对照单舞决赛的多数、同票名次和、平均占位规则，另有悉尼原票。 | [参照记录](../../../floor-majority--e013--p08/SOURCES.md) |
| P09 云底折返 | ArduPilot 的 Silent Wings 仿真说明、XCSoar 6.7.1 第 6 章、Into the Breach 开发者及发行说明 | 分别借鉴变化的升力、巡航与盘旋信息、下一回合的威胁预报。Condor 的二次直访有站点验证，项目记录了访问范围。 | [参照记录](../../../cloudmark-rally--e013--p09/README.md) |
| P10 四孔练习簿 | Ocarina Workshop 教师手册第 28 页、Teaching Ocarina 课堂说明、Songbird Classic Songbook 2 产品页 | 借鉴分离换指练习、纸谱配示范音和按孔读谱。Songbird 取材限于公开样式说明。 | [参照记录](../../../pendant-phrasebook--e013--p10/DESIGN.md) |
| P11 最后一枚零钱 | Easwar 等的 Speeding to a stop 摘要、Caps 等的 Rolling and slipping motion 摘要、Perry Cook 的 PhISEM 讲义 | 分别考察落稳前加速、接触面与耗散、碰撞激励和模态共鸣。 | [参照记录](../../../last-small-change--e013--p11/README.md) |
| P12 失物索引 | 《微暗的火》研究书样、《253》电子文学档案及作者说明、《哈扎尔辞典》结构研究及作者页 | 从评注者立场、同时段座位导航、跨词条重读，形成同一小时的十件失物。 | [参照记录](../../../index-of-left-things--e013--p12/DESIGN.md) |
| P13 合唱投影 | Honda 等的多方异步会话类型论文、Scribble 语言指南、Deniélou 与 Yoshida 的通信自动机报告 | 将全局规约、局部监视及单向 FIFO 三层对照。 | [参照记录](../../../chorus-projection--e013--p13/README.md) |
| P14 逆邮时钟 | Jefferson 的 Virtual Time 原文、ROSS 的逻辑进程回调、Georgia Tech 的 GTW 项目介绍 | 对照反消息、回滚后的提交、共享队列直接撤销。 | [参照记录](../../../straggler-post--e013--p14/README.md) |
| P15 极大颜色 | Zielonka 1998 论文、PGSolver 官方仓库说明、Oink 官方仓库说明 | 借鉴吸引域分解、测试图生成与不同求解方法的结果核对。 | [参照记录](../../../last-colour--e013--p15/README.md) |
| P16 翻径森林 | Sleator 与 Tarjan 动态树作者页、MIT 6.851 第 19 讲、OI Wiki 的 Link Cut Tree 条目 | 分别核对动态连拆、首选路径聚合及换根后的方向处理。 | [参照记录](../../../turning-forest--e013--p16/README.md) |

## 五项需求依据

这五项均有可追溯的公开资料。本批未开展使用者访谈。表中“据此设计”指项目团队提出并通过样例或测试验证的方案，采用率和实际节省工时仍需现场观察。

| 项目 | 已有资料中观察到的做法或困难 | 据此设计 |
| --- | --- | --- |
| P05 四边齿度检尺 | 收藏者询问如何区别 9.9 和 9.75 齿；指南要求分别测横纵边，FAQ 记录残齿、重盖销带来的误差。[读者讨论与公开指南](../../../perf-four--e013--p05/README.md) | 在同张扫描上标出四边齿谷与标尺来源，供第二人逐点查读。 |
| P06 默认值账本 | Weka FAQ 记录稀疏格式下名义或字符串值“消失”的疑问。OpenML 接口和本机解析对照展示了密集化前后默认值的表示变化。[FAQ、接口与实测](../../../arff-unfold--e013--p06/SOURCES.md) | 导出完整 CSV 时附逐格来源和属性字典，使接收者能查出一个零来自原文还是格式默认。 |
| P07 磷光检片 | Karaokeware 知识库记录抓取后歌词破损、错乱等支持问题。Siglos 文档列出打开图形轨、暂停和文件模式下的十秒跳转。本批工单提出了更细的归档场景。[知识库](https://www.karaokeware.com/support/kb/article/11) · [播放器手册](https://docs.powerkaraoke.com/books/siglos-karaoke-playerrecorder-2/page/playing) | 用包号复现某时点、批量检查帧和反查字节位置，帮助复核图形变化；本批实测使用软件解码和原创图形轨。 |
| P08 单舞决赛记分台 | 计分员教程要求逐列统计，赛事指南说明赛后公示裁判表。悉尼 DME 第 117 项提供 11 名裁判的 66 个序位及正式结果。[教程、赛事指南与原始票表](../../../floor-majority--e013--p08/SOURCES.md) | 从原票复算结果并保留每个席位的判据，供赛后复核。 |
| P10 四孔练习簿 | 教师手册要求拍节奏、分练困难换指与数预备拍；课堂网站提供纸谱和示范播放。[教师手册与教学网站](../../../pendant-phrasebook--e013--p10/DESIGN.md) | 从自编源谱一次生成两种纸卡和排练音轨，并为困难换指导出小节练习。 |
