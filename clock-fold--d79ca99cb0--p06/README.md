# Clock Fold

核对一份 Emacs Org 工时记录。输入 Org 文件和 IANA 时区，得到每天的实际工时、重复分钟及发生冲突的原始行号。适合交接班、周报或填写项目工时之前，找出补录、复制或忘记停止的时钟。

[查看夜班审计全文](examples/night-desk.txt) · [每日 CSV](examples/days.csv) · [完整 JSON](examples/night-desk.json) · [演示输入](examples/night-desk.org)

## 快速开始

需要 Python 3.9+，以及系统 IANA 时区数据库。缺少系统时区数据的环境可安装 Python 的 `tzdata` 包。已在 Linux、Python 3.12.14、tzdata 2026c 验证。所有计算在本地完成。

```sh
python3 clock_fold.py examples/night-desk.org --tz America/New_York
python3 clock_fold.py examples/night-desk.org --tz America/New_York --format csv > daily.csv
python3 clock_fold.py examples/night-desk.org --tz America/New_York --format json > audit.json
python3 -m json.tool audit.json
```

将示例路径换成自己的 UTF-8 Org 文件；路径填 `-` 可从标准输入读取。终端报告列出冲突段的起止时间、偏移量、标题路径和源文件行号。可在 Emacs 中用 `M-g g` 跳到该行，检查后修改原文件，重新运行即可。JSON 保存全部有效记录、分段、诊断和计算选项，关闭终端后仍能重开。CSV 只列有计时的当地日期，输出诊断到标准错误。

## 怎样核对分钟

案例为演示编写的纽约编辑部夜班。11 月 2 日 23:30 到次日 02:30 跨越秋季时钟回拨，实际经过 240 分钟。另有相邻的 30 分钟交接。版面、校对记录与夜班重合，导致逐条相加达 310 分钟。

| 列（分钟） | 计算方式 | 示例合计 |
| --- | --- | ---: |
| worked | 至少一条有效记录覆盖的实际时间 | 270 |
| logged | 把每条记录的实际时长相加 | 310 |
| exclusive | 恰有一条记录覆盖，可以直接归给该记录 | 240 |
| contested | 同时有两条或更多记录，暂留待核对；每段只计一次 | 30 |
| excess | 把同一段多算的份数乘以该段时长 | 40 |

三个项目同时运行的 10 分钟只占 10 分钟工时，却会多加 20 分钟。每条记录的 `contested` 指它参与争议的分钟，不能跨记录求和作为待归属时间。JSON 的 `segments[].lines` 保留全部参与者。若两条记录属于同一标题，行号仍将它们区分。两条记录首尾相接时，分界点只属于后一段。

## 审定回拨时段

澳大利亚 Lord Howe 岛的示例中，凌晨 01:50 与 01:55 都出现两次。值班交接人确认第 4 行从第一次 01:50 开始，第 6 行从第二次 01:55 开始。逐条选择后，当天实际工作 **150 分钟**，记录合计 **210 分钟**，其中有争议的实际时间 **50 分钟**。[原始 Org](examples/lord-howe.org) · [已填写的审定表](examples/lord-howe.choices.json) · [已审计的 JSON](examples/lord-howe.audit.json)

```sh
python3 clock_fold.py examples/lord-howe.org --tz Australia/Lord_Howe --format choices > choices.json
```

打开 `choices.json`，按源行和标题路径核对交接证据。每条记录的 `candidates` 列出所有实际时长大于零的组合，并显示带 UTC 偏移的起止时间及秒数。第 4 行的两种解释相差 30 分钟，分别是 3000 秒和 1200 秒。`matches_annotation` 表示是否与原文件的时长注记相符；没有注记时为 `null`。注记有可能过期，程序把选择留给核对人。

在每条记录顶层的 `select` 中填入 `earlier` 或 `later`，仅填已核实的端点。保留 `null` 的端点仍待核查，该条记录暂不进入总数。两个端点都重复时可分别选择。如果要直接体验已审定的样例，可使用随附的表。

```sh
python3 clock_fold.py examples/lord-howe.org --tz Australia/Lord_Howe --choices examples/lord-howe.choices.json
python3 clock_fold.py examples/lord-howe.org --tz Australia/Lord_Howe --choices choices.json --format json > reviewed.json
```

审定表绑定整份源文本的 SHA-256、时区、行号、标题路径、CLOCK 原文和实时候选。不同换行格式可互用；源内容或候选时区偏移改变后，重放会在输出报表前以状态 2 退出。重新导出一份审定表，核实后再填入选择。重放时使用默认 `--fold reject`，保留所有未经核实的部分。审定结果的 `entries[].fold_choices` 记录每个生效的端点选择。

## 时区、语法与诊断

