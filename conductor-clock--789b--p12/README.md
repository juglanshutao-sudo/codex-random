# 指挥轨场记 · Conductor Clock

给画面剪辑师的音乐场记 CLI。把同步标准 MIDI 文件里的 Marker 和 Cue Point 放到指定视频时间线上，按时码找到包含该音乐事件的画面帧。交付 CSV 给剪辑同事，留下 JSON 与原 MIDI 供复核，也可将同帧提示作为章节随 Matroska 审片文件一起交接。

## 开始使用

Python 3.10 或更新版本，运行时仅使用标准库。以下命令从本目录执行。单引号用于保护丢帧时码中的分号。

```sh
python3 conductor.py export examples/shutter-alley.mid --rate 29.97df --start '00:59:58;18'
python3 conductor.py export examples/shutter-alley.mid --rate 29.97df --start '00:59:58;18' --out my-cues.csv
python3 conductor.py export examples/shutter-alley.mid --rate 29.97df --start '00:59:58;18' --format json --out my-cues.json
python3 conductor.py audit examples/shutter-alley.mid my-cues.json
python3 conductor.py locate examples/shutter-alley.mid '01:00:00;00' --rate 29.97df --start '00:59:58;18'
bash verify.sh
```

`--out` 创建新文件。需要重新导出时选用新的文件名。CSV 以 UTF-8 和标准引号写入，导入电子表格时将时间码、分数和标记文字列设为文本。JSON 审计拒绝任一层级出现重名字段或非标准数值。JSON 另存源 SHA-256、编码、每轨终点、事件数、原始速度变化、帧率与起始标签。每条记录保留轨号和事件序号（从 1 起）、delta-tick 的文件字节位置（从 0 起）、绝对 tick 和原始文字字节。音乐文件始终以只读方式打开。

### 看片示例

起始码为 `00:59:58;18`。锁转动和锁舌弹开的两个 Foley 点相隔一个 tick，在小时边界恰好分属两帧。后面的呼吸点与另外两轨在同一 tick 上，三条记录都留在场记表。

| 来源 | 绝对 tick | 精确秒 | 连续卷内帧 | 画面时间码 |
| --- | ---: | ---: | ---: | --- |
| Foley · Key turns | 1268 | 269/192 | 107891 | 00:59:59;29 |
| Foley · Latch opens | 1269 | 359/256 | 107892 | 01:00:00;00 |
| Foley · Breath | 2880 | 7/2 | 107954 | 01:00:02;02 |

从 `01:00:00;00` 反查，原片内属于这一帧的整数 tick 是 1269 到 1293，匹配 Latch opens。克服帧量化丢失的信息需要同时保留 tick 和帧内偏移。可直接查看[完整场记表](evidence/shutter-sheet.csv)、[原始逆查结果](evidence/shutter-locate.json)和[外部样曲](examples/hapax-demo.mid)。

## 选取剪辑区间、把标记交进样片

填入包含起点的 IN 和排除终点的 OUT，即可取出两个时码之间的原始音乐点。下例跨过小时线和两次变速位置，得到 76 帧、整数 tick 929–2884 和 6 条场记。区间边界的分数 tick 会一起输出。[实际选区](evidence/shutter-selection.json)

```sh
python3 conductor.py locate examples/shutter-alley.mid '00:59:59;17' --until '01:00:02;03' --start '00:59:58;18'
python3 conductor.py export examples/shutter-alley.mid --format ffmetadata --start '00:59:58;18' --out cues.ffmeta
ffmpeg -n -i examples/shutter-reel.mkv -f ffmetadata -i cues.ffmeta -map 0 -map_chapters 1 -c copy reviewed.mkv
ffprobe -v error -show_chapters reviewed.mkv
```

媒体起点须与 MIDI 的 tick 0 对齐，视频帧率须与导出选项相同，片长要覆盖最后一个提示。章节以媒体第一个视频帧为零，显示的卷起始时码保留在场记表。每个点占一个画面帧。同帧标记按事件顺序写入一个章节标题，每项附源轨号。这一帧时长用于定位，不能还原循环段的长度。默认 CSV/JSON 继续逐事件交付。

[下载八秒审片样例](examples/shutter-reel.mkv)，在支持 Matroska 章节的播放器里选中 **Latch opens [T2]**，可跳到画面上烧录的 `01:00:00;00`。FFmpeg 另行生成画面上的时码，每个章节的位置可与画面对照。样片为无声定位板，H.264，320×96。[从样片解码的第 42 帧](evidence/shutter-slate.png) · [ffprobe 读回的章节](evidence/shutter-ffprobe.json)

`bash checks/reel.sh new-reel.mkv` 可重新生成八秒片，需带 drawtext、libx264 的 FFmpeg 与可用等宽字体。直接出表只需 Python。已验证容器为 Matroska。FFmetadata 的标题遇到 NUL 或回车会明确报错，原文可用 JSON 保存。

