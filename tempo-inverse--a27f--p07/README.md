# Tempo Inverse · 给 MIDI 时间线定位

给已有的 MIDI 乐谱对齐音频注释时，编辑常从秒表读到时间，谱面却只接受整数 tick。输入一份标准 MIDI 文件和标记时间，本工具返回连续 tick、取整后的落点、实际播放时间和带符号的误差。也可以输入 tick 查时间，定位当时生效的速度事件。

项目号 `20261201-a27f6d49-P07`，类别 C，负责人 `/root/p07`，目录 `tempo-inverse--a27f--p07`。需要 Python 3.10+，以下命令在项目目录中执行。两个 MIDI 示例均为本项目原创，可用标准库重新生成。

## 试一次对齐

```sh
python3 tempo_cli.py examples/cue.mid --tick 480 --tick 960 --seconds 0.4999
python3 tempo_cli.py examples/cue.mid --round floor --seconds 0.4999 --json
python3 tempo_cli.py examples/disputed.mid --tempo-tracks conductor --tick 960
python3 tempo_cli.py examples/disputed.mid --conflict first --bounds --tick 960 --seconds 1.1
```

第一份谱每个四分音符有 480 tick。前四分音符持续 500,000 µs，下一拍持续 750,000 µs。tick 480 和 960 分别落在 0.5 秒和 1.25 秒。标记 0.4999 秒位于第一段，最近的整数是 tick 480，已进入第二段，落点比标记晚 100 µs。表尾同时列出查询段和落点段的起始 tick。[完整输出](evidence/demo.txt)

第二份谱在 tick 480 写有两个速度。默认报错并列出来源。只读指挥轨时 tick 960 仍为 1.25 秒；接受全部轨道并选最后一条时为 1.10 秒。启用 `--bounds` 后，两种可能到达时间均可见。在 1.1 秒处，可能的 tick 极值是 864 和 960。[冲突与范围实录](evidence/bounds.txt)

| 操作 | 输入和结果 |
| --- | --- |
| 查看速度表 | 只传文件路径查看 PPQN、总时长、每段起点、微秒/四分音符，以及速度事件所在轨、事件序号和绝对文件偏移。轨和事件从 0 开始，偏移指向事件的 `FF`。默认速度来源显示为 SMF default。JSON 另含文件格式号。 |
| 查询或反查 | `--tick` 取整数，`--seconds` 和 `--us` 接受十进制或分数，各参数可重复。坐标范围从 0 到所有轨最后的结束事件（含两端）。四分音符位置从 0 计。 |
| 量化 | `--round nearest|floor|ceil`，默认 nearest，恰好半 tick 向上。残差以微秒计，等于落点时间减请求时间，正数表示晚到。 |
| 选择速度来源 | `--tempo-tracks all|conductor` 默认 all。Format 1 的异轨速度逐条标注纳入或忽略。选 conductor 时只读轨 0 的速度，其余轨的长度仍计入曲终。 |
| 处理同刻事件 | `--conflict error|first|last` 按轨号、轨内事件序号排序。相同速度可安全合并，并保留全部来源；异值须显式选择。 |
| 观察歧义 | `--bounds` 给出每个查询 tick 可能出现的最早和最晚时间，以及在所有候选解释均能到达某时刻时的连续 tick 极值。极值之间的每一点未必对应某组选择。选定解释决定主结果和有效查询范围。 |
| 接入注释工具 | `--json` 将有理数字段输出为整数字符串或既约分数。错误写入标准错误，退出码为 2；一次多点查询只有全部成功才输出报告。 |

## 时间索引与边界

逐轨累加变长 delta，读取通道消息、running status、元事件和 SysEx。事件受声明的块长限制，未知块、未知合法元事件按长度跳过。轨道必须有最终 EOT。解析器检查状态/数据边界、四字节 VLQ、速度长度、轨数及 EOT。支持 SMF 格式 0 和同步格式 1 的 PPQN 计时。异步格式 2、SMPTE 时基、RIFF 包装均超出本实现范围。输入文件读入内存；时间索引只随速度事件增长。

在 tick 为 `s` 的段首保存累计量 `U`，以微秒乘 PPQN 为单位。对本段 tick `t`，时间等于 `(U + (t - s) × tempo) / PPQN`。反查先对整数段界二分，再解一次线性方程。新速度在变更 tick 本身生效。开始处无速度时使用 500,000 µs/四分音符。构建索引需对 E 个速度事件排序，单次查询以段数 S 为规模，时间为 O(log S)。

`--bounds` 假设每个冲突组可独立任选其中一个候选。各段时长非负，因此每段都取最小周期能同时达到所有 tick 的最早时刻，每段都取最大周期能达到最晚时刻。在相同媒体时刻，慢图给出最小 tick，快图给出最大 tick；若快图已经结束，报告只给出仍可证实的最早 tick 和 `coverage=some`，不把曲终写成可达到的最晚 tick。这些范围用于诊断文件歧义，无法推断作曲者原意。

## 需求、参照与验收

Mido 同时提供轨内 delta tick 和按播放顺序的秒数，pretty_midi 的公开示例按秒指定音符起止。这两种实际接口说明对齐工具需要处理两种坐标。我们据此推断，来源位置和残差能帮助编辑决定是否接受量化。本项目只解释已有时间坐标；仓内 pedal-ledger 研究踏板事件，phase-score 生成音乐。下面三项资料于 2026-12-01 实际查阅。

| 参照 | 本项目对照 |
| --- | --- |
| [Mido · Standard MIDI Files](https://mido.readthedocs.io/en/stable/files/midi.html) | 查阅轨内与播放时的时间单位、默认速度、文件类型和舍入说明。另实跑 Mido 1.3.3 的合并播放迭代，与两次变速前后共 10 个音符事件比较，最大绝对差 1.397 × 10⁻¹⁰ µs。[对照数据](evidence/mido.tsv) |
| [Microsoft · Timing Information](https://learn.microsoft.com/en-us/windows/win32/multimedia/timing-information) | 查阅 time division 高位如何区分 PPQN 与 SMPTE。用构造文件验证 SMPTE 拒绝路径，防止把帧单位当四分音符。 |
| [pretty_midi 项目文档](https://craffel.github.io/pretty-midi/) | 查阅读入 MIDI 和按秒设置音符起止的官方示例，作为以媒体时间定位的使用参照。该工具未参与运行对照。 |

验收覆盖两段手算、每一整数 tick 的精确往返、切换前后与独立播放器的对照、损坏输入拒绝，以及有争议速度对结果的影响。实现入口为 `tempo_cli.py`，解析和索引在 `tempo.py`。复现主要流程只需标准库。

```sh
python3 examples/make_samples.py
python3 -B -m unittest -v
# 可选，仅复现第三方对照时需要安装 Mido
python3 -m venv .venv
.venv/bin/python -m pip install mido==1.3.3
.venv/bin/python compare_mido.py
```

[分阶段的验收记录](docs/stages.md) · [独立复验](docs/review.md) · [最终测试实录](evidence/v3.txt)
