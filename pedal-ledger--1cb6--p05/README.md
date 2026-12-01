# 踏板音符账 · Pedal Ledger

钢琴转录中的一个音可能有两个结束时刻。演奏者松开 E4 时，踏板仍然踩着。在随附的小曲里，键长是 **187.5 毫秒**，直到另一个轨道上的踏板抬起，模型才在 **1125 毫秒**处结束这次发声时长。两者相差 **937.5 毫秒**。本工具将每次起音、松键、承接延音的踏板和结束事件列在同一行，方便在音序器或十六进制编辑器里核对。

![示例曲时间图，蓝色为按键，橙色为松键后的延音，第七行音尾在文件结束时仍未关闭。](evidence/study.svg)

## 立即核对一首曲子

在本目录中使用 Python 3.10 或更新版本，主程序仅使用标准库。原曲、边界样本和报告都可离线使用。

```sh
python3 pedal_ledger.py examples/study.mid
python3 pedal_ledger.py examples/boundary.mid
python3 pedal_ledger.py "my recording.mid" -f csv > notes.csv
python3 pedal_ledger.py "my recording.mid" -f json > evidence.json
python3 pedal_ledger.py "my recording.mid" -f svg > timeline.svg
```

默认文本列出音符和警告；CSV 适合按通道、音高、尾音时长筛选；JSON 提供完整事件字典、速度图、原文件 SHA-256 以及跨轨顺序复算；SVG 可用浏览器直接打开，悬停查看事件编号。命令退出码 0 表示完成分析，2 表示输入、文件或参数错误。MIDI 内容始终只读。重定向的输出应使用新文件名。

原始样本 [study.mid](examples/study.mid) 有 4 轨、7 次起音、2 个通道和一次变速。通道 1 的 C4 在 250 毫秒松开、375 毫秒再击，前次记录获得 125 毫秒尾音。通道 2 的低音同时跨过变速点，踏板未作用于该通道。最后一个 A4 缺少抬踏板消息，确定键长为 625 毫秒，在文件结束时总时长至少为 1000 毫秒。可直接查看 [表格](evidence/study.csv)、[事件依据](evidence/study.json) 或[示例生成代码](examples/make_demo.py)。

## 怎样回到原始事件

| 字段 | 含义 |
|---|---|
| port / channel / pitch | 端口从 0 起，通道从 1 起，音高 60 为中央 C。 |
| onset / release / pedal / end | 起音、松键、松键时生效的踏板下踩、模型结束的事件 ID。T2E4 表示第二轨的第四个事件，计数包含元事件。 |
| key_ms / sounding_ms / tail_ms | 起音至松键、起音至模型结束、松键至模型结束的毫秒数。 |
| observed_ms | 已确认结束的音取完整时长；仍在发声的音取起音至整份文件末端的观测下界。未知的结束或时长在 JSON 为 null、在 CSV 为空。 |
| end_reason / pairing | 结束依据为 key_up、pedal_up、same_pitch_restrike 或 open_at_eof。同键多次按下且未松开时标记 fifo_overlap。 |
| alternate / order_sensitive | 交换同一 tick 的轨道优先级后，受影响音的另一组配对、时长与结束依据。CSV 使用 order_sensitive 和 alt_* 列。 |
| events | JSON 内以 T/E 编号检索；含绝对 tick、毫秒、轨号、轨内序号、从文件开头起算的字节位置以及解码值。byte 指向该事件的 delta-time 起点，包括省略 status 的事件。Note 数据顺序为音高、速度、实际 status；CC 数据为控制号、数值。 |

样本中第三行 E4 的四个证据依次为 T2E2、T2E4、T3E1、T3E2。T2E4 使用 running status。打开 events.T2E4 可看到解码后的 Note Off 及其文件偏移，打开 events.T3E2 可看到 CC64=63。输入文件更换后，请按 SHA-256 重新对应编号。

## 时间、踏板与不确定性

