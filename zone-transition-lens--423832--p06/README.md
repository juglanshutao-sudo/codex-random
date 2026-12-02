# Zone Transition Lens · 本地时间日志的 UTC 重建

岛上的仪表先记下 01:55，再记下 01:35。澳大利亚豪勋爵岛在 2024 年 4 月 7 日回拨了半小时，这两个本地时刻各有两种 UTC 解释。如果知道记录按事件发生次序写入，四种组合中只有一种成立：前一日 14:55 UTC，接着 15:05 UTC。

这个离线命令行工具读取一列按因果次序排列的本地时间，列出每行所有可用解释，并计算能串成完整年表的选项。遇到断档导致的歧义，会给出两份不同的可行年表。面向需要核对设备日志与地方时间导入结果的工程师。

## 直接体验

在本目录运行。需要 Python 3.10+ 标准库，实测 CPython 3.12.14 / Linux。演示自带 2026c 时区快照。

```sh
python3 -B demo.py rollback
python3 -B demo.py missing --json
python3 -B demo.py skipped
python3 -B -m unittest -v
```

|样例|观察结果|
|---|---|
|rollback|豪勋爵岛的两次读数各有早晚两支。前后顺序恰好留下 1 条全程路径。|
|ambiguous|只留下一次 01:45 读数时，有相隔 30 分钟的两种解释。|
|missing|伦敦的回拨时段丢失了部分读数，剩余两行局部时间均有歧义。4 种独立配对中有 3 条满足全程顺序。|
|skipped|萨摩亚跳过了 2011-12-30，当地中午没有 UTC 候选；报告在第二行定位首个无解前缀。|

[豪勋爵岛实际终端输出](evidence/rollback.txt) · [伦敦断档案例的完整 JSON](evidence/missing.json)

## 处理自己的日志

```sh
python3 -B lens.py --zone Europe/London --json examples/missing.csv
python3 -B lens.py --tzif /usr/share/zoneinfo/Australia/Lord_Howe examples/rollback.csv
python3 -B lens.py --zone Pacific/Apia --order nondecreasing - < examples/skipped.csv
```

CSV 使用 UTF-8，表头为 `event,local`，事件名可重复。每行接受无 UTC 偏移的 ISO 本地日期与时分，可带秒及最多六位小数。例子见 [原始日志](examples/rollback.csv)。保持设备记录的次序；按钟面时刻排序会丢失回拨证据。一个文件使用同一时区。默认约束为 UTC 严格递增；同一记录精度内可能发生多个事件时，可用 `--order nondecreasing` 允许并列。参数 `--tzif` 读取指定编译文件；`--zone` 按系统 TZPATH 和可用的 tzdata 包查找。报告写出输入文件 SHA-256，便于核对历史版本。

|退出码|结果|
|---:|---|
|0|唯一可行 UTC 年表|
|1|多条可行年表；报告给出最早与最晚的完整见证|
|2|读取、格式或参数错误；诊断发往 stderr|
|3|无可行年表；给出首个可证矛盾的前缀与原因|
|4|时区资料有未指定区段，无法判定完整解集|

JSON 的 `events[].candidates[].viable` 表示该候选能否出现在一条从头到尾的年表中。值为 null 表示资料不完整。`paths.count` 对最多十亿条路径给出精确数值；超过时报告下界 1,000,000,001，`exact` 为 false。`fork_rows` 是有多个全程可用解释的行号。输出样例中的两份见证仅取分量最早与最晚的完整路径；中间路径仍计入总数。

## 计算与覆盖

1. 独立解码 TZif 主数据块的转场秒、类型索引、历史偏移和缩写。对每个不同偏移反推 UTC，再检查该 UTC 是否确在使用此偏移的半开区间。由此保留非整小时、历史秒级偏移和连续回拨的多个解。
2. 首个转场之前按类型 0 解释。最后一个显式转场开始按文件内非空 POSIX 尾规则解释，由 Python zoneinfo 对这条规则求值。输出用 `type-0`、`table`、`footer` 标明来源。存在转场但尾规则为空时，超出表的范围标为未指定。全文件没有转场且没有规则时采用类型 0。带占位缩写 -00 的区段保留不确定性。
3. 从前往后传播可达候选与截断计数，再从后向前剔除没有后继的候选。只需相邻行满足顺序就能构成全程链。保留的每个候选都位于至少一条完整路径上。对未指定区段在支持的 ±26 小时偏移范围内作保守放宽；放宽后仍矛盾的前缀足以证明无解，其余有缺口的情形保留 `unknown-coverage`。

按每行的 UTC 候选个数 k，顺序传播的时间和空间均为 O(行数 × k)，不枚举路径组合。时区反查另需遍历本区历史偏移并对转场时刻做二分查找。输入使用公历、POSIX 时间线和 0002 至 9998 的本地年份。拒绝带闰秒计数的 right/ 文件、超出偏移范围的时间类型和超过 16 MiB 的 TZif；对带未知规则缩写的未来区段保守处理。项目支持日志回溯，时间规则更新后可以换入另一份编译文件重跑。设备时钟漂移、日志乱序或混用多个时区都需要额外输入才能还原。

## 需求与对照

以下资料于 2026-12-01 核对。

|资料与观察|本项目的实现与差距|
|---|---|
|pandas 的本地化接口提供按次序推断回拨的选项。公开工单 #47398 给出伦敦回拨附近缺失读数的序列。阅读接口与工单中的复现输入。 [pandas 接口](https://pandas.pydata.org/docs/reference/api/pandas.DatetimeIndex.tz_localize.html) · [工单与样本](https://github.com/pandas-dev/pandas/issues/47398)|我们将缺测样本简化为 4 行，交付仍然可行的 3 条路径的数目及端点见证。产品判断是导入者需要查看歧义的范围；未开展用户访谈。|
|PEP 495 定义回拨重叠与折叠位，说明回拨不一定来自夏令时，也不一定相差一小时。阅读定义，并以本机 ZoneInfo 做 UTC 往返核查。 [PEP 495](https://peps.python.org/pep-0495/)|在转场表上直接反解，并联合约束多行候选。未实现 Python datetime 的其他算术 API。|
|RFC 9636 第 3.2、3.3 节定义显式表、尾规则、未指定区段的语义。阅读相关规范与互操作说明。 [RFC 9636](https://www.rfc-editor.org/rfc/rfc9636.html)|每个候选携带来源，缺失覆盖会单独报告。解析范围集中在无闰秒的民用区文件，未实现完整格式一致性检查器。|
|IANA tzdb 按地区维护历史规则并随政府决定更新。读取实际编译快照，核对系统发行的版本。 [IANA 数据工作流](https://data.iana.org/time-zones/tz-link.html)|本地固定快照可重演同一次诊断。规则代表发行时所知历史与未来安排。|

项目源码、CSV 场景、检验与展示输出为本批自编。三个编译文件来自系统 tzdb 2026c，沿用 IANA 时区数据的公有领域状态；以 Base64 存放，每个文件有独立 SHA-256。演示在临时目录解码，再调用与用户一致的 CLI。[快照清单](examples/tzif-2026c.json) · [IANA 数据说明](https://data.iana.org/time-zones/tz-link.html)

[阶段与验证记录](ITERATIONS.md) · [独立审查与复验](../_lab/batches/20261201-423832b170/reviews/P06-functional.md)