## 时间与文件约定

- 读取 SMF Type 0 或同步 Type 1。PPQN 使用缺省 500000 µs/四分音符。按轨 1（指挥轨）中速度事件的文件顺序精确分段积分。同 tick 连发速度时最后一个支配其后区间。轨外速度可能引起不同实现分歧，程序返回错误。
- SMPTE division 支持帧制 -24、-25、-29（30000/1001）、-30 和每帧 1 到 255 tick。此时秒数直接按每秒 tick 求得，速度事件仅记录。整数帧率和 `23.976`、`29.97df`、`29.97ndf`、`59.94df`、`59.94ndf` 可作为独立输出选项，完整名单见 `export --help`。带小数的选项按对应的 1001 分母精确解释。
- 取包含事件的帧，定义为 floor(秒 × 精确帧率)。`subframe` 是余下的帧分数。卷内连续帧号等于起始码解码得到的连续帧号加已经过的帧数。29.97 DF 在普通分钟开头跳过标签 00、01。59.94 DF 跳过 00 到 03。十的倍数分钟保留全部标签。
- `locate` 以一个帧的左闭右开时间区间，逆积分到 tick，返回曲尾以内该帧的整数范围与标记。曲尾是所有轨道最后 End of Track 的最大 tick，包括拖长的静默段。已经越过曲尾或低分辨率文件的某帧没有整数 tick 时，范围为空。
- 窗口限定一个 24 小时时码卷。超出当天的标记报错。带 FF 54 SMPTE Offset 的文件须先在制作工程里确定唯一原点并重新导出。Type 2 独立序列、RIFF 封装和损坏文件返回错误。程序核查读取场记所需的事件结构，并按长度跳过其余元数据及 F0/F7。它不校验所有厂商私有载荷。
- 默认 UTF-8 严格解码。旧工程可在明确源编码后选择 `--encoding latin-1`、`cp1252`、`shift_jis` 或 `gb18030`。反查与导出使用相同编码设置。输入大小上限 32 MiB。标记无区间长度，软件不会根据名称自动配对循环起止点。

## 需求与参照

Cubase 明确支持把位置标记、循环标记起点和标记轨关联导出到 MIDI。这里服务于接收 MIDI 的画面剪辑师，工作假设是需要在有起始时码的素材上定位这些点。原厂资料验证导出能力，实际使用者采用情况未经调查。[Cubase Pro 15 标记导出](https://www.steinberg.help/r/cubase-pro/15.0/en/cubase_nuendo/topics/markers/markers_exporting_markers_via_midi_c.html)

| 参照 | 已有能力 | 本项目如何比较 |
| --- | --- | --- |
| Mido | SMF 逐轨 delta tick、每段 tick2second、500000 缺省速度 | 用整数比保存多段累计秒和帧内残差，记录同 tick 最终速度。样曲手算各段比对。[文件时间文档](https://mido.readthedocs.io/en/stable/files/midi.html) |
| MIDICSV 1.1 | 准确列出绝对 tick、来源轨和各类元事件，并提供反向编码器 | 两个实盘文件的全部标记与独立解码对照，附一份用原编码器写出的可演奏场景小样。[Fourmilab 工具与手册](https://www.fourmilab.ch/webtools/midicsv/) |
| FFmpeg libavutil | 从连续帧号生成专业丢帧标签，30 名义帧率的十分钟有 17982 帧 | 对 29.97 和 59.94 的每日 1440 个分钟边界比较 FFmpeg 映射，再从标签倒查实际音乐 tick。[实现](https://www.ffmpeg.org/doxygen/trunk/timecode_8c_source.html) |
| hapax-arrange | 从有段落标记的多轨工程输出采样器编排清单 | 直接读取其公开三轨样曲，保留两处 Verse 和两处 Chorus 的各自时间。该样曲是作者发布的演示工程。[固定版本](https://github.com/MarcAstr0/hapax-arrange/tree/5e5e87a185b5fea6ee3ed144265241afa4c57c39/examples/demo_song) |

## 来源、复现与审查

原创代码、Shutter Alley 音乐和场记样例采用 MIT 许可。外部样曲 hapax-demo.mid 原样取自 Mario Castro 的 hapax-arrange，附[其 MIT 许可](examples/hapax-LICENSE.txt)。链接文档只作参照。Fourmilab 的 MIDICSV 为公有领域软件。其发行包内的商业歌曲仅留本次读取后的技术描述，复现时可从上游自行取得原文件。

运行 `bash verify.sh` 检查实盘导出、重开、逆查与异常。系统有 libavutil 时同时调用 FFmpeg 检查帧号。可选的第三方编解码器复验步骤见[迭代与环境](evidence/iterations.md)。版本、负责人及独立审查状态见[项目登记](project.json)。

[查看独立审查、修订和复验记录](REVIEW.md)
