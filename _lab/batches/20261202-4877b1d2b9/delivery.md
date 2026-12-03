# 4877 批次体验手册

想先玩一局，从 P11 的三笔攻门开始。想带走一件作品，可以下载 P09 的无损录音或 P16 的折页。想复查一个研究结论，P02 附有一条能手算、也能穷举的河网反例。下列命令均在对应项目目录执行。PDF、EPUB 和 FLAC 可下载后用本地阅读器或播放器打开。[批次目录](README.md) · [选题取舍](discovery.md)

## 四项可复现实验

| 项目 | 亲自试一次 | 可以核对的结果与边界 |
| --- | --- | --- |
| [P01 截面计数台](../../../section-census--4877--p01/README.md) | 运行 `python3 section_census.py measure examples/registered.json examples/hand-section.csv`，看同一组七个球怎样随计数规则改变。 | 厚度为 1 时，中心框数到 3 个，碰框即收数到 5 个。扩大到 160 个模拟箱，单截面估计均值为真密度的 5.856 倍，间距为 2 的配对面为 0.988 倍。模型假设球体身份可跨截面配对。[手算样本](../../../section-census--4877--p01/evidence/hand-counts.csv) · [实验汇总](../../../section-census--4877--p01/evidence/quantitative/summary.csv) |
| [P02 河网通行组合](../../../passage-portfolio--4877--p02/README.md) | 运行 `python3 plan.py evidence/witness.json --curve --verify`，比较同一笔预算下分别修哪几座拦阻。 | 预算 5 时，贪心选择达到 34.1017，最优组合达到 42.6569，穷举可核对。144 个登记案例中贪心有 121 次也达到最优。这组结果描述小型树状河网的通行指数，实际鱼群响应需现场数据。[反例](../../../passage-portfolio--4877--p02/evidence/witness-plan.json) · [完整面板](../../../passage-portfolio--4877--p02/evidence/panel.csv) |
| [P03 低比分账本](../../../low-score-ledger--4877--p03/README.md) | 运行 `python3 ledger.py run`，比较同一种历史低比分规律在未来延续和反转时的表现。 | 432,000 场合成比赛中，规律延续时校正每场平均降低对数损失 0.00758 nats，反转时增加 0.02497 nats。实验向两个模型提供相同的真实预期进球数；这里未估计真实联赛的预测表现。[分情景结果与区间](../../../low-score-ledger--4877--p03/evidence/registered/summary.json) |
| [P04 震级刻度](../../../magnitude-steps--4877--p04/README.md) | 运行 `python3 magnitude_steps.py examples/ridgecrest-ml.csv --width 0.01 --first-center 2.0 --cut 0 20 40`，改变纳入分析的最低震级。 | Ridgecrest 两小时样本在震级 2.0 和 2.2 两个截点都保留 220 条事件，分档似然斜率却从 0.3732 变为 0.4506，因为起点改变了每个事件超出阈值的幅度。目录的检出率未知。[原始样本说明](../../../magnitude-steps--4877--p04/examples/SOURCE.md) · [三组输出](../../../magnitude-steps--4877--p04/evidence/real-catalog.txt) |

## 四件编辑工具

