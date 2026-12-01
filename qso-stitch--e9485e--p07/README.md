# QSO Stitch · 两本通联日志的核对台

活动结束时，野外电脑保存了发出的序号，台站电脑保存了收到的序号和 QSL 状态。两台钟差了几秒，相同电台又在短时间内呼叫了两次。QSO Stitch 从两份 ASCII ADI 导出中建立候选对，生成可再次导入的合并日志、逐条来源和一份供操作员核对的纸面式清单。整个流程只需 Python 3.10+ 标准库，可离线运行。

## 走一次样本流程

从本目录运行。输出目标必须是一个新目录，父目录须存在。

```sh
python3 -B stitch.py samples/field.adi samples/shack.adi --seconds 15 --out first-pass
cat first-pass/review.txt
```

第一轮含左右各 5 条。L1/R1 是同一呼号、频段、模式且相隔 8 秒的孤立候选。默认保留野外日志的时间与 RST，把台站日志独有的 QSL_RCVD 和扩展字段补入。N0RPT 在 20 秒内出现两次，4 条候选边全保留供核对。N0ERR 的 UTC 时间无效，输出单列并标出原因。第一轮生成 **9 条记录**。[第一轮输出](evidence/initial/review.txt)

[纸卡转录](samples/field-card.txt) 写明两次交换的是「发 6 收 31」和「发 7 收 65」，并确认跨午夜那条的台站 UTC 时间及信号报告。可以复制 `first-pass/decisions.template.json`，把 L2/R2、L3/R3 的 `action` 改为 `merge`，在 L1/R1 的 `take_right` 填 `["@START","RST_RCVD"]`。其余行保留。下方命令用已按纸卡填写的样本重跑。

```sh
python3 -B stitch.py samples/field.adi samples/shack.adi --seconds 15 \
  --decisions samples/operator-decisions.json --out checked
cat checked/merged.adi
python3 -B verify.py
```

复核后为 **7 条记录**，输出第 1 条采用次日 00:00:06 UTC、RST 599，第 2、3 条分别含发收序号 6/31、7/65。操作员可以把任何孤立配对改为 `hold` 以保留两条原记录。未填写的候选使用首轮规则，一个来源只能参与一对合并。[裁决样本](samples/operator-decisions.json) · [产出日志](evidence/adjudicated/merged.adi)

## 查看交付件

| 文件 | 如何使用 |
|---|---|
| merged.adi | 可送回支持 ADI 的日志程序。按左侧原顺序写记录，随后追加右侧尚未配对的记录。 |
| review.txt | 按候选查看两端全部字段、UTC 差、是否孤立和当前决定。L/R 编号从各自文件的第 1 条通联算起。 |
| audit.json | inputs 含文件名、SHA-256 和完整原始头部。candidates 保存每一候选的字段冲突、类型、双方原值和裁决。outputs 将每一条输出映射到一条或两条原记录。invalid_keys 给出排除理由。 |
| decisions.template.json | 可复制编辑的原始默认裁决。绑定左右文件 SHA-256 和容差，更换文件、顺序或容差后，从新模板开始。 |

## 匹配与保存规则

- 键为 CALL、BAND、MODE、SUBMODE，比较时去首尾空白、忽略大小写，缺失 SUBMODE 只匹配另一条缺失 SUBMODE 的记录。呼号中的 /P 等后缀有区别。两边均有 STATION_CALLSIGN、PROP_MODE 或 SAT_NAME 时，对应值互相矛盾的记录分别保存。
- QSO_DATE 和 TIME_ON 按 UTC 计算绝对时间，可跨午夜。HHMM 在比较时取该分钟的第 0 秒，原字段保留其精度。默认容差 60 秒，含边界；用 `--seconds 0` 要求时间精确相等。QSO_DATE、TIME_ON、CALL、BAND 或 MODE 缺失，或日期时间无效时保留独立记录。
- 右侧按键分组并按时间排序；在容差窗口中查找所有边。只有两端度数均为 1 才自动配对。同侧内部重复均保留。高密度输入超过 200,000 条候选边会停止，可收紧容差，或按完整呼号组拆分两份日志。
- 冲突默认取左侧非空值，左侧空值由右侧填入；任一侧独有字段保留。可在 `take_right` 指定冲突字段（以清单中的大写名称填写）。`@START` 同时选择右侧日期和时间，避免跨午夜时拼出错误时间。可用 `hold` 保留双方的全部原值。
- 字段按声明的 ASCII 长度读取，支持跨行、大小写标签、零长度、可选类型标识、含空格的字段名和字段值内的字面 `<EOR>`。读二进制再解码，值内 CRLF 原样保留。输入的 USERDEFn 按定义名合并并重新编号。输出头部标明生成程序，其余输入头部逐字记录在审计文件。普通字段间自由文本按 ADI 注释处理。未知 QSO 字段与类型按普通字段处理。
- 本工具做结构解析及匹配键检查。其他字段沿用输入，接收端的模式表、必填项、枚举和认证要求由对应日志软件决定。FREQ 缺 BAND 时请核对原导出；程序不会推算频段。现场样本为本项目编写的教学数据；另含一条 ADIF 规范的公开示例记录。