- 先将起止时间按指定时区转换为 UTC，再用实际当地日期分组。回拨可使一个日期短暂重现，跨国际日期变更线也可能跳过整个日期。报告保留 ISO 8601 偏移量及分段的整数秒数。
- 重复的当地时间默认产生 `ambiguous` 诊断并跳过该条记录。已核实歧义都属同一侧时，可加 `--fold earlier` 或 `--fold later`。这是整份输入统一采用的解释，每条受影响记录会有 `fold-resolved` 提示。若一份文件含不同选择，用审定表逐端点处理。
- 春季跳时产生的本地时刻会记为 `nonexistent`。开钟、无法解析的时间戳和非正时长各有行号。保存的 `=> H:MM` 与实际时长不符时，仍使用端点计算并报 `duration-mismatch`。
- 支持独占一行的标准 `CLOCK: [日期 星期 时间]--[日期 星期 时间]`。星期可省略，标题保留原文，支持多级标题和 LOGBOOK。跳过 SRC、EXAMPLE、EXPORT、COMMENT 文本块及 COMMENT 子树。自定义 TODO 关键字配合 COMMENT、Org 宏展开及多文件 agenda 不在此次解析范围。每份输入使用同一个时区。
- 正常生成报告退出 0，即使部分记录需要核对。文件不可读、UTF-8 解码失败或时区无效时退出 2。JSON 的 `diagnostics` 给自动化流程提供每条问题的类别、位置和说明。

## 需求与参照

一位实际用户描述了手动补录后项目相互重叠，也希望找到未关闭的记录。回答给出了 Org 内置的 agenda 检查命令。这个项目面向需要通过命令行批量复算、导出并留下逐段核对依据的人。该帖子是公开需求证据，尚未做用户访谈。[原问题及回答](https://emacs.stackexchange.com/questions/19746/get-a-timeline-of-clocked-time-in-org-mode)

| 查阅的参照与方式 | 借鉴的具体能力 | 本项目的核验和范围 |
| --- | --- | --- |
| Org 官方手册，阅读 clock-in/out、时长注记、clock table 的层级和来源链接说明 | 核对摘要后能找到原始任务 | 样例的三重重叠可沿 5、8、10 行定位。完整路径可跨层读取，编辑仍由 Org 完成。[Clocking commands](https://orgmode.org/manual/Clocking-commands.html) · [Clock table](https://orgmode.org/manual/The-clock-table.html) |
| Timewarrior，阅读 summary 的真实输出示例、按日合计、开区间和纠错 ID | 在核查明细时同时看当天和报告总计 | 同一份样例导出可复算的日报与冲突明细。开钟在任何重跑时间均标记待处理。Timewarrior 还提供活跃时钟和范围查询。[Summary 文档](https://timewarrior.net/docs/summary/) |
| org-analyzer，阅读三层标题、LOGBOOK 原始样例及 CLI 使用章节 | 读取层级时钟，提供独立于 Emacs 的操作入口 | 用文件和标准输入经过同一解析器，对重复标题保留源行身份。本项目专注单文件的离线审计；org-analyzer 还支持目录扫描和浏览器分析。[org-analyzer README](https://github.com/rksm/clj-org-analyzer#readme) |

以上为文档研究。源码、测试和虚构夜班数据均在本项目内编写，未复制三个参照的实现或示例。运行依赖 Python 标准库，时区规则由本机 IANA 数据提供。[Python zoneinfo](https://docs.python.org/3/library/zoneinfo.html)

## 实现与复现

`clock_fold.py` 按时间排序记录起止事件，维护活跃源行集合，仅在正在计时的时段切分当地日界及偏移变化。用集合大小分别累加实际、独占、争议和多记时间。每段的真实端点先保留为整数秒，最后换算成分钟。

```sh
python3 evidence/v0_probe.py
python3 -B -m unittest discover -s tests -v
python3 evidence/replay.py
```

- V0 用独立的逐分钟枚举器检验了跨午夜、重复小时及三重重叠。手算失败条件为两个民用日中任一项不符。[验证程序](evidence/v0_probe.py) · [原始结果](evidence/v0.txt)
- V1 的八个命令行黑箱用例还覆盖了太平洋跳日、回拨到前一天、春季缺时、重复行、相邻端点、异常输入、CSV 及错误时区。回放命令重新生成三个输出并与已保存的 UTF-8 文件逐字节比对。[测试](tests/test_cli.py) · [回放](evidence/replay.py)
- 批次 `20261202-d79ca99cb0`，槽位 P06，项目负责人 `/root/p06`。独立评审的 Lord Howe 案例已加入回归测试，V2 实现逐端点审定，V3 增加候选时长解释和时区候选回放校验。[前后对照与复验](evidence/review-followup.md)。开发采用测试驱动开发、Python unittest 与标准库，无构建步骤。

## 独立验收与本批展示

[已审源码、发现与复验](REVIEW.md) · [批次交付记录](../_lab/batches/20261202-d79ca99cb0/DELIVERY.md) · [作品展览](../_lab/batches/20261202-d79ca99cb0/index.html)
