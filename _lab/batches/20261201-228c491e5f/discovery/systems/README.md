# 基础系统与工程候选 · 2026-12-01 UTC

调查对象是公开规范、工具和工作流。下列需求是可追溯的工作困难及产品推断，尚无本项目用户访谈或采用率。五个独立探针的源码在 `probes.py`，原始输出在 `results.json`。用 `python3 probes.py` 可复跑，需要 GNU objcopy、FFmpeg libavutil、IANA 时区数据、SQLite 和 Python。此目录记录选题探查，尚未实施产品、独立评审或共享登记。

> 查重后 P13/P15/P16 被替换。有效选题与新实验见 [REPLACEMENTS.md](REPLACEMENTS.md)，下列原条目仅保留早期证据。

## P13 · Parse Fork 文法冲突见证（G）

**使用场景和依据。** DSL 作者改动表达式优先级或可选语法后，需要找出解析器究竟在读到哪个 token 时存在两种动作。GNU Bison 用悬空 else 演示了开发者实际会遇到的冲突，Lark 的严格模式会因冲突拒绝构造解析器。工具目标是让人修改文法后重跑同一输入，查看冲突出现及消失的原因。[GNU Bison](https://www.gnu.org/software/bison/manual/html_node/Shift_002fReduce.html) [Lark](https://lark-parser.readthedocs.io/en/latest/how_to_use.html)

**优秀参照、能力与取舍。**

- Bison 的状态报告结合产生式项目和反例。项目对照逐步打印冲突的动作及其前提，暂让语义动作与优先级指令交给生产解析器。[Bison 状态报告](https://www.gnu.org/software/bison/manual/html_node/Understanding.html)
- Menhir 的解释能给出含非终结符的文法路径和冲突 token，这一点提示应区分可行前缀和完整歧义句。项目拟分别输出已验证的句子、已触发的表项和搜索上限。[Menhir 手册 §6](https://gallium.inria.fr/~fpottier/menhir/manual.html#sec63)
- Lark 提供 LALR 和严格冲突检测。项目聚焦可见的 LR(0) 核心、FOLLOW 集与 SLR 表，保留可重播语法，不提供正则词法碰撞诊断。[Lark](https://lark-parser.readthedocs.io/en/latest/how_to_use.html)

**机制与 I/O。** 输入小型已分词 CFG、起始符、可选测试句及搜索预算。计算 nullable/FIRST/FOLLOW、LR(0) 闭包与 GOTO；按 FOLLOW 产生 SLR ACTION 多值表。输出项目集、冲突坐标、终结符前缀和运行栈。完整见证需回放两条不同动作序列并接受同一输入；仅展示多值表时保留「文法歧义未证实」。路径语言与元数据面向课程实验，CLI 文本、JSON 可分别复查。

**难点、条件与验证。** 空产生式、相互递归和相同输入上的不同栈不能在搜索中误去重；LR(1) 但非 SLR(1) 的文法能产生表冲突却未必歧义。限定状态、深度与配置数，触限报告不确定。金标准包括表达式、dangling else、已消歧分层文法和经典 S→L=R|R、L→*R|id、R→L。验证对齐集、回放栈、比较简短句独立解析枚举；同一字符串的两棵树方可作为歧义证明。Python 标准库即可做核心。探针用独立区间递归求出 n+n 一棵树、n+n+n 两棵，后者分别为左结合和右结合。尚未验证完整 SLR 构表。

## P14 · Flash Atlas 稀疏 Intel HEX 映像核对（G/C）

**使用场景和依据。** 固件工程师合并多个链接输出，文件行不同可能表示相同地址内容，错误的合并策略又可能悄悄覆盖一段内存。SRecord 的示例实录了同一地址被两个输入写为不同值的诊断。[SRecord 实际命令示例](https://srecord.sourceforge.net/man/man1/srec_examples.1.html)

**优秀参照、能力与取舍。**

- SRecord 区分相同字节重复和矛盾写入，识别非升序记录。项目对照其语义，额外保留来源文件、行号、区间证据和可复核的输出映像。[srec_cat](https://srecord.sourceforge.net/man/man1/srec_cat.1.html)
- Arm Keil 说明长度、校验和和基址记录如何生效，适合作为读写边界依据。项目同时验证入口记录与稀疏洞，需独立检查未覆盖的方言。[Keil](https://www.keil.com/support/docs/1584/_hlp_hexfile.htm)
- IntelHex 提供 error、ignore、replace 重叠策略。项目提供逐区间审阅，矛盾写入返回出错而不落盘，保持命令行为确定。[Python IntelHex](https://python-intelhex.readthedocs.io/en/latest/part2-6.html)

**机制与 I/O。** 顺序解析一到多个 HEX 文件的 00–05 记录、每文件基址和入口元数据，形成带来源的稀疏地址跨度，区分同值重叠、异值重叠、空洞和显式零。输出地址图、两映像差异、冲突的两个来源与经过重新解析验证的规范 Intel HEX。以稀疏内容及入口语义相等作为往返判据，格式、原始行长和顺序另计。该工具处理文件，不操作硬件。

**难点、条件与验证。** 02/04 基址切换、03 与 05 的入口语义需要明确；64 KiB 边界、32 位回绕、稀疏高地址和被重叠切开的区间要有确定处理。对未实现的回绕输入可明确拒绝；同一文件无 EOF、EOF 后记录、损坏校验、入口冲突和写入中断分别测试。用 GNU objcopy 交叉验证一组自造合法映像，检查分段基址/线性基址等价、固定点再规范化、行重排仅在不改变基址上下文时语义相等。探针用自造 HEX 在 0x00010000 放入 AB、0x60000010 放入 C，GNU objcopy 得到对应两个 S3 数据记录；同一输入校验字节损坏后退出码 1。此证据验证文件解释，不代表已在开发板运行。

## P15 · Frame Ledger 剪辑交接时码核对（D/C）

**使用场景和依据。** 后期剪辑从 Premiere 向另一套系统交付 CMX3600 EDL，需要准确的源素材和成片时码。Adobe 明确要求交接前检查素材时码，OpenTimelineIO 的文档进一步说明 EDL 常需由调用方指定帧率。[Adobe Premiere 交付工作流](https://helpx.adobe.com/premiere/desktop/render-and-export/export-files/export-a-project-as-an-edl-file.html) [OTIO 的 CMX3600 读取参数](https://opentimelineio.readthedocs.io/en/v0.16.0/tutorials/otio-plugins.html#cmx-3600)

**优秀参照、能力与取舍。**

- FFmpeg libavutil 在 NTSC 倍率下转换 drop-frame 编号并处理 24 小时循环，是帧数与标签相互验证的独立基准。[FFmpeg 时间码 API](https://ffmpeg.org/doxygen/6.1/timecode_8h.html)
- OpenTimelineIO 的 CMX3600 adapter 支持读写并用明确的速率解码。项目输出保留原行、卷号、源和成片双时间轴及逐帧差异，范围先限定到单视频轨常速直切。[OpenTimelineIO](https://github.com/OpenTimelineIO/otio-cmx3600-adapter) [适配器文档](https://opentimelineio.readthedocs.io/en/v0.16.0/tutorials/otio-plugins.html#cmx-3600)
- Premiere 的导出界面覆盖轨道与过渡，说明流程需要揭示未审计的轨或变速。对溶解、变速标注和音轨应报出原行及未覆盖原因，避免生成虚假通过。[Adobe](https://helpx.adobe.com/premiere/desktop/render-and-export/export-files/export-a-project-as-an-edl-file.html)

**机制与 I/O。** 输入 CMX 文本、明确有理帧率、FCM 模式与可选跨日设置。将合法 SMPTE 时码转为整数帧，校验 source/record 的半开区间时长、相邻 record 区间空隙/覆盖和同轨行序。输出含逐剪切点帧数、问题位置与累计时长的表和 JSON。保留未解释记录及原始标签。与仓库已有 cutback-room 的排序解谜对应不同的目标用户和输入；此处读编辑系统已有的 EDL，为后期交接给出差错定位。

**难点、条件与验证。** 十分钟例外、分钟起始跳号、59.94 每次跳四个标签须用整数运算；24h 跨日、非 drop 模式与 FCM 声明要清楚处理。未知帧率不能猜测，导出端可能使用冒号配合 FCM，因此需区分文本方言与逻辑编号，冲突显式提示。测试 24/25、30000/1001、60000/1001、有源卷号切换、成片重叠和不支持事件的样本；交叉对比 libavutil，枚举 10 分钟完整周期及 24 小时边界。探针调用本机 libavutil.so.59 原函数，29.97 编号 1799→00:00:59;29、1800→00:01:00;02、17982→00:10:00;00、107892→01:00:00;00。59.94 的第 3600 帧为 00:01:00;04。目前验证标签，尚未对真实 Premiere 工程做往返。

## P16 · Civil Window 民用周期计划审计（C/G）

**使用场景和依据。** 每天按当地钟点运行的备份、营业检查与报表跨时区偏移切换可能跳过或重复，同一事件与每 24 小时运行语义不同。EventBridge Scheduler 文档有 recurring cron 与 rate 调度示例，明确讨论跳过和重复时刻。目标是上线前离线对比策略；能验证的是计划映射，而实际任务执行还受调度器和服务可用性影响。[Amazon EventBridge Scheduler](https://docs.aws.amazon.com/scheduler/latest/UserGuide/schedule-types.html)

**优秀参照、能力与取舍。**

- Python zoneinfo 使用 IANA 数据、支持 fold，提供候选映射基础。项目另记录输入、UTC、当地偏移、规则版本或来源摘要。[Python zoneinfo](https://docs.python.org/3/library/zoneinfo.html)
- dateutil 暴露 datetime_exists、datetime_ambiguous 和偏移量前移策略，可以用作日期线和半小时跳变的核对对象。[dateutil 时区工具](https://dateutil.readthedocs.io/en/stable/tz.html)
- EventBridge Scheduler 将 cron 当地钟点和 rate 时长分开。项目对照不同策略列出每次实际候选时间，不声明兼容云端触发；iCalendar 的递归规则对无效本地时间另有明确规定，若选择模拟该规则须明确是何种属性。[AWS 调度规则](https://docs.aws.amazon.com/scheduler/latest/UserGuide/schedule-types.html) [RFC 5545 §3.3.10](https://www.rfc-editor.org/rfc/rfc5545#section-3.3.10)

**机制与 I/O。** 输入 IANA 区域、日期区间、当地时刻、星期集合，以及 gap 的跳过/按偏移变化量前移和 fold 的较早/较晚/两次政策。按本地日历生成候选，两个 fold 都转 UTC 并往返过滤，按 UTC 去重，再比较两个策略的间隔与差异。输出每个当地候选和实际瞬时、一条为何省略/重复的证据、两个策略的差异及机器可读报告。

**难点、条件与验证。** 墙钟重复不能按本地 datetime 哈希去重；偏移跃变可能是 30 分钟或整整一天。策略前移可能使两天工作指向同一瞬时，保留两个来源并报告碰撞。时区规则会变，需记录数据来源和版本/哈希，远期运行仅代表该快照。探针实测 2024-03-10 纽约 02:30 有零个 UTC 原像，秋季 01:30 有两个相差一小时；Lord Howe 的 01:45 两原像相差半小时，2011-12-30 下午的 Apia 有零个；Kathmandu 同类日期有一个。后续以 zdump 展开转换并以 UTC 分钟栅格独立逆推，覆盖日界、跨年与无 DST。无需联网调度权限。

## 备选 · Join Lens SQLite 索引反事实实验（G/C）

**需求与参照。** 数据库作者常面对返回结果相同、代价悬殊的查询。SQLite 展示了错误基数估计造成的优化困难，提供真实循环/访问量分析，功能依赖编译选项。PostgreSQL 展示 EXPLAIN 的代价与实测之别及平台差异。DuckDB 提供执行时各算子的基数与时间。项目借鉴实测和透明标注，聚焦 SQLite 内建可运行的同一数据快照比较，记录计划原文、返回值摘要、VM 级计数和索引空间代价。[SQLite Profiling](https://www.sqlite.org/profile.html) [PostgreSQL EXPLAIN](https://www.postgresql.org/docs/current/using-explain.html) [DuckDB Profiling](https://duckdb.org/docs/2.0/dev/profiling)

**机制与 I/O。** 输入种子、数据规模/分布和索引方案，生成固定只读工作负载，在同一初始快照副本中分别构建索引，用同一组参数对照结果与成本；导出复现清单、引擎原始计划、结果摘要、存储页数及负载分位数。技术难点是规划器与统计信息随版本变化、带 ties 的排序和 NULL 会导致错误的结果比较。无 ORDER BY 的结果用保留重复项的多重集；带排序契约的用有序结果。计数区分 VM 进度回调和实际行访问，计时单独报告冷热条件。实测 50 个账户、5000 行 visits，选择 13 号账户某五天，结果均为 5，SQLite 3.53.1 进度回调频率 1 的计数由 20624 变为 38；引擎计划从 SCAN visits 变为双列覆盖索引的 SEARCH，无法从单次样本推断墙钟加速比。验收须加偏斜、低选择率及索引无益或因空间而得不偿失的反例。[SQLite 查询计划](https://www.sqlite.org/eqp.html) [覆盖索引](https://www.sqlite.org/queryplanner.html)
