# 异拍谱 · Phase Score

把四支长短不同的循环放在同一条十六分音符时间线上。在原创小品《潮线》里，中央偏左的低音每四步落下，左边的毡槌把四次敲击分布在十五步里。前几下两者重合，此后槌声先走一步。第 32 步右侧木击加入，第 56 步低音和木击同时退去，末段只有低音和玻璃声作答。

**先听完整的 10.71 秒，再听一小节改谱前后。** A/B 只把毡槌声部向后移了一个十六分音符。两次演奏之间隔一拍静音。[完整立体声 WAV](evidence/tideline/audition.wav) · [A/B 对听 WAV](evidence/phase-edit/audition-ab.wav) · [可拖入音序器的多轨 MIDI](evidence/tideline/score.mid) · [原创乐谱](examples/tideline.json)

## 第一次编曲

使用 Python 3.10+。读谱、看谱和改相位只需标准库，音频合成依赖 NumPy。验证环境使用 Linux、Python 3.12.14、NumPy 2.3.5。安装后无需网络、采样库和声音设备即可导出。

```sh
python3 -m pip install -r requirements.txt
python3 phase.py show examples/tideline.json --start 0 --count 80
python3 phase.py render examples/tideline.json my-tideline
python3 phase.py rotate examples/tideline.json Porcelain 1 one-step-late.json
python3 phase.py compare examples/tideline.json one-step-late.json my-pair --start 32 --count 16
```

用音乐播放器播放 `my-tideline/audition.wav` 和 `my-pair/audition-ab.wav`。装有 FFmpeg 时，也可执行 `ffplay -nodisp -autoexit my-pair/audition-ab.wav`。要单独追踪毡槌，可在最后一条命令改用一个新输出目录，并加 `--solo Porcelain`。取样窗口可能从一个延音中间开始，对听会保留该音的原有起音与衰减进度。查看 [原谱网格](evidence/grid.txt)、[改动音符逐项清单](evidence/phase-edit/changes.txt) 和 [已改谱](examples/tideline-late.json)。

每次 `render` 生成同一份演奏的 `score.mid`、`audition.wav` 与 `events.csv`。MIDI 是 type 1 / 480 PPQ。第一轨提供速度、4/4 拍号和段落标记，其余每个声部有命名轨、独立通道、GM 音色及 CC10 声像。WAV 是 16 位双声道 PCM，默认 32 kHz，也支持 `--rate 44100` 或 `--rate 48000`。DAW 中的音色取决于载入的乐器。输出参数应给尚未存在的文件或目录。

## 写自己的谱

复制一份示例 JSON，改好用 `show` 试读。全谱有标题 `title`、每分钟四分音符数 `bpm`（32–300）、每拍等分数 `division`、总步数 `length`（1–4096）与 `voices`。等分数应为 1–16 中可以整除 480 的数。步号从零开始；单曲可以在任意步结束，所有音符在结束点松开。最多 15 个独立声部，跳过 GM 的第十通道。

| 声部字段 | 音乐含义 |
| --- | --- |
| `name`、`timbre` | 名称唯一。音色选 `felt` 毡槌、`bass` 低音、`glass` 玻璃、`reed` 簧管、`wood` 木击 |
| `hits`、`steps` | 每圈的击数与步数，范围 0 ≤ hits ≤ steps ≤ 128。零击可以保留空轨 |
| `rotation` | 整个声部延后多少步，可以为负，按本声部周期取模。音高和力度随对应击点转动 |
| `pitches`、`velocities` | 由击点依次循环读取的两个独立序列，各有 1–128 个值。音高 0–127，60 是中央 C；力度 1–127 |
| `gate` | 1–100，表示占到下一击之间间隔的百分比，音长就近取整到一个 MIDI tick，下限 1 tick |
| `pan` | 0 为全左，127 为全右。PCM 使用等功率声像，MIDI 写入相同控制值 |