- 支持带 PPQN 的 Standard MIDI File 0/1，解析多字节 delta-time、running status、Note On 速度 0、Set Tempo、MIDI Port、End of Track。已声明长度的 SysEx 和无关元事件被跳过。文件类型 2、SMPTE 时基、截断消息、缺失轨尾等返回错误。
- 将各轨绝对 tick 合并，默认速度为每四分音符 500000 微秒。跨速度段先计算各段 tick 差乘该段速度，再除以 PPQN。累计使用整数，导出的毫秒值保留至小数点后六位。
- 端口、通道分别持有踏板状态。CC64 值 64–127 表示踩下，0–63 表示抬起。踏板踩住且已松键的音在抬踏板或同音再击时结束。若同键尚未松开又出现起音，按先入先出匹配后续松键并给出告警。MIDI 1.0 没有逐个音实例的身份，重叠时的键长依赖此约定。
- 单轨按文件顺序回放。多轨同刻按轨号升序，再按轨内顺序播放。若同端口通道的松键与踏板转换、同音事件、踏板转换之间可能争用顺序，或出现冲突速度，报告列出对应证据，并将轨号降序再播放一遍。两次回放各自保留轨内顺序。[边界样本](examples/boundary.mid) 的键长恒为 250 毫秒，而两次回放得到 250 和 500 毫秒的模型时长。[实际输出](evidence/boundary.txt)
- 三条以上轨道可能存在更多交错顺序；两次复算提供具体反例，不能穷举范围。文件尾只提供观测边界；保持踏板、仍按住的键、孤立松键分别告警。
- 分析对象是以 CC64 驱动的钢琴式音符模型。设备包络、半踏、采样衰减、声学共振和真实手指动作均需额外观测。CC66、CC120、CC121、CC123–127 等会影响某些设备的实际响音，报告在这些事件处标明 outside_cc64_model。SysEx 设置、GM 打击乐通道的专用音色与多声部分配亦不建模。大文件的事件索引和报告按事件数占用内存；SVG 按每次起音绘制一行。

## 需求与对标

一位 MIDI 编辑者公开记录了两条通道的延音踏板遗留问题。他将音序器的控制事件导出 CSV，再按时间与通道排序，才定位到两处遗留踏板。这里将同样的定位操作直接落实为通道状态、原事件编号与文件尾警告。该个案说明工作流确实存在。[原讨论，2018 年 5 月 26 日](https://midi.org/community/getting-started-with-midi-1/repairing-midis)

| 查阅的参照 | 采用的做法及范围差异 |
|---|---|
| [MIDI Association 控制器表](https://midi.org/midi-1-0-control-change-messages) | 核实 CC64 的 63/64 边界；对常见通道模式消息另做模型范围提示。 |
| [Mido 1.3.1 文件文档](https://mido.readthedocs.io/en/1.3.1/files/midi.html) | 核对同步轨、PPQN 和默认速度；保留二进制事件位置便于复查。主程序无需 Mido。 |
| [pretty_midi 钢琴卷帘实现](https://craffel.github.io/pretty-midi/_modules/pretty_midi/instrument.html) | 查阅其按采样列和踏板区间扩展卷帘的实现。本项目输出单次击键及相应证据，支持独立核对相同音高的多次起音。 |
| [Magenta.js 踏板延音实现](https://github.com/magenta/magenta-js/blob/master/music/src/core/sequences.ts) | 查阅 applySustainControlChanges 中同音再击截断的规则。文件末尾仍悬而未决的音在本报告保留空结束值。 |
| [FluidSynth 文件播放器接口](https://www.fluidsynth.org/api/group__midi__player.html) | 实际运行 2.4.4 的内存播放器，截取回调核对两首样本的全部 21 条音符与踏板消息。该项验证了解码与播放次序，未测量声学响度。 |

## 版本与复验

1. **V0** 检验音符轨提前结束后，其他轨上的变速与抬踏板能否完整还原时长。人工预期 250 / 1000 毫秒；三轨二进制探针与断言通过。[结果](evidence/v0.txt)
2. **V1** 提供原曲、四种导出与事件证据；第一轮 11 项回归通过。[文本报告](evidence/v1.txt) · [测试](evidence/v1-tests.txt) · [当时的文件摘要](evidence/v1.sha256)
3. **V2** 独立评审 P06 在 V1 的同刻跨轨松键与踩踏板场景复现静默的 250 / 500 毫秒分歧。加入带事件编号的顺序诊断和跨通道阴性对照。P06 已在两种轨序上独立复验；12 项测试通过。[评审记录](evidence/independent-review.md) · [回归输出](evidence/v2-tests.txt)
4. **V3** 对时间冲突自动用第二种排列重算，按起音证据定位改变的行，并在文本、CSV、JSON 和 SVG 提供差异。增加可发行的二轨边界样本；用 FluidSynth 回放原曲和边界样本独立核对消息。[分歧实录](evidence/boundary.txt) · [外部解码器结果](evidence/fluidsynth.txt)

```sh
python3 -B tests/probe_v0.py
python3 -B -m unittest discover -s tests -v
python3 -B examples/make_demo.py
python3 -B pedal_ledger.py examples/boundary.mid
# 可选，需要系统中安装 FluidSynth 2.x 共享库
python3 -B tests/check_fluidsynth.py
```

目录中的 [smf.py](smf.py) 负责二进制流，[ledger.py](ledger.py) 负责踏板、时钟和顺序复算，[pedal_ledger.py](pedal_ledger.py) 是命令行和导出入口。批次 20261201-1cb6b284 的 P05 负责实现，P06 负责独立审查。项目代码、说明、两首原创 MIDI 与生成报告均依照 [MIT 许可证](LICENSE) 发布。第三方文档及 FluidSynth 仅作参照或本地可选交叉验证，仓库未附第三方曲谱、演奏或音色库。
