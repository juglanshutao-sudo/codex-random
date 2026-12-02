# ClickMap · 排练拍带

为录音师和指挥编制可带进排练室的变拍号点击轨。把每段写成「小节数、拍号、重音分组、四分音符速度」，预览换段位置，再把一份谱交付为可直接试听的 WAV 和可送入编曲软件的标准 MIDI。

[试听原创《换班》](evidence/night-shift/click.wav) · [同谱 MIDI](evidence/night-shift/click.mid) · [段落定位表](evidence/night-shift/cues.csv) · [打开工程](examples/night-shift.json)

## 用已有曲目开始

在本目录运行，使用 Python 3.10+ 标准库，无需联网或音频设备。用系统播放器打开生成的 WAV 即可试听。在支持 SMF 导入的编曲软件中打开 MIDI，选择导入速度与拍号；乐器使用第 10 通道 GM 打击乐。不同音源会给同一鼓键分配不同音色。

```sh
python3 clickmap.py show examples/night-shift.json
python3 clickmap.py render examples/night-shift.json take01
python3 clickmap.py set examples/night-shift.json slower.json 2 --bpm 110
python3 clickmap.py show slower.json
python3 clickmap.py render slower.json take02 --rate 44100
```

《换班》从一小节预备拍进入两小节 4/4，接着在 7/8 段听 2+2+3 的重音，最后 6/8 段只听每组三个八分音符的第一个。先按正常速度听，再放慢第 2 段。此改动使第 3 段的开始时间后移，小节号维持不变。

