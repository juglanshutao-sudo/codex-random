# 汇合点卡农

为写多速度卡农的作曲者设计。写一次主题，给每个声部指定进场时间、移调、音色和逐段速度形状，再指定它们要在哪几个音相遇。程序给出可在 DAW 中分轨打开的 MIDI、立体声试听和逐音事件表。

## 先听《渡口》

直接打开 [12.47 秒立体声试听](demo/audition.wav)。左侧玻璃音先奏，右侧拨弦在 0.82 秒进入，中间低音在 1.48 秒进入。留意 3.875 秒的 A 音，三个声部同时到达相隔八度的同一音级。各声部接着分开，在约 8.283 秒的 F 音再次汇合。[原作 MIDI](demo/performance.mid) · [逐音时间谱](demo/events.tsv) · [从文件解码的汇合读数](demo/check.json)

首次生成需要 Python 3.11+ 和 NumPy。测试使用 Python 3.12.14、NumPy 2.3.5。可以使用已有环境中的 NumPy，或安装依赖后执行以下命令。

```sh
python -m pip install numpy
python canon.py render examples/crossing.json my-take
python canon.py verify my-take
```

将 MIDI 拖进支持标准 MIDI 的 DAW，可分别独奏、编辑各个声部。MIDI 使用 120 BPM 作为存储时间轴，导入时保留文件速度。改 DAW 全局速度会改变实际秒数。试听 WAV 内含 0.22 秒尾音，用普通播放器即可播放。命令只接受全新输出目录，便于并排保留修改前后的演奏。

## 改一次汇合

1. 复制 `examples/crossing.json` 为 `variation.json`，把第一个 `anchors` 条目的 `second` 从 `3.875` 改成 `4.375`。
2. 执行 `python canon.py render variation.json later-A`，对照试听两个录音。A 以前的乐句拉长，A 到 B 的乐句相应缩短，B 仍在 8.2828125 秒。
3. 打开 `later-A/events.tsv`，按 `marker` 找出 A 的三条记录。每条的 `on_tick` 应是 8400。将 `later-A/score.json` 在新会话中另存为输入，即可继续修改。完整举证和负例见 [工作流程实测](evidence/v1-workflow.txt)。

## 排练一个汇合点

已有 take 可以直接拆出同一时间轴上的合奏与各声部独奏，分别用普通播放器试听。用 `--anchor` 选择从 1 起算的汇合点；不填时导出整首，各文件从作品零点起算。

```sh
python canon.py rehearse demo practice-A --anchor 1 --before 1.25 --after 1.5
python canon.py rehearse demo practice-all
```

《渡口》A 点的 2.75 秒排练片段可直接打开。先听拨弦进入 A 音前的短句，再听玻璃音演奏同一句，最后听合奏。两个独奏在不同时间到达前一音，但都在片段内 1.25 秒到达 A 音。[拨弦独奏](rehearsal-A/part-02-Wire.wav) · [玻璃音独奏](rehearsal-A/part-01-Glass.wav) · [低音独奏](rehearsal-A/part-03-Reed.wav) · [合奏](rehearsal-A/ensemble.wav)

[汇合前后读数](rehearsal-A/approach.tsv) 取主题中锚点前一音、锚点音和后一音，逐个对照各声部。A 前一个音最早与最晚的起音相差 564.583 毫秒，A 处为 0 毫秒，下一音又分开 651.563 毫秒。`from_anchor_ms` 给出相对锚点的有符号时差，`attack_inside_audio` 表明相应起音是否落在当前片段。锚点贴近曲首或结尾时，窗口裁至作品范围，实际帧位置在 [排练清单](rehearsal-A/rehearsal.json)。

排练命令先校验 take，再从 MIDI 声部生成音轨。各轨共用峰值增益、声像和裁切窗口，能够在 DAW 中从同一零点叠放。切口处保留已经开始的音与尾音，播放头位于响音中间时会从这个位置直接响起。不同排练窗口可使用不同增益。内置合成器提供三种音色，各轨为 16-bit PCM，合成波形逐轨量化后相加会有微小舍入差。[分轨、改曲线和重开实测](evidence/v3-rehearsal.txt)

## 写自己的主题

所有声部共享一个单音主题，可有休止和重复音。拍的单位是四分音符，时刻从作品零点起算。以下字段在 [完整输入样例](examples/crossing.json) 中均有示范。

| 字段 | 含义 |
|---|---|
| `format`, `title` | 格式号 1；标题会写入 MIDI 指挥轨。 |
| `theme`, `theme_end` | 各音的起拍 `beat`、持续拍数 `length`、MIDI 音高 `pitch`（60 为 C4）及力度 `velocity`（1–127）。第一音从 0 开始，按拍排序，音之间可留空。最后的拍边界指定全主题长度。 |
| `anchors` | 至少一个内部分句点，由 `label`、主题起拍 `beat` 和绝对秒数 `second` 组成。每个锚都落在真实起音，拍与秒严格递增。 |
| `end_second` | 主题末拍到达的全局秒数，最大 120 秒。最后一个音可在此之前结束。 |
| `voices` | 2–15 个声部，各有唯一 ASCII `id`、进场的 `entry` 秒、`transpose` 半音、`pan`（0 左至 127 右）及 `instrument`。可选 `mallet`、`pluck`、`reed`，在 MIDI 使用从零计的 GM 程序 11、6、71。 |
| `profiles` | 每个声部的每个锚点区间各给一列正速度权重，包含进场到首锚和末锚到结尾。每列给 2–32 个值，范围 0.05–16，按该段**物理时间**等距采样。 |

