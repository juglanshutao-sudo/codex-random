# Score Cues · 排练进场表

排练从 A 开始，双簧管还要等几小节？Score Cues 读取总谱的 MusicXML 或 MXL，为每个排练段列出各声部的第一次新起音，以及进入前完整静默的小节数。输出保留谱面小节标签和准确的分数位置，可直接交给排练助理或导入表格。

## 运行

在本目录使用 Python 3.10 或以上的标准库。离线运行，默认向终端输出 CSV。

```bash
python3 score_cues.py examples/duo.musicxml
python3 score_cues.py examples/duo.musicxml --part Vc --format json -o cello.json
python3 score_cues.py orchestra.mxl --part P3 --part P18 -o entrances.csv
```

先运行第一条命令即可看到可用的声部 ID。部分声部没有印出排练号时，程序仍从整份总谱收集记号。输出文件在整份乐谱处理成功后替换。错误写到标准错误流，退出码为 2。重新运行同一份乐谱会得到相同顺序的结果。

[原创双声部样谱](examples/duo.musicxml) · [可以直接打开的示例表](examples/entrances.csv) · [22 声部管弦乐实际输出](evidence/prelude-entrances.csv)

## 怎样读表

| 字段 | 含义 |
| --- | --- |
| `section`, `mark` | 段序号和记号文字。重复字母按出现位置分段。同一位置的多个标签共同标识一段。首小节之前置入虚拟段“起始”时，其作用范围到第一个实际记号。 |
| `mark_bar`, `entry_bar` | 文件内从 1 开始的书写小节序号，可定位弱起、重复印刷编号。 |
| `mark_measure`, `entry_measure` | 当前声部的小节原标签。示例含弱起 `0` 和 `3a`。 |
| `mark_q`, `entry_q` | 从本小节起点计，单位是四分音符。0 表示小节开端，4/3 表示一个又三分之一个四分音符。复拍子中仍使用同一单位。 |
| `part_id`, `part` | MusicXML 声部 ID 与原谱名称。一个分谱内的乐器组按同一声部计算。 |
| `status` | `entry` 表示本段内有新起音。`no_new_attack` 表示本段内未找到；对应进场位置在 CSV 里为空，在 JSON 里为 null。持续音可能仍在响。 |
| `silent_bars` | 从记号到进场（无进场时到本段结束），其中完整且没有演奏音的小节数。排练号位于小节中间时，该小节的剩余部分不计入；整小节的延音也不计为静默。 |

原创样谱中，第一次 A 位于谱面第 1 小节内的四分音符位置 1。长笛组起音在本小节的 4/3，大提琴起音在下一小节的位置 1。最后一次 A 位于 3a，两声部都休止。直接筛选 `--part Vc` 仍会保留只写在长笛分谱上的第一次 A。

## 实际资料与对照

2026-12-01 查阅下列原始资料。需求依据是管弦乐排练中通过记号定位段落、在休止结束处确定声部进场的既有工作流程。

| 参照 | 核对的能力 | 在本项目中的用法和差距 |
| --- | --- | --- |
| MuseScore Studio | 用排练号搜索乐谱，系统文字在总谱顶部及分谱中有不同显示位置。 | 全谱收集同位置记号，再按声部筛选；工具输出独立表格，编辑和显示原谱仍由制谱软件完成。[官方手册](https://handbook.musescore.org/text/rehearsal-marks) |
| Dorico Pro | Suggest Cues 表列出长时间休止后的进场小节，并可在计算中考虑排练号。 | 记录每个排练段的第一个新起音及静默小节，排除他声部的提示音符。Dorico 还能推荐提供提示音的来源，并把提示音写入分谱。[操作手册，第 270–271 页](https://archive.steinberg.help/dorico_pro/v2/en/Dorico_Pro_2_Operation_Manual_en.pdf#page=270) |
| W3C MusicXML 4.0 | 排练文字、方向项偏移、跨声部的时间回退和压缩包主乐谱定位有明确的语义。 | 以书写序号和有理四分音符位置对齐声部，使用容器声明查找总谱。没有实现全套排版与回放。[排练号](https://www.w3.org/2021/06/musicxml40/musicxml-reference/elements/rehearsal/) · [多声部时间回退](https://www.w3.org/2021/06/musicxml40/musicxml-reference/elements/backup/) · [MXL](https://www.w3.org/2021/06/musicxml40/tutorial/compressed-mxl-files/) |
| MakeMusic 官方样谱集 | 发布 Lee Actor 的管弦乐谱《Prelude to a Tragedy》MXL。 | 实际读入 22 声部、41 小节。A 同时出现在双簧管与第一小提琴，两处合成一个段。核对得到双簧管在 25 小节、第一小提琴在 23 小节进入。[出版方样谱](https://www.musicxml.com/music-in-musicxml/example-set/) |

## 计算范围

处理 `score-partwise`。声部之间按书写小节次序对齐，要求各声部小节数相同。每条 `note`、`backup` 和 `forward` 都按当前 `divisions` 推进或回退游标。和弦成员沿用前一个音符的起点。MXL 读取首个声明的根音乐文件。单个总谱 XML 上限为 64 MiB。

每段包含自己的开始位置，到下一个记号之前结束。音高音和无音高打击乐均可产生进场；装饰音按谱面起点计算。带 `tie type="stop"` 的实际延音不重新起音。印作他声部提示的 `cue` 会推进书写时间，但不算演奏。末尾小节线上的记号没有后续乐谱，不产生空段。

结果用于按书写顺序排练。反复、跳房、速度变化与摆动节奏不展开。分声部另存且缺少对应小节的文件不能直接拼成总谱。谱面坐标 `default-x` 只改变排版；时间计算采用当前游标与 `direction/offset`。工具处理结构和时间相关的错误，未进行全量 XSD 验证。

## 验证和复现

```bash
python3 -B evidence/v0.py
python3 -B -m unittest discover -v
python3 -B score_cues.py examples/duo.musicxml -o /tmp/score-cues-demo.csv
cmp examples/entrances.csv /tmp/score-cues-demo.csv
```

发布方原谱保留原权利，仓库中提供数值索引与校验值。复验真实样本需事先下载一次，运行脚本不会联网。

```bash
curl -fL https://wpmedia.musicxml.com/wp-content/uploads/2021/06/ActorPreludeSample.mxl -o /tmp/ActorPreludeSample.mxl
python3 -B evidence/check_public.py /tmp/ActorPreludeSample.mxl
```

验收要求为手算用例逐行一致、重复标记不丢失、缺失进场能表达、错误路径保留已有输出、公开样本重跑的 44 行与保存结果逐字节一致。[实测记录](evidence/public-check.txt) · [迭代记录](ITERATIONS.md)

P05 负责人为本批次 score-cues 项目代理，目录为 `score-cues--6f39c2--p05/`。实现、微型谱例和测试均为本项目原创；外部程序与商业样谱均未打包。使用工具为 Python 标准库、命令行及上列资料。

## 从标记数拍至首次起音

`python3 score_cues.py examples/duo.musicxml --timing` 增加 `wait_q`，单位为四分音符，以最简分数给出。它累计书写的小节时长，扣除标记偏移，再加进入小节内的起音偏移。没有新起音的栏位留空。各声部都省略休止符的整小节使用当前拍号，弱起优先使用实际书写时长；空小节的时长无法确定时命令报告诊断。此数值用于读谱数拍，实际演奏中的速度与延长号由指挥决定。[带时值的排练表](evidence/duo-timing.csv)
