# 16 项自主研发作品 · 20261201-33f78d6c

本批交付 16/16 项，覆盖七类作品。按已交付项目计，探索研究 4 项，有真实需求依据的作品 7 项。每个项目的验收对象、负责人及使用入口见下表。

[开工和避重记录](launch.md) · [选题与备选](candidates.json) · [共同登记](https://github.com/juglanshutao-sudo/codex-random/tree/lab/coordination/registry/20261201-33f78d6c) · [全仓分类索引](../../catalog/README.md)

## 先从这里体验

- **想玩一局**。在《影席棋》试摆 F4，先查看九格为何改变归属，再展开投票来源或试算对方应手。[下载离线版](../../../shadow-quorum--33f78d6c--p14/offline.zip) · [桌面实拍](../../../shadow-quorum--33f78d6c--p14/evidence/desktop.png)
- **想做一件东西**。在《纸桥工房》打开夜航蛾，切换印样查看哪些纸面会脱落，加桥后导出自己的切割 SVG。[下载离线版](../../../bridgecut-studio--33f78d6c--p10/offline.zip) · [手机精修实拍](../../../bridgecut-studio--33f78d6c--p10/evidence/v3/mobile-detail.png)
- **想听到参数变化**。用耳机或扬声器播放 2.26 秒短句，两段在同一乐谱位置使用不同的元音。响度包络和时码可与 CSV 核对。[A/B 试听](../../../vowel-glass--33f78d6c--p15/audition/audition.wav) · [完整原作](../../../vowel-glass--33f78d6c--p15/performance/voice.wav)
- **想重做一个实验**。从双时钟样例开始，把异常标记由少数改为多数，观察稳健校准何时反而损失精度。[Clock Orchard](../../../clock-orchard--33f78d6c--p03/README.md)

网页作品的 ZIP 在本机解压后，进入解压目录执行 `python -m http.server 8000 --bind 127.0.0.1`，在浏览器访问 `http://127.0.0.1:8000`。发布包验收在 Chromium 中屏蔽全部站外请求，分别完成过关、导出 SVG、试算并落子。[三个包的摘要及运行结果](verification/offline-bundles.json)

## 成品、指标与源码

| 项目（源码与运行说明） | 类别 | 使用它能完成什么 | 实际结果 | 状态及证据 |
|---|---|---|---|---|
| P01 [Pulse Sieve](../../../pulse-sieve--33f78d6c--p01/README.md) | 科研 | 比较非均匀傅里叶峰和浮动均值最小二乘谱对日混叠的识别 | 窄窗高噪条件下，浮均值法相对去均值傅里叶的恢复数在三批种子上分别相差 +3/24、+2/96、−1/128。独立计算核对了 496 对谱峰。 | 已交付 · [体验](../../../pulse-sieve--33f78d6c--p01/examples/half_day_lattice.csv) · [证据](../../../pulse-sieve--33f78d6c--p01/sensitivity/paired_counts.csv) · [评审](../../../pulse-sieve--33f78d6c--p01/reviews/README.md) |
| P02 [Stencil Wind](../../../stencil-wind--33f78d6c--p02/README.md) | 科研 | 在周期网格比较迎风与限流通量的精确平移误差 | 384 条主实验轨迹可复现。新增奇数网格中矩形波仅 21/24 组达到误差降幅门槛，正弦波 24/24。 | 已交付 · [体验](../../../stencil-wind--33f78d6c--p02/evidence/transport.png) · [证据](../../../stencil-wind--33f78d6c--p02/evidence/stress_summary.json) · [评审](../../../stencil-wind--33f78d6c--p02/reviews/README.md) |
| P03 [Clock Orchard](../../../clock-orchard--33f78d6c--p03/README.md) | 科研 | 成对时间戳拟合稳健仿射映射并测量少数与多数迟到标记的影响 | 五点极值反例的 120 种行序得到一致预测。追加 390 个模型的误差与 SciPy 独立计算之差小于 4.75×10⁻¹¹ 毫秒。 | 已交付 · [体验](../../../clock-orchard--33f78d6c--p03/clock-error.png) · [证据](../../../clock-orchard--33f78d6c--p03/sensitivity/trials.csv) · [评审](../../../clock-orchard--33f78d6c--p03/reviews/README.md) |
| P04 [Strata Draw](../../../strata-draw--33f78d6c--p04/README.md) | 科研 | 从已知有限总体分层抽取并计入先导样本成本 | 主实验共 57,600 次估计。均衡总体的固定预算反例经 625 种状态精确枚举，付费试抽的自适应方案均方误差为简单随机抽样的 3.003 倍。 | 已交付 · [体验](../../../strata-draw--33f78d6c--p04/docs/binary-risk.md) · [证据](../../../strata-draw--33f78d6c--p04/docs/binary-risk.md) · [评审](../../../strata-draw--33f78d6c--p04/reviews/README.md) |
| P05 [Runfold](../../../runfold--33f78d6c--p05/README.md) | 实用软件 | 按 RIFF 分块对照 cue 与 adtl 并保留无关内容 | 四份 FADGI WAV 均逐字节往返。带调音头和零循环的文件现可移动标记；接收方能用回执识别被改动的音频、文件头或错误母带。 | 已交付 · [体验](../../../runfold--33f78d6c--p05/examples/reel.wav) · [证据](../../../runfold--33f78d6c--p05/evidence/field-results-v3.json) · [评审](../../../runfold--33f78d6c--p05/reviews/README.md) |
| P06 [Sheet Provenance](../../../sheet-provenance--33f78d6c--p06/README.md) | 实用软件 | 用逐行来源标识连接统一表与各源的结构描述 | 对 344 条企鹅观测完成合并、原字节恢复；删除源文件后仍可从 ZIP 追到字段、用户映射和原行。新增 Unicode、CRLF 与长字段反例。 | 已交付 · [体验](../../../sheet-provenance--33f78d6c--p06/examples/palmer/observations.zip) · [证据](../../../sheet-provenance--33f78d6c--p06/evidence/v3-trace.json) · [评审](../../../sheet-provenance--33f78d6c--p06/reviews/README.md) |
| P07 [Spine Walk](../../../spine-walk--33f78d6c--p07/README.md) | 实用软件 | 在 EPUB 容器、包清单、spine 与导航内部目标间解析有向引用 | 公开 EPUB 的 22 个目录条目可达。标题中链接不计入，图片替代文字保留；定位命令可区分同名目录项的源位置与目标。 | 已交付 · [体验](../../../spine-walk--33f78d6c--p07/examples/childrens-literature.epub) · [证据](../../../spine-walk--33f78d6c--p07/evidence/v3-grouped-entry.txt) · [评审](../../../spine-walk--33f78d6c--p07/reviews/README.md) |
| P08 [Plural Press](../../../plural-press--33f78d6c--p08/README.md) | 实用软件 | 按 PO 条目上下文及复数槽逐项比较带格式标志的占位符签名 | Git v2.49.0 德译的 2,335 段格式译文通过，单字符宏变异可定位物理行；27 组 GNU 差分通过，严格单数检查能识别丢失的人名参数。 | 已交付 · [体验](../../../plural-press--33f78d6c--p08/examples/singular-content.po) · [证据](../../../plural-press--33f78d6c--p08/evidence/experiment-v3.json) · [评审](../../../plural-press--33f78d6c--p08/reviews/README.md) |
| P09 [断层花园 · Fault Garden](../../../fault-garden--33f78d6c--p09/README.md) | 游戏 | 沿六角地块定向释放裂隙并在有限操作内触及目标、保全保护区 | 五块地形的最短步数依次为 1、2、2、3、4。引擎对 149 个可达状态检查提示或回退；浏览器实测保存、重开和末关通关。 | 已交付 · [体验](../../../fault-garden--33f78d6c--p09/offline.zip) · [证据](../../../fault-garden--33f78d6c--p09/evidence/browser-v3.txt) · [评审](../../../fault-garden--33f78d6c--p09/reviews/README.md) |
| P10 [纸桥工房 · Bridgecut Studio](../../../bridgecut-studio--33f78d6c--p10/README.md) | 创作工具 | 在二值图案中标记悬空岛、建议连接桥并手工调整雕刻模板 | 下载得到的横桥、竖桥各 11 档都符合标称宽度。手机三倍放大平移后可按原稿坐标搭桥；斜桥保留半毫米栅格的几何误差。 | 已交付 · [体验](../../../bridgecut-studio--33f78d6c--p10/offline.zip) · [证据](../../../bridgecut-studio--33f78d6c--p10/evidence/v3/widths.json) · [评审](../../../bridgecut-studio--33f78d6c--p10/reviews/README.md) |
| P11 [Tag Loom](../../../tag-loom--33f78d6c--p11/README.md) | AI 工作流 | 从有标签样本训练统计文本分类器、显示影响词并记录人工更正 | 纯数字工单可签注、重新建库及保留出处，111 条归档、110 条参与训练。独立留出 42 段，34 次建议中 33 次符合章节标签。 | 已交付 · [体验](../../../tag-loom--33f78d6c--p11/examples/inbox.jsonl) · [证据](../../../tag-loom--33f78d6c--p11/evidence/v3-diagnostics.json) · [评审](../../../tag-loom--33f78d6c--p11/reviews/README.md) |
| P12 [Interval Choir](../../../interval-choir--33f78d6c--p12/README.md) | 实用软件 | 按成员及 IANA 时区合并可用区间、扫描人数阈值与连续最短窗口 | 96 人、四个时区、六周场景中，短表保留两类各 28 个窗口，体积减少 93.1%。选定的固定组与轮替日程可导出 iCalendar。 | 已交付 · [体验](../../../interval-choir--33f78d6c--p12/examples/relay.ics) · [证据](../../../interval-choir--33f78d6c--p12/evidence/ics-readback.txt) · [评审](../../../interval-choir--33f78d6c--p12/reviews/README.md) |
| P13 [Unspool VM](../../../unspool-vm--33f78d6c--p13/README.md) | 基础系统 | 基于栈式字节码和可撤销日志还原指令前的控制与内存状态 | 独立重放读、写和输出事件；中途 HALT 正确终止，按寄存器回退后可完整重放，原长会话实测执行 6,305 条指令，产生 700 笔输出。 | 已交付 · [体验](../../../unspool-vm--33f78d6c--p13/examples/watch.trace.jsonl) · [证据](../../../unspool-vm--33f78d6c--p13/evidence/v3-tests.txt) · [评审](../../../unspool-vm--33f78d6c--p13/reviews/README.md) |
| P14 [影席棋 · Shadow Quorum](../../../shadow-quorum--33f78d6c--p14/README.md) | 游戏 | 轮流安放会沿视线投票的棋子、阻隔已占格，结算连通区 | 浏览器核对十二手试摆到提交。F4 使九格改归朱席，可逐票追到 F3、F2、F1；独立枚举残局的 25 个合法应手并对照和局。 | 已交付 · [体验](../../../shadow-quorum--33f78d6c--p14/offline.zip) · [证据](../../../shadow-quorum--33f78d6c--p14/evidence/browser.json) · [评审](../../../shadow-quorum--33f78d6c--p14/reviews/README.md) |
| P15 [Vowel Glass · 出窑以后](../../../vowel-glass--33f78d6c--p15/README.md) | 视觉与声音 | 逐采样插值声源、基频与三个复数谐振器的中心频率 | 原作 8.96 秒，可试听 2.26 秒时码对齐的 A/B 乐句。边界反例生成 2,401 帧，原作 WAV 保持逐字节一致。 | 已交付 · [体验](../../../vowel-glass--33f78d6c--p15/performance/voice.wav) · [证据](../../../vowel-glass--33f78d6c--p15/evidence/v3.json) · [评审](../../../vowel-glass--33f78d6c--p15/reviews/README.md) |
| P16 [Quill Sort](../../../quill-sort--33f78d6c--p16/README.md) | 基础系统 | 限内存生成游程并按多路归并计量 I/O | 53,546,303 字节输入在 3 路、16 路归并下均与 GNU 稳定排序一致；暂存写入从 214,023,141 减至 107,092,606 字节。低文件描述符上限时自动收窄归并。 | 已交付 · [体验](../../../quill-sort--33f78d6c--p16/examples/events.jsonl) · [证据](../../../quill-sort--33f78d6c--p16/evidence/v3-wide.json) · [评审](../../../quill-sort--33f78d6c--p16/reviews/README.md) |

## 执行、复验与适用边界

环境为 Linux x86-64、CPython 3.12、NumPy/SciPy、Node、Chromium 156、FFmpeg。项目所需版本、数据来源、许可证和复现命令见各自 README。共享登记发生在源码开发前，竞争推送被拒时重新获取记录，三组选题因核心机制相近而改选。项目负责人各自使用独立目录，共 16 人。宿主最多同时运行主智能体和 6 名子智能体。

四项研究各有三位独立评审，分别审查问题及文献、方法及统计、数据和复现。四项工作流项目与五项系统或数据格式项目分别由对应评审复验。三个界面项目由独立评审先读桌面和手机实拍，再审查源码并操作实际成品。以上共 6 位独立评审，覆盖 24 个项目与评审者组合。主智能体另核对成品、冻结源码和发布内容。16 项终审的检查程序均从对应冻结源码重新解包运行通过。[独立复验附件与复播步骤](review-tools/final/README.md)各项目评审页区分初审、缺陷及关闭依据。

纸桥的验证对象是数字切割文件和连通性。标称 2 mm 的一条 45° 斜桥在独立测量中约为 1.416–2.122 mm，实体材料尚需试切。移动端为 Chromium 触屏模拟。音频核验覆盖完整播放、采样和轨迹，未组织真人听评。[两段浏览器播放读数](verification/chromium-audio.json)排程的压力场景为合成名册，日历以独立解析器读回。标签路由按公开文档章节留出核对，尚无组织现场使用数据。四项研究在各自明列的设计、参数与统计口径内解释。

## 保存与恢复

已从远端重新读取研发通过版本，随后发布最终状态与索引。[源码、终评与交付件保存记录](https://github.com/juglanshutao-sudo/codex-random/commit/8c249adb80afaa4bff627dcefe4866187ec54bc7)

从默认分支的本目录打开项目链接。完整判定脚本按 16 个规范记录核对项目身份、评审角色、证据文件、代码摘要与历史提交。[批次校验](verify_delivery.py) · [入口实测](verification/user-entry.md) · [独立复验附件](review-tools/final/README.md)

在完整 Git 克隆的仓库根运行以下两条命令复查交付与共享索引。单项实验从该项目 README 提供的独立目录命令开始。

```sh
python _lab/batches/20261201-33f78d6c/verify_delivery.py
python _lab/catalog/build.py --check
```