| 项目 | 亲自试一次 | 输出与适用范围 |
| --- | --- | --- |
| [P05 双子文集](../../../gemtext-folio--4877--p05/README.md) | 下载《海雾电台夜班记》，从开篇点「跳到记录里的两次回声」，再沿返回链接回到值班室。 | 三篇原创文稿可离线互跳。另取三篇真实 Gemini 源稿合订，成品含 3 章、32 个标题，EPUBCheck 报告零错误和零警告。外部协议链接能否打开取决于阅读器。[示例 EPUB](../../../gemtext-folio--4877--p05/example/fog-radio.epub) · [真实源稿校验](../../../gemtext-folio--4877--p05/evidence/upstream-validation.txt) |
| [P06 更正沿革](../../../notice-trails--4877--p06/README.md) | 运行 `python3 notice_trails.py audit examples/bibliography.txt examples/snapshots/*.json`，追踪一份撤稿通知指向哪篇原文。 | 六条书目对应三对通知关系。L1 同一关注声明出现两个日期，可以沿指针查回各自来源。快照只覆盖采集时明确登记的关系。[书目报告及指针](../../../notice-trails--4877--p06/evidence/dossier.txt) |
| [P07 试题计分镜](../../../item-weigh--4877--p07/README.md) | 运行 `python3 weigh.py examples/press-check.xml --all`，比较只选「更换桌面壁纸」与选择两项标准答案后再加选它。 | 16 种合法作答中，前者因默认映射得 0.5 分，后者因分数上限仍得满分 2 分。验算覆盖项目声明的 QTI 2.1 选择题模板。[逐组合分数](../../../item-weigh--4877--p07/evidence/press-check.txt) · [官方题例记录](../../../item-weigh--4877--p07/evidence/official.jsonl) |
| [P08 列表编号校样](../../../counter-specimen--4877--p08/README.md) | 运行 `node counter.mjs examples/press.json cs-plate -2,0..5`，检查第五张图版的完整编号及尾随空格。 | 1–4 用圈号，第 5 张退回四位数字，仍保留原样式的括号和 U+0020 空格。30 项实际 Chromium 列表标记与预测逐项一致，范围限于支持的 Counter Styles 子集。[印刷校样](../../../counter-specimen--4877--p08/evidence/specimen.pdf) · [逐项核对](../../../counter-specimen--4877--p08/evidence/chromium.txt) |

## 听、读、玩与制作

