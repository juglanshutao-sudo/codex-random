# 非八度键盘铸谱 · Keymap Foundry

**交付 V3** · [已审源码 1e440c93](https://github.com/juglanshutao-sudo/codex-random/tree/1e440c93fde6c6d08225d2419e0ca2f3e43f975a/keymap-foundry--cc15d0bdd0--p12) · [p06 复验](../_lab/batches/20261202-cc15d0bdd0/reviews/P12/p06-final.md) · [批次展册](../_lab/batches/20261202-cc15d0bdd0/README.md)

给微分音作曲者的离线调律工具。将一个 Scala 音阶和一张键盘映射编译成可发送给合成器的 MIDI Tuning Standard 单音调律文件，用 128 键对照表查出每个音的实际落点。负责人为批次 P12 独立作者。Python 3.11+，主流程只用标准库。

**先听作品。** [《瓷灯》7.93 秒 WAV](demo/lantern.wav) 从低音 53 开始，升到高音 70，再回到相隔一个三倍频周期的 53 与 60。第 3.25 拍的 61 键落在空槽，留出了第二句前的一次呼吸。声音来自交付的 [SysEx](demo/tuning.syx) 反解出的频率。可改 [乐谱 CSV](examples/lantern.csv) 的拍点、键号、时值、力度，叠行即为和音。

## 从本目录运行

```sh
python3 -B foundry.py build examples/lantern.scl examples/lantern.kbm result --chunk 8
python3 -B foundry.py decode result/tuning.syx > result/decoded.csv
python3 -B foundry.py play-score result/tuning.syx examples/lantern.csv result/lantern.wav
python3 -B -m unittest -v
```

`result/keys.csv` 可用表格程序打开，包含全部键的位置、原始目标、三字节调律字、反解音高和带符号误差。单独拿到文件时，`decode` 只读实际帧，按发送顺序列出目标设备、程序和每项变更。示例已有 [逐键审计](demo/keys.csv) 及 [实际消息的解码](demo/decoded.csv)。

如要调整作品，以 63 为 442 Hz 参考，改为每个键盘周期上移到 SCL 的第 4 级，写入调律程序 2：

```sh
python3 -B foundry.py build examples/lantern.scl examples/lantern.kbm other --reference 63 --hz 442 --stride 4 --program 2
python3 -B foundry.py play-score other/tuning.syx examples/lantern.csv other/variation.wav --bpm 82
```

在支持 **MTS Real-Time Single Note Tuning Change (08 02)** 的设备上，选择与导出相同的调律程序，再通过 SysEx librarian 或 MIDI 输出发送原始 `.syx` 文件。文件默认发往全设备 ID 127，程序 0。可用 `--device` 指定设备、`--chunk 1` 逐键单发。未映射键和范围以外的键保留设备原音高，若演奏中须静音，要过滤这些键的 Note On。自带试听器仅演奏文件给定的音高。多乐器或多程序的单音流可以解码，试听一次选用一份设备与程序一致的流。

## 一个键如何得到音高

[音阶](examples/lantern.scl) 的五个显式音级为 9/8、7/5、5/3、7/3、3/1，前面隐含 1/1。最后一项设定三倍频周期。[键盘映射](examples/lantern.kbm) 每七键循环一次，键位依次为 0、x、1、2、3、x、4。键 60 落在周期起点，63 上的第 2 级被校准为 330 Hz，因此起点是 330 × 5/7 Hz。

| 键 | 周期 / 槽 | 用途 | 目标 Hz | 解码 Hz |
| --- | --- | --- | ---: | ---: |
| 56 | −1 / 3 | 参考键向下一个周期 | 110.000000 | 110.000000 |
| 60 | 0 / 0 | 当前周期根音 | 235.714286 | 235.714693 |
| 61 | 0 / 1 | 空槽 | — | — |
| 63 | 0 / 3 | 参考键 | 330.000000 | 329.999642 |
| 70 | +1 / 3 | 参考键向上一个周期 | 990.000000 | 990.001345 |

对偏移量使用向下的整除和余数，故起点左侧仍保持正确槽位。先算完整级号 mapped_degree = 槽内级号 + 周期数 × 形式八度级数，再查 SCL 得音分，减去参考键对应的音分，再加上其绝对音高。KBM 第七项为 0 时取 SCL 的最后一级。尺寸为零时，每个键连续前进一级，忽略形式八度字段。SCL 的整数是比值，带小数点的是音分，支持负音分与非单调音阶；省略描述可保留首个非注释行为空行。KBM 省略的尾槽补为 x，超过声明数量的条目会报错。此实现支持至多 16384 个映射槽。参考键可以在演奏范围外，但必须有映射。当前只接受至少一个显式音级的循环音阶。

发送时先把绝对 MIDI 半音值乘以 16384 取最近整数，再拆成 7 位整数音和两个 7 位小数。最后一个三字节组合 7F 7F 7F 是“保持原值”。超出 0 到 127 + 16382/16384 半音的输入会指出首个有问题的键，可调整范围或参考频率后重跑。理论最大量化误差为 0.00305176 音分。

## 《折梯》同谱对听

同一组八次击键，分别按每四键上移两个、三个音级演奏。先听首音 57 和参考键 60 的距离，再听缺拍之后的 65。两版参考音都是 220 Hz，首音由 −470 音分降为 −670 音分，第五拍由 +770 升为 +870 音分。两版均用相同的合成音色、速度和包络。[每四键上移两级](demo/stride2/stair.wav) · [每四键上移三级](demo/stride3/stair.wav) · [可改动的键谱](examples/stair.csv)

```sh
python3 -B foundry.py build examples/stair.scl examples/stair.kbm demo/stride2 --program 2 --chunk 4
python3 -B foundry.py build examples/stair.scl examples/stair.kbm demo/stride3 --program 3 --chunk 4 --stride 3
python3 -B foundry.py play-score demo/stride2/tuning.syx examples/stair.csv demo/stride2/stair.wav
python3 -B foundry.py play-score demo/stride3/tuning.syx examples/stair.csv demo/stride3/stair.wav
python3 -B evidence/stair_oracle.py
```

例如布局 2 的 65 键在周期 +1 的槽 1，映到第 3 级（770¢），57 在周期 −1 的同一槽，映到第 −1 级（300−770=−470¢）。此处采用整数级号展开语义，与 Rust tune 的 Kbm 显式示例一致。局部形式八度在其他实现中存在差异；交换绝对音高 SysEx 可锁定作品设计的键位。样例中的每个独奏窗口均重新从 WAV 的过零时刻估频，另从 FluidSynth 调律内存读取接收结果，并以手填音阶阶梯分别比对。第 3 拍（零起算）两份 PCM 在测量窗口内峰值都为 0。[逐音实测 CSV](evidence/stair.csv) · [Rust tune 的级号示例](https://docs.rs/tune/latest/tune/scala/struct.Kbm.html#method.scale_degree_of) · [实现差异的实例](https://github.com/surge-synthesizer/tuning-library/issues/68)

## 取证与验收

| 承诺与难点 | 已执行的验收 |
| --- | --- |
| 不等分、非八度、负周期、空槽与参考键各自可查 | 示例覆盖 47–80，24 键发出、10 个空槽、其余 94 键在范围外。测试还含非最高形式八度、线性映射、空槽参考键失败、范围外参考键成功。 |
| 发送给实际接收程序，能从内存读回 | 120 字节、3 帧，每帧 8 项。FluidSynth 从 12 平均律初始内存接收后读回全部 128 键，与审计表比较最大差值为 0.000000000 音分。实际音高对设计值最大差为 0.00299252 音分。 |
| 保留值、进位和满键盘边界 | 手写保留字读作 no_change，接收器保留原值；127+1 两帧覆盖整张键盘。截断消息、保留值对应的目标超界会被拒绝。 |
| 可重演的小品 | 16 个发音事件、1 个空槽，32 kHz 单声道 PCM。ffplay 通过 SDL 的磁盘音频设备进行实时播放并回采字节，记录见下。未接物理扬声器或硬件合成器。 |

```sh
python3 -B evidence/spike.py
python3 -B evidence/receiver.py demo/tuning.syx --audit demo/keys.csv
python3 -B evidence/playback.py
```

前两条附加验收需要 libfluidsynth，最后一条需要 ffplay 及 SDL 磁盘音频后端。主体没有这些依赖。试听合成器去掉达到或超过 16 kHz 的分音，保留全部可编码目标的基频，试听单曲上限十分钟。硬件接收时的吞吐量、设备可写程序个数取决于具体型号。

## 开发及验收记录

| 阶段 | 目标、实际改动 | 实测 | 待办 |
| --- | --- | --- | --- |
| V0 | 用手写帧输入 440 Hz、升半个半音和保留字，用 FluidSynth 接收再转储内存。 | 键 60、61、62 从接收器读回 6900、6950、6200 音分。保留字保持最后一键原有状态。 | 从独立键盘文件求出设计音高并连接演奏。 |
| V1 | 加入 Scala 读取、键位循环、单音帧组装、独立流解码、音分误差与 CSV 乐谱合成。 | 七项核心测试、外部接收器、可重新编译并试听的《瓷灯》均跑过。 | 待外部评审。可深化不同键盘布局之间的听感对照及不同接收器互通。 |
| V2 | 依 P06 的独立实测，修正局部形式八度的整级平移，审计新增完整级号。提高采样率，并按 CSV 行诊断缺值、多列及非法数。 | 修前 6 处失败，修后 9 项测试通过。手写最高键从零峰值变为实测 12544 Hz（半秒上行零交叉计数）。 | 增加一组同谱对听，并把听到的各音与外部接收结果对齐。 |
| V3 | 创作《折梯》两种布局；补齐 KBM 省略尾槽、空映射形式八度这两项实际参照。用独立手算、FluidSynth 与 WAV 测量交叉验证。 | 10 项测试通过。两个程序各 10 键、64 字节，各有 1 处静默。录音测得的各音相对预定目标误差小于 0.002 音分。 | 物理设备时序与主观听感需由持有设备的演奏者判断，独立终审待回。 |

[独立 V1 评审](../_lab/batches/20261202-cc15d0bdd0/reviews/P12/p06-V1.md) · [修前复现](evidence/v2-before.txt) · [V2](evidence/v2-tests.txt) · [V3](evidence/v3-tests.txt)

代码分为 `scala_map.py`（键位与音高）、`foundry.py`（编译与命令行）、`mts_read.py`（独立反解）、`audition.py`（合成）；`examples/` 为创作输入，`demo/` 为成品，`evidence/` 为复验脚本与记录。[V0 实录](evidence/v0.txt) · [测试](evidence/tests.txt) · [互通](evidence/interop.txt) · [播放](evidence/playback.txt)

## 参照与来源

2026-12-02 至 03 查阅。三项参照分别处理音高表的传递、演奏键布局和实时接收。代码、原作《瓷灯》、音色、测试和样本均为本项目编写，未复制参考项目的代码或音乐。FluidSynth 是本机可选的 LGPL 库，FFmpeg/SDL 为本机播放工具，均未随项目再分发。

| 参照 | 查看到的做法 | 本作起点、已达到的部分、余差 |
| --- | --- | --- |
| Scala 的 SCL 格式与键盘映射示例 | 作者格式说明将隐含初始音、十进制音分及整数比值区分开。映射示例在 12 个键中重复指定两组同音。 | V0 只能手写绝对音高。V1 支持混合表示、重复/跳过音级、周期重复与 128 键逐行导出。未包含 Scala 全部编辑命令。 [SCL](https://www.huygens-fokker.org/scala/scl_format.html) · [映射](https://www.huygens-fokker.org/scala/examples.html) |
| Surge XT Tuning Editor | 文档展示了独立的 1/1 起点与协定参考音，编辑时能查看对应键和频率。 | 从 V0 无键位概念到 V1 可用同一乐谱重映射试听，并显示原始、解码频率。尚无实时键盘输入或可视化键盘编辑。 [Surge 调律指南](https://surge-synthesizer.github.io/tuning-guide/) |
| MIDI Manufacturers Association 单音调律规范 | 实时消息按设备和程序寻址，一帧可携多个键，保留值令接收器维持原音高。 | 从 V0 单个手写帧到 V1 可配置分帧、坏帧拒收、FluidSynth 独立互通。当前导出 08 02，物理设备时序仍待验证。 [规范正文镜像，第 2–3 页](https://musescore.org/sites/musescore.org/files/2018-06/midituning.pdf) · [MIDI Association](https://midi.org/midi-tuning-updated-specification) |