## 错误与恢复

解析失败时退出码为 2，错误会指出文件、字节偏移和行号。检查上一字段声明长度、EOR 及数据是否为 ASCII。非 ASCII ADX/UTF-8 数据应在原日志程序重新导出为 ASCII ADI。对含未闭合或无法识别尖括号的自由文本，本工具采取严格停止策略。不同声明争用同一自定义字段、或 APP 字段类型不一致时，先在源文件副本或日志程序中统一类型或名称。处理无效通联时间时可依据原始证据修正副本，再从新模板核对。整个产出在同一文件系统的临时目录中写完并重读；失败不会发布部分结果。已有输出目录始终受保护，重跑须使用新目标。

## 复现证据

V0 探查在规范 WN4AZY 记录中放入字面结束标签，再用 2×2 的时间对照演示最近配对的歧义。运行 `python3 -B v0/probe.py` 即可重现。V1 的 `python3 -B verify.py` 从独立临时目录调用正式 CLI，复跑两轮样本、比较保存的四种输出，并测试规范记录、时差边界、子模式和本台呼号、拒绝陈旧或相互矛盾的裁决、畸形输入、失败后重试与已存在的输出保护。[V0 输出](v0/output.txt) · [测试输出](evidence/verification.txt) · [参照与来源](docs/sources.md)

## V2 · 核对完整通联时段

一侧有 TIME_OFF 或 QSO_DATE_OFF 时，日期、开始时间、结束日期及结束时间作为同一组保留。两侧开始时刻相同且只有一侧给出结束资料时，整组选有资料的一侧；时段证据矛盾时，即使是一对孤立候选，首轮也将双方保留。操作员核实后可将对应模板行的 `action` 改成 `merge`，并把 `interval_source` 设为 `left` 或 `right`。若所选来源没有结束时间，合并记录仍为结束时间未知；双方可在首轮产物和原日志中复核。带结束资料时禁止使用 `@START` 或逐项选择结束字段。

显式结束日期早于开始时间的记录单列为无效键。省略结束日期且结束钟点早于开始钟点时，按 ADIF 次日结束规则处理。原评审的 10:00:10 与 10:00:00–10:00:05 反例首轮输出两条；人工选右得到完整 5 秒，选左则仅保留 10:00:10 起点。11 组回归覆盖显式/隐式结束日、跨午夜 5 秒和三边歧义链。[P14 初审](docs/reviews/p14.md) · [V2 实跑](evidence/verification-v2.txt)

## V3 · 复核时长与接收端读回

含结束资料的候选现在会在 review.txt 和 audit.json 中并排显示两个来源的 UTC 起止、秒数、结束日依据，以及合并时选用的来源。开始与结束都只精确到分钟时，0 秒表示两个已记录的时刻相同；实际通联的秒数仍取决于原始记录精度。[四种时段的核对清单](evidence/interval-checked/review.txt)

```sh
python3 -B stitch.py samples/interval-left.adi samples/interval-right.adi \
  --seconds 10 --out interval-review
python3 -B stitch.py samples/interval-left.adi samples/interval-right.adi \
  --seconds 10 --decisions samples/interval-decisions.json \
  --explicit-end-dates --out interval-final
```

`--explicit-end-dates` 会在现有 TIME_OFF 足以确定结束日期时把推定日期写成 QSO_DATE_OFF，并将每个新增值列于 audit.json 的 outputs。原已明确的结束日保留。结束时刻未知时无法补日。此选项解决了一个实际读回差异：独立解析器 adif-io 0.6.1 对未写结束日期、起止都为 16:30 的样本算出 86400 秒；显式输出后，两边对四组资料的读回均为 5、5、10、0 秒。另测该解析器读回含空格的自定义名时省略了 Rig note 与 Rig watts；合并 ADI 和原始审计保有这两项。外部接收端的字段能力会影响它自己的导入结果。[逐文件读回记录](evidence/interop.txt) · [显式日期的逐条来源](evidence/interval-explicit/audit.json) · [12 组离线验证](evidence/verification-v3.txt)
