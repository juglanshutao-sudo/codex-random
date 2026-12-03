# 三线相会

**《桥面上的三滴雨》** 是一首给木舌、簧片与玻璃三个合成声部的原创速度卡农。三个声部弹同一条旋律，各守自己的拍速。选择相会的那一个音，求解器算出各自该在第几秒入场。

| 作品 | 先听 | 跟谱 | 听什么 |
| --- | --- | --- | --- |
| 桥心 · 9.2 秒 | [立体声 WAV](demo/middle/mix.wav) | [时间标尺](demo/middle/ruler.png) · [可演奏 MIDI](demo/middle/performance.mid) | 左边的低音先入场，右边的高音追上它。第 4 秒三个 A 音同时落下，之后高音先走。 |
| 对岸 · 9.2 秒 | [立体声 WAV](demo/end/mix.wav) | [时间标尺](demo/end/ruler.png) · [MIDI](demo/end/performance.mid) | 木舌独奏延长；等到第 8 秒，三个 D 音一起奏出终止音，然后依次收音。 |
| 折返 · 8.2 秒 | [立体声 WAV](demo/switch/mix.wav) | [时间标尺](demo/switch/ruler.png) · [MIDI](demo/switch/performance.mid) | 第 4 秒第一次聚拢。两侧声部各自进入主题拍位 6 时交换速度，第 7 秒再次聚拢。 |

**一次听完五个现场。** [11.5 秒对照样带](demo/atlas/comparison.wav) 直接从三版混音截取，每个片段从起点过 1 秒抵达比较拍，片间静默半秒。整条样带在 1.0 秒先播 A/n03 与 C/n00 的偶然齐奏，3.4 秒播 n06 的三声部会合，5.8 秒听《桥心》只有 A 抵达 n13，8.2 秒听《对岸》三个 n13 齐奏，10.6 秒听《折返》再会。播放前可先遮住后面三处描述。[逐帧索引](demo/atlas/cues.csv)

想沿着单一旋律听，先放《桥心》的 [木舌低音](demo/middle/A.wav)、[簧片中音](demo/middle/B.wav) 或 [玻璃高音](demo/middle/C.wav)，再回到立体声版。每个文件都从作品时间零点开始，前导静音保留入场关系。可用任意支持 PCM 的播放器或 DAW。耳机便于追踪左右两端。完整 [演奏提示与主题谱](PERFORMANCE.md)。

## 改动相会位置

需要 Python 3.10 或更新版本。求解和 CSV 导出只用标准库。生成或核验 WAV 需要 NumPy，生成时间尺需要 Pillow；系统须有中文字体，本机用 Noto Sans CJK。其他系统可将环境变量 `CANON_FONT` 指向中文字体。所有命令从本项目目录执行。

```sh
python -m pip install -r requirements.txt
work=$(mktemp -d)
python canon.py examples/middle.json "$work/middle"
python canon.py examples/end.json "$work/end"
python canon.py examples/switch.json "$work/switch"
python audit.py examples/switch.json "$work/switch"
```

把 `examples/middle.json` 复制到同一目录，在其中两条会合的 `note` 字段都将 `n06` 改为 `n13`，就完成从桥心到对岸的改谱。每条要求连接两个声部，使用同一主题编号与同一边沿。拍位从 0 起算，`n06` 是起拍后的第 4 拍位置，`n13` 位于第 8 拍。保留原有两条并添加句末的两条，会得到以下反例。

```sh
python canon.py examples/impossible.json "$work/conflict"
# 预期退出码为 3，在输出目录生成 solution.json。
python audit.py examples/impossible.json "$work/conflict"
```

[冲突证书](demo/impossible/solution.json) 指向具体两条要求。中段要求 B 比 A 晚 1 秒入场；句尾要求 B 比 A 晚 2 秒。沿 A→B→A 相加为 1 − 2 = −1 秒，绕一圈却没有回到零，因而已能排除整组要求。`examples/switch.json` 改变主题拍位 6 之后的秒/拍，保留两处会合要求。

| 输入/输出 | 约定 |
| --- | --- |
| [主题](examples/theme.json) | `at` 是从开头量起的主题拍数，`duration` 为拍数，`midi` 采用 MIDI 音高，`accent` 为线性力度倍率。主题为单声部，可留休止。 |
| [场景](examples/middle.json) | `score` 相对场景文件解析。每条 `tempo` 格式为 `[起始主题拍数, 秒/拍]`，按拍数递增，第一个拍数为 0。可在场景中按声部覆盖。分数用字符串。 |
| 会合边沿 | `attack` 对齐音符起点；`release` 对齐该音结束。试 [收音例](examples/release.json)，末音均在 9 秒结束，三条入场推迟量为 0、9/4、9/2 秒。 |
| 结果 | [事件谱](demo/middle/events.csv) 记录音符、拍位、相对时值、移调音高、精确秒数以及起止样本。样本从 0 起算，结束位置采用开区间。每个绝对时刻单独四舍五入一次（半样本向后）。 |
| [回声表](demo/middle/echo.csv) | 对所有同主题索引和声部对输出“后列声部时刻减前列声部时刻”，正负号标明谁先奏。 |
| [自由度](demo/free/solution.json) | 缺少约束的 C 可整体平移。每个连通分量以自身最早入场为 0 输出一个代表解；可独立改变的分量间时差数为分量数减 1。 |
| 运行状态 | 成功返回 0，方程矛盾返回 3，输入或目的地错误返回 2。请选择新目录，可用 `--table-only` 跳过音频、图和 MIDI。 |

## 先听再揭晓

两段匿名样带具有相同的配器、增益、裁切和首尾淡化。请随机决定先后，在相同的音量下各听一次。在 2.8 秒的短片里，尝试写下中间的重音是否听成一次落点，或听见高音在另外两音之后补入。可在第二轮反复比较。

[样带 Fern](demo/blind/fern.wav) · [样带 Slate](demo/blind/slate.wav) · [听完查看条件](demo/blind/answer.json)

## 复核和复现实验

```sh
python tests/pilot.py
python -m unittest discover -s tests -v
python audit.py examples/middle.json demo/middle
python audit.py examples/impossible.json demo/impossible
python audit.py examples/middle.json demo/middle --replace-stem C demo/blind/C-shifted.wav
# 最后一行预期返回 1，指出被移动的真实 PCM 起音与证书时标不一致。
```

完整核验默认检查所有 WAV、MIDI、标尺和表格。如需审查只生成表格的 free 或 release，可运行 `python audit.py examples/release.json demo/release --table-only`；输出范围会标为 `events_only`。

五段对听用 `python atlas.py demo "$work/atlas"` 重制。完整盲听版可用 `python blind.py demo/middle examples/theme.json "$work/blind"` 重制。查看 [研究与参照](RESEARCH.md)、[阶段实录](HISTORY.md)、[独立评审](REVIEW.md) 及 [原始音频核验](evidence/audio-audit.txt)。作品主题、事件与音色均为本次原创合成。