| 项目 | 亲自试一次 | 可观察或复查的细节 |
| --- | --- | --- |
| [P09 一耳两路](../../../split-stream-score--4877--p09/README.md) | 先听「灯号」的混合片段与两条独奏，再回到全曲的 0:30.806，只跟其中一条节律。 | 63.568 秒、306 次起音，两轨逐采样相加等于母带。已用文件音频设备回读完整播放；人耳能否分出两路留给听者记录。[混合片段](../../../split-stream-score--4877--p09/release/cards/fast-12.flac) · [低线](../../../split-stream-score--4877--p09/release/cards/fast-a.flac) · [高线](../../../split-stream-score--4877--p09/release/cards/fast-b.flac) · [全曲](../../../split-stream-score--4877--p09/release/one-ear-two-lines.flac) |
| [P10 摆迹字帖](../../../pendulum-types--4877--p10/README.md) | 打开图册，从实心起点沿三段墨色追到空心终点，再看第四页同一时刻的相位叠印。 | 四张 A3 图版共记录 73 次向右穿越中线的事件，三幅独版分别为 29、22、22。V4 在周期谱上能标出首次达到同一峰值的时刻，独立复验为 0.375 s 和 0.125 s。记录中对照了独立求根结果，纸张与墨水效果未实印。[图册](../../../pendulum-types--4877--p10/plates/pendulum-types.pdf) · [数值打样](../../../pendulum-types--4877--p10/evidence/v3-verification.txt) · [首次峰值复验](../../../pendulum-types--4877--p10/reviews/edition/final.md) |
| [P11 折线球场](../../../rebound-paper--4877--p11/README.md) | 运行 `python3 -m http.server 8111 --bind 127.0.0.1`，访问 `http://127.0.0.1:8111/`。选「新对局 → 门前残局」，种子填 1，依次按 E、D、E。 | 前两笔连续反弹，第三笔进东门。回放或点「比较出球」可对照其他路线。三笔推演核对了 255 个局面、1,536 个候选首笔，判断范围为接下来的三笔。[典型终局](../../../rebound-paper--4877--p11/evidence/goal.png) · [推演实测](../../../rebound-paper--4877--p11/evidence/V3-tactics.json) |
| [P12 缺印鉴定室](../../../one-common-mark--4877--p12/README.md) | 运行 `python3 -m http.server 8012 --bind 127.0.0.1`，访问 `http://127.0.0.1:8012/`。在默认案依次记录 01×07、03×07、04×07，再展开手记查看每步淘汰的替换。 | 单格修复候选依次从 84 减至 12、2、1。独立于显示层的核对覆盖 51 个种子与关卡组合、512 段取证过程。唯一解依赖完整牌组和一次替换；两款游戏的小屏证据均来自浏览器设备模拟。[桌面推理图](../../../one-common-mark--4877--p12/evidence/deduction-desktop.png) · [逐步核对](../../../one-common-mark--4877--p12/evidence/v3-model.json) |
| [P13 望远镜求和簿](../../../sum-certificate--4877--p13/README.md) | 装好项目的 SymPy 依赖后运行 `python3 ledger.py demo`。用 `python3 -S verify.py evidence/factorial.json` 独立核对阶乘证书。 | 从 1 到 7 的 n·n! 之和等于 8!−1，即 40,319。另有调和项的无有理乘子证书；结论适用于所求乘子类别，程序设有次数和输入大小上限。[六组演示](../../../sum-certificate--4877--p13/evidence/demo.txt) · [证书核对](../../../sum-certificate--4877--p13/evidence/v3-checkers.txt) |
| [P14 衍纸定长尺](../../../coil-template--4877--p14/README.md) | 按实际大小打印 A4 图版，量顶端横线 150 mm、纵线 20 mm。用花心一行的两条定位线标出 101.6 mm。 | 示例配料单共 13 条、总长 2,144.8 mm。同长花心在厚 0.13 和 0.17 mm 的模型中分别约绕 10.70 和 9.73 圈。图版尺寸经数字检定，实际张力、压缩和打印缩放须用纸样判断。[实尺图版](../../../coil-template--4877--p14/demo/worksheet.pdf) · [裁切清单](../../../coil-template--4877--p14/demo/cut-list.csv) |
| [P15 方格素因子](../../../gaussian-factors--4877--p15/README.md) | 运行 `python3 gaussian.py squares 325`，再用 `python3 gaussian.py factor 6 17` 分解清单中的格点 6+17i。 | 325 有三组无序非负表示，计入符号和顺序共有 24 个格点。另附整数 30 的逐因子整除证书，可带到另一台机器复核。分解支持的非零范数上限为 10¹²。[平方和清单](../../../gaussian-factors--4877--p15/examples/squares-325.txt) · [整除证书](../../../gaussian-factors--4877--p15/examples/30.json) |
| [P16 折起站台](../../../folded-platform--4877--p16/README.md) | A4 横向按 100% 打印试折单。折 A 与 M 两道线，使 A、B 上下对位。翻到正篇第三页，合起两把伞重读末句。 | 三幅展开画各有一幅折态。「我们共用一个站名，却从没共用一把伞」折成「我们共用一把伞」。数字模型中折线 M 平移 1 mm 会造成 2 mm 横向错位；实物手折和纸厚影响尚待检验。[试折单](../../../folded-platform--4877--p16/art/practice-a4.pdf) · [三幕印本](../../../folded-platform--4877--p16/art/platform-a4.pdf) · [六态对照](../../../folded-platform--4877--p16/evidence/sequence.jpg) |

## 五项工具的需求从哪里来