节奏采用固定首击约定。把第 j 击放在 `ceil(j × steps / hits)`，j 从零开始。因此 E(3,8) 在 0、3、6 步敲响，加一位移后在 1、4、7 步敲响。多个声部共享全谱时钟，循环起点每隔周期的最小公倍数重合。15 步对 16 步要经过 240 步才同时回到起点；击点可能更早重合，旋律与力度序列也可以长于一个节奏圈。

可选 `cues` 是一列按步号递增的段落，从第 0 步起，每个段落提供 `step`、`name` 和本段可演奏的声部名列表 `play`。留空列表会得到整段休止。静音时截断正在响的音；重新进入时沿全谱原相位等候下一击，音高与力度序列也继续走。连续两段都保留的声部会自然延音。摆脱对四小节回环的依赖，是《潮线》使用段落的原因。

## 参照与取舍

- Ableton Live 12 的 Euclidean 工具把声部开关、轮转和力度放在同一个 MIDI 生成器里。参阅官方手册第 11.3.5 节后，这里把对应参数写入逐声部的可文本比较的乐谱，还保留每次演奏的事件表。[Ableton Live MIDI Tools](https://www.ableton.com/en/manual/midi-tools/)
- Strudel 的 polymeter 示例展示不同长度的序列在共享步长上重复，直至最小公倍数。本项目采用相同的共享步长观念，同时允许在任意步截断，便于写固定长度的乐句。Strudel 文档提供交互式实时编程示例；本工具的工作环境是离线命令行。[Strudel Stepwise Patterning](https://strudel.cc/learn/stepwise/)
- Side Brain 的课程介绍列出了奇数长度循环、相移、欧几里得节奏及旋律／打击乐编排训练。它说明制作人确有这样的教学活动。这里给出能直接听、单独导出和追查的单步改谱练习。检视范围为公开课程说明和上述两份产品文档，未运行 Live、Strudel 会话或购买课程，尚无真实学习者盲听数据。[Side Brain 课程说明](https://sidebrain.net/product/polymeters-polyrhythms/)

## 验证与版本

```sh
python3 checks/probe.py
python3 -B -m unittest discover -s checks -v
java checks/MidiRead.java evidence/tideline/score.mid
python3 checks/readback.py
```

最后两条校验使用支持直接运行 Java 源文件的 JDK 17+，此处使用 OpenJDK 21。独立的 javax.sound.midi 解析器从成品 MIDI 恢复音符的通道、音高、力度和起止点；Python wave 从成品 PCM 回读双声道。56 个音符与 CSV 逐项吻合，实际样本数为 342857，左右声道 RMS 分别为 −22.00、−23.73 dBFS。FFplay 已在此无物理声卡的环境中通过 SDL 虚拟音频驱动实时解码 A/B。人工盲听、外接音响和商业 DAW 的导入体验仍无实测。[格式回读](evidence/readback.txt) · [测试结果](evidence/tests.txt) · [独立评审](review/independent.md)

| 阶段 | 变化与核对 |
| --- | --- |
| V0 | 独立原型手算 3/8、15/16 重合时刻与最后截断音符的 tick 和帧位置。[原始记录](evidence/v0.txt) |
| V1 | 开放整曲读谱、改相位、MIDI/PCM 同源导出。四声部循环草稿共 74 音，长 8.57 秒。[草稿](examples/slipway.json) · [草稿试听](evidence/v1/audition.wav) |
| V2 | 独立评审发现偏移窗口和跨页会移错拍线，名称前后填空格能绕过长度上限。网格现在按绝对拍号分组，名称拒绝首尾空白。三个回归用例及评审复验通过。[复验](review/independent.md) |
| V3 | 从恒定循环发展到五段四声部原作，段落开关会在时钟持续运行时改变配器。加入定点 A/B 对听与逐音报告。独立复验另取第 33–47 步，两次各 64286 帧与各自整曲切片逐样本一致，一拍停顿共 17143 个零帧。[原始记录](review/independent-v3.txt) |

代码、乐谱、说明、合成音色及示例录音为本项目原创，以 [MIT 许可证](LICENSE) 发布。音频以加法合成生成，没有使用外部录音或音色库。