比如 `[1, 3]` 让段末速度成为段首的三倍，`[3, 1]` 渐慢，`[1, 3, 1]` 先快后慢。每段的拍距和秒长决定平均 BPM，整体乘上同一常数不会改变该段演奏。各段可在锚点瞬变速度。若需连续速度，请对照 `events.tsv` 的每分钟四分音符数 `quarter_bpm` 调整相邻形状。在锚上该列取右侧段的速度。

每段先线性连接权重，按梯形面积累计获得时间到乐拍的映射。给定谱中某一拍，先定位其所在的小段，再求面积方程的正根得到实际时间。起音与收音分别映射，跨锚的谱时值也遵守时钟。在 MIDI 中只在最后一步量化，时间格为 1/1920 秒，理想与实测的单事件误差上限为半个时间格。所有声部使用同一锚时刻。落在同一格的微短音会被拒绝，报错指明声部及起拍。

## 交付与检验

| 输出 | 用途 |
|---|---|
| `score.json` | 本次作品输入的完整快照。 |
| `performance.mid` | SMF 类型 1，960 PPQN，一条指挥/标记轨，各声部独立音符轨和旋律通道。 |
| `audition.wav` | 重读输出 MIDI 的音高、力度、起落、程序及声像，以简易加法合成器渲染的 32 kHz 16-bit 双声道演奏。三种试听音色为原创合成；DAW 可自由换音色。 |
| `events.tsv` | 声部、谱上的起落拍、音名、音高、力度、瞬时 BPM、连续目标秒数以及从 MIDI 解码的起落秒与 tick。 |
| `check.json` | 两类精度分别为声部间的实测起音差和相对理想谱时的量化误差，另含帧数与文件摘要。 |

`verify` 从保存的素材重新解析 MIDI，对照主题音高、力度、声像、程序、起落点和标记；同时检查时间谱、WAV 格式、时长及各文件的 SHA-256。可打开一个新进程用以下命令复核，Java 仅用于第三方 MIDI 解析对照。

```sh
python evidence/v0_probe.py
python evidence/v1_workflow.py
python evidence/v2_precision.py
python evidence/v3_rehearsal.py
java evidence/ReadMidi.java demo/performance.mid
```

实测的第二锚希望到达 8.2827 秒，三个音实际都在 tick 15903，即 8.2828125 秒。整首 60 个音的最大起落量化误差为 0.259242 毫秒。听觉上的起音感还与音色包络有关，这里的检验单位为 MIDI Note On。现有范围是离线、同主题、固定移调、单声部音符；实时演奏、人声对齐、五线谱排版和联网指挥属于其他工作流程。[第三方解码读数](evidence/java-midi.txt) · [阶段记录](STAGES.md)

## 需求来源与参照

查阅日期为 2026-12-02。以下为作者、演奏者或项目方公开记录；本项目的作曲改稿、重开、试听文件与逐音检验另外保存在本仓库。

- **Robert Willey，2014**。作者描述为 Nancarrow 的 Study 37 生成 MIDI、分配不同合成器音色及声像，并比较单音色与多音色演奏。他还记录了以独立时间格制作纸卷的步骤。我的推断是，听出哪条线先行和检查同拍到达同样重要。因此示例使用不同音区、声像和起音，且能分轨打开；当前只有三种内置试听音色，也没有他的四声道空间布局。 [Willey，第 5、6、8 节](https://www.mtosmt.org/issues/mto.14.20.1/mto.14.20.1.willey.php)
- **PolytempoComposer**。作者手册用时间图放置“拍—秒”控制点，为多条速度流计算演奏拍点，并解释控制点过密时产生的速度扭曲。这启发了逐锚点显式分段与事件误差报告。这里以直接可编辑的参数和可演奏主题输出，手册中的拖拽时间图、任意控制点导数与排练指挥功能仍有差距。 [PolytempoComposer 的控制点与创作流程](https://polytempo.zhdk.ch/documentation/polytempoComposer.html)
- **SCAMP / Clockblocks**。官方范例使用独立时钟安排平行声部，把渐快或渐慢对齐至指定周期相位。这说明应让各声部独立行进，同时约束共同的落点。本工具采用固定秒数的乐句锚，能导出分轨和误差读数；SCAMP 的嵌套时钟、动态派生演奏和现场目标更新超出本作范围。 [SCAMP 的 Time & clocks 范例](https://scamp.marcevanstein.com/examples/time_clocks.html)
- **Roger B. Dannenberg，2021**。作者为网络作品《Canons for Conlon》开发多速度编辑器，让合奏者随不同节拍器逐渐错开并重遇。这提供了独立于历史钢琴卷的当代创作案例。我的推断是，用一个短主题试听汇合前后比单看锚点表更容易改稿。此处生成固定媒体演奏，该作品还支持有延迟的网络演奏者。 [NIME 2021 论文](https://nime.org/proc/nime2021_68/)

## 许可证

本目录的程序、原创旋律、示例及合成音频采用 [MIT 许可证](LICENSE)。运行依赖 NumPy，依其 BSD-3-Clause 等随附许可分发；Python 采用 PSF 许可证。参照作品没有作为音乐素材分发。Java Sound 检验可选（本次使用 OpenJDK 21，GPLv2 + Classpath Exception）。 [NumPy 许可证](https://numpy.org/doc/stable/license.html) · [Python 许可证](https://docs.python.org/3/license.html)