| 项目 | 可查的公开工作或困难 | 本批交付及证据 |
| --- | --- | --- |
| P05 | 作者公开了从在线 Gemfeed 收集文章并制成 EPUB 的转换流程，代码内的常量控制输入。[原工具说明](https://github.com/eapl-gemugami/capsule-to-epub) | 改由本地清单选篇和排序，并保存章节间跳转。读者对这种分发方式的偏好尚未测量。[真实源稿校验](../../../gemtext-folio--4877--p05/evidence/upstream-validation.txt) |
| P06 | Zotero 讨论记录了手工查文献的经历，具体案例里提示涉及关注声明，区分通知类型直接影响编辑判断。[原讨论](https://forums.zotero.org/discussion/120432/zotero-7-doesnt-show-retractions-notice-of-certain-articles) | 随档明确标出通知与受影响作品、日期分歧和快照位置，方便另一人回查。[关注声明的来源追踪](../../../notice-trails--4877--p06/evidence/concern-trace.json) |
| P07 | Learning Equality Studio 的问题报告描述 QTI 3 题目编辑后多选数量改变、映射的 0.5 分丢失。[原问题 #6476](https://github.com/learningequality/studio/issues/6476) | 本工具在 QTI 2.1 子集中比较修订前后每种作答的合法性与得分。示例中 3 项改分、5 项变为非法。[修订差异](../../../item-weigh--4877--p07/evidence/revision-diff.json) |
| P08 | 网页作者追问编号到正文之间的间距来源，CSSWG 的讨论定位到标记后缀中的空格。[原问题 #4571](https://github.com/w3c/csswg-drafts/issues/4571) | 清样列出完整标记、空格码位和来源，再用浏览器生成的字符串核对。[样例明细](../../../counter-specimen--4877--p08/evidence/press.tsv) |
| P14 | PaperZen 的制作者希望记录纸带长度和圆圈尺寸，并指出同长纸带换材质会出现差异。[原作者的模板板比较](https://paperzen.ca/blogs/news/quilling-circle-templates-boards-how-to-use-and-common-problems) | 配方可以保留纸厚区间，在同一行打印两个端点的预测圈数与尺寸，供实际制样比较。[图版复验](../../../coil-template--4877--p14/evidence/v3-verification.txt) |

## 谁核对了什么

每个项目均有自己的 `reviews/` 目录，原记录列出所看版本、操作、结论及复核边界。下表按已有署名列出分工，便于找到相关证据。

| 覆盖项目 | 独立角色与核对对象 | 记录入口 |
| --- | --- | --- |
| P01–P04 | `research_sources` 查文献、假设与结论范围；`research_methods` 核算法、界限和统计方法；`research_repro` 独立重跑并构造反例。每项都有这三个角色。 | [文献与问题](../../../section-census--4877--p01/reviews/literature/final.md) · [方法](../../../passage-portfolio--4877--p02/reviews/methods/final.md) · [复现与反例](../../../low-score-ledger--4877--p03/reviews/reproduction/final.md) · [震级三组记录](../../../magnitude-steps--4877--p04/reviews/) |
| P05–P08 | `review_practical` 核读者与编辑入口、真实输入、错误恢复及成品重开。 | [P05](../../../gemtext-folio--4877--p05/reviews/product/) · [P06](../../../notice-trails--4877--p06/reviews/product/) · [P07](../../../item-weigh--4877--p07/reviews/product/) · [P08](../../../counter-specimen--4877--p08/reviews/product/) |
| P09、P10、P14、P16 | `review_editions` 核音轨合成与播放路径、图版套准、印面尺度和折页配准。 | [P09](../../../split-stream-score--4877--p09/reviews/edition/) · [P10](../../../pendulum-types--4877--p10/reviews/edition/) · [P14](../../../coil-template--4877--p14/reviews/edition/) · [P16](../../../folded-platform--4877--p16/reviews/edition/) |
| P11、P12 | `review_games` 先看桌面和小屏截图，再在独立副本中复演操作，核对局面、推断与恢复。 | [P11](../../../rebound-paper--4877--p11/reviews/game/) · [P12](../../../one-common-mark--4877--p12/reviews/game/) |
| P13、P15 | `review_systems` 查算法和输入边界，另写核对程序复验求和与整除证书。 | [P13](../../../sum-certificate--4877--p13/reviews/systems/) · [P15](../../../gaussian-factors--4877--p15/reviews/systems/) |

## 批次与复现环境

本批在 Linux x86_64 上使用 16 个项目负责人身份，主智能体和子智能体合计至多 7 个并发席位，分波研发与复验。另设资料和设计专项。主智能体参与了 P01–P07、P09 的修订，以及 P10 的 V4 周期峰值修复。独立审查由上表 7 名未修改相应作品的评审承担，共 24 份初审和 24 份终审。四项探索均有文献、方法和独立复现三份终审。四件实用软件与一件创作工具计入五项需求证据。每个项目的权利说明见其 README。

15 项的交付研发版本为 V3，P10 为 V4。各项目的 `project.json` 记录源码提交、各评审核验的提交、启动命令、演示和审查目录。批次独立工作分支保留研发提交顺序。Python 3.12、Node.js 24 和 Chromium 156 的重跑结果见[干净源码运行记录](clean-run.md)。具体依赖以各项目 README 为准。