另一个工程取材于柴科夫斯基第六交响曲第二乐章开头的大提琴试奏选段。第一次以 96 BPM 数满 5/4 的五拍，第二次将同样的八小节提至 144 BPM，只留下 2+3 组首。含一小节预备拍，合计 61 个点击。慢速、重练安排和点击密度是本工具作者的排练设计。公开试奏材料给出乐章、拍号及速度，交响乐团说明给出分组。工程只记录拍点与排练手记，声音均为程序合成。[试奏谱第 11 页](https://assets.muvac.com/vacancies/nyqk5pvy/docs/864421/1777387775198-cello_auditions_excerpts.pdf?download=#page=11) · [Burgess Hill Symphony Orchestra 乐曲说明](https://www.bhso.org.uk/work/tchaikovsky-symphony-no-6-in-b-minor-pathetique/) · [试奏工程](examples/pathetique-cello.json)

```sh
python3 clickmap.py render examples/pathetique-cello.json audition
```

## 从空白谱编排

```sh
python3 clickmap.py new 00.json --title "Studio rehearsal" --count-in 1
python3 clickmap.py add 00.json 01.json --name "Verse" --bars 4 --bpm 108
python3 clickmap.py add 01.json 02.json --name "Bridge" --bars 2 --meter 7/8 --groups 2+2+3 --bpm 117 --density groups
python3 clickmap.py move 02.json 03.json 2 1
python3 clickmap.py remove 03.json 04.json 2
python3 clickmap.py settings 04.json 05.json --count-in 0
python3 clickmap.py render 05.json rehearsal
```

- 每条编辑指令都读入源工程、写到新文件。再次打开旧版即可撤回相应修改；不同版本可并存、分享、再编辑。输出路径已存在会报错且保留原文件。可直接用 UTF-8 文本编辑器修改 JSON，再用 `show` 检查。
- 段落位置从 1 开始。新段默认 4 小节、4/4、120 BPM、逐分母拍；默认分组为整个小节一组。改变拍号时若未提供新分组，会重设为整小节一组。分组之和必须等于拍号分子。
- 速度始终指四分音符，即使拍号是 6/8。附点四分音符 80 BPM 应输入 120 BPM。小节首、组首、普通分母拍分别对应高木鱼、低木鱼、边击。预备拍继承首段拍号和速度，逐分母拍发声。表中的正式第一小节编号为 1，前一小节为 0。
- 标准 MIDI 包含节奏、拍号、段落 marker、鼓键开启与关闭；分组通过音符表现。中文 marker 用 UTF-8，部分旧宿主可能按本地编码显示。CSV 区间为开始帧到结束帧（右端不含）；以 CSV 对齐时请采用本次导出的采样率。
- 支持 20–400 四分音符 BPM、分母 2/4/8/16/32、分子 1–32、0–8 小节预备拍、最多 256 段，包含预备拍最长 2 小时。使用段间阶梯式变速。现场音箱、演奏者跟拍体验与第三方 DAW 组合需在实际演出链路验收。

## 机制、参照与取舍

工程将每四分音符划分为 480 tick。每个 tempo 段把 BPM 舍入到 MIDI 可表示的整数微秒；转换为音频时在绝对位置舍入一次，规避反复累加整数帧造成的漂移。音色是短衰减双频振荡，音频以分块静音写入，内存不随 WAV 时长线性增长。通用 SMF 对 2+2+3 没有单一恒定的 metronome-clocks 表示，拍号记录分母拍时钟，实际鼓键和 CSV 保留非均匀重音。

| 实查参照 | 落入成品的能力 | 保留的差距 |
| --- | --- | --- |
| [Cubase Pro 15 · Creating a Click Track](https://www.steinberg.help/r/cubase-pro/15.0/en/cubase_nuendo/topics/playback/playback_metronome_creating_a_click_track_t.html) | 从同一音乐时间轴生成音频及 MIDI，并检查两者起音 | 导出整份工程，未集成 Cubase 通道和音源路由 |
| [Ardour · Tempo and Time Signature](https://manual.ardour.org/working-with-tempo-and-meter/) | 改变前段速度后，下游小节随音乐时间重算 | 本版本做段间瞬变，Ardour 还支持连续速度曲线、音频锁定 |
| [klick · User Manual](https://das.nasophon.de/klick/manual.html) | 有名段落、速度表、预备拍、无声卡离线渲染 | 本版本没有 JACK 传输同步 |
| [Logic Pro · Metronome settings](https://support.apple.com/en-my/guide/logicpro/lgcpe1d6118e/mac) | 小节、组与拍三个层级，复拍可只发组首 | 固定三种音色，未开放音色采样导入 |

2026-12-01 阅读前两份手册页面及 klick 开发者手册内容；Apple 条目从官方索引正文核对，源站直读返回 429。没有在本机安装运行这四款产品。需求依据为上述产品已有的实际排练与制作流程，以及公开试奏材料。与历史项目 Paper Pianola 的 15 音纸带创作不同，本项目生产变速、变拍号的指挥提示。另考虑过 WAV 样本力度层制琴；该方向需验证 SFZ 播放器和跨键采样质量，本次选择可逐拍核验的双格式排练交付。

## 核验与开发记录

```sh
python3 verify.py
```

V0 用独立的最小编写器生成 4/4 @120 至 7/8 @133 的混合输入。OpenJDK 21 MIDI 解码器与 WAV 瞬态扫描比对 22 拍，最大偏差 0.496 个采样点（门槛 0.5），总时长距理想 BPM 1.096 微秒。可把 [V0 三个脚本](evidence/v0/) 复制到空目录，依次运行 `python3 build.py`、`java Decode.java probe.mid > midi.times`、`python3 check.py`。此实验依赖支持单文件启动的 JDK，应用及正常自验无需 Java。

V1 用不同进程走完整建谱、增加、换位、撤回至旧工程、变更速度、重开、导出的流程。测试独立解析 MIDI 事件与 WAV 瞬态，逐个比较时刻并核验音色、拍号、MIDI 速度、时长、总帧数、无效分组及已有输出保护。《换班》的 44 拍在 771158 个 48 kHz 样本中最大偏差 0.496 个采样点；真实曲目练习的 61 拍最大偏差 0.488 个样本。FFprobe 独立确认示例是 48 kHz 单声道 16 位 PCM；JDK 独立读出 15360 ticks 与 16065792 微秒。[实测输出](evidence/verification.txt)

作者 P06，目录 `clickmap--e9485e--p06/`。工具、原创谱和音色由本批实现；外部手册与试奏谱作工作流或音乐事实参考，未复制代码、录音或谱页素材。使用本地 Python 3.12.14、OpenJDK 21、FFprobe 做验证。独立评审另行记录。

### V2 按段号编辑

独立评审发现 show 的小节号可能被误当作 move/set 的段号。现单列 section，预备行标 pre，正式首段始终为 1；可从输出直接取得编辑位置。[示例段号表](evidence/v2-sections.txt) · [独立问题记录](docs/reviews/p12.md)

### V3 导出局部排练谱

指挥可以从 show 的 section 列选取连续段落，把难拍段落重复数次而保留原谱。以下指令生成只练第 2 段的三遍排练谱，首遍前有一个与选段同拍号、同速度的预备小节。它也是普通工程，可单独改速、重开，并以同一渲染器导出 MIDI 和 WAV。

```sh
python3 clickmap.py extract examples/night-shift.json bridge.json 2 2 --repeat 3 --count-in 1
python3 clickmap.py render bridge.json bridge-practice
```

已从 show 取出编号，在 44.1 kHz 下对三遍 7/8 的音频瞬态与 MIDI 逐拍比较，并核对总长与原谱字节。[实测输出](evidence/v3-practice.txt)

作者 P06，V2/V3 的段落定位与局部排练由批次主智能体补充。
