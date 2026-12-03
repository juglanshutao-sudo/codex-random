# 鼓轨换谱器 · Drum Map Press

V3 已通过独立复验。[独立终审与冻结版本](REVIEW.md) · [演示或实验产物](evidence/demo/recovered.ogg)

给拿到合作方鼓轨的编曲者。选定轨和通道，按实际用到的鼓件生成可编辑 CSV。核对音色并通过释放冲突审计后，把导出的标准 MIDI 交给鼓音源或踏板。任何漏填的源键、找不到配对的鼓击或可能提前熄灭另一击的目标键都会阻止导出。请用目标设备自己的音色表填写目标键。

## 设计与验收

* 源键与目标键均以 MIDI 整数 0–127 表示。输入支持 PPQN 时基的 SMF 0/1。轨和通道的命令行编号从 1 开始。对所选轨、所选通道的 Note On/Off（含零力度 On）和逐音压力（polyphonic key pressure）重写键号。其他数据、运行状态编码、事件顺序和 delta tick 原样保留。
* 第一道验收是 42/44 合并到同键。原序先放后击可导出，先击后放或重叠必须列出绝对 tick、拍位和两次鼓击。未改动的同端口、同通道其他轨也可能与新声部相互释放。跨轨同 tick 的未定顺序采用保守处理。
* 第二道验收是用 Java Sound 的独立 MIDI 解码器重读原创双轨样本和输出，逐事件核对改写键号之外的内容。附可复现的错误恢复、边界检查以及音色对应演示。设备自身 choke group、踏板控制器、物理释放包络和鼓机固件的导入限制需要上机核对。

## 参照与用户需求

|资料|采用的具体判断|
|---|---|
|[Midi File Mapper](https://github.com/markheath/midifilemapper)|采样器之间可用可复用的映射表转换乐句，文件级转换适合没有鼓图编辑器的收件端。|
|[Mido 消息参考](https://mido.readthedocs.io/en/stable/messages/index.html)|SMF 轨内 time 为整数 delta tick。报告累计为绝对 tick，写出时保留原始 delta 字节。|
|[Cubase Drum Map Setup](https://www.steinberg.help/r/cubase-artist/15.0/en/cubase_nuendo/topics/midi_editors/midi_editors_drum_editor_drum_map_setup_dialog_r.html)|输入音、输出音和通道各有独立意义。CLI 用两个键号列并显式选通道。|
|[BeatBuddy 用户的 Toontrack 导入问题](https://forum.singularsound.com/t/import-midi-file-from-toontrack/41674)|2026-01-14 至 01-16 的讨论指出两套图不完全兼容。可直接观察的是用户需要转换；“同一 CSV 能重复用于下一首”的需求是项目推断。|

参照及需求查阅记录随 brief.json；样本是一段原创练习曲及两套示例音色表，未采用商业鼓谱或厂商专有映射。pedal-ledger 重建踏板延音，punch-tape 关注纸带音域，本工具审计键号合流产生的释放冲突。

## 快速使用

需要 Python 3.10+，转换本身仅用标准库。在本目录运行，输出路径须尚不存在。Windows 用 `py -3` 替换 `python3`。

```sh
python3 drum_map.py inspect samples/adjacent.mid
python3 drum_map.py audit samples/adjacent.mid --track 2 --channel 10 --map samples/merged.csv
python3 drum_map.py convert samples/adjacent.mid --track 2 --channel 10 --map samples/merged.csv --output take-gm.mid --report take-gm.json
```

示例轨 2 有 24、26、42、44 四个源键，各 4、5、15、1 次击打。参照 [源鼓表](samples/source-kit.csv) 与 [目标鼓表](samples/target-kit.csv) 修改 [映射](samples/merged.csv)。需要保留的键也应填写同号映射。CSV 使用 UTF-8，必填 `source,target`，可选 `source_name,target_name`。可给未在本首出现的键预填行，以便下一首复用。用名称帮助确认音色，写入 MIDI 的是键号。

两个审计命令都向标准输出打印 JSON。退出码 0 表示审计通过，2 表示发现鼓轨问题，1 表示文件、选择器或 CSV 无效；命令行语法错误也使用 argparse 原生退出码 2，诊断写入标准错误。报告的 `keys` 按源键给出目标、实际击打、常规 Note Off、零力度 Note On、逐音压力和配对数。位置写为「小节:拍+拍内 tick」，小节和拍从 1 起算。绝对 tick 从 0 起算。`hits` 包含每次鼓击的原键、轨、起止 tick 和轨内事件序号。

### 为一套设备制备并复用映射表

```sh
python3 drum_map.py prepare samples/session.mid --track 2 --channel 10 --source-kit samples/session-kit.csv --target-kit samples/pedal-kit.csv --output draft.csv
```

两份音色表都是 UTF-8 的 `key,name`。程序只为所选轨道和通道中实际出现的音符及逐音压力建行，并在标准输出列出每项第一次出现的 tick、击打和压力次数、候选及选择依据。示例生成四行。其中三行能在目标鼓表中找到唯一同名音色。`44,Tight Foot` 没有同名音色，打开 draft.csv，按鼓机面板确认后，在该行填写目标键 44 和显示名 Pedal Hi-Hat，再保存为 confirmed.csv。[草稿](evidence/session/draft.csv) · [匹配依据](evidence/session/draft-decisions.json) · [填写后的示例](evidence/session/confirmed.csv)。

```sh
python3 drum_map.py convert samples/session.mid --track 2 --channel 10 --map confirmed.csv --output first-song.mid
python3 drum_map.py prepare samples/adjacent.mid --track 2 --channel 10 --source-kit samples/session-kit.csv --target-kit samples/pedal-kit.csv --reuse confirmed.csv --output next-song.csv
python3 drum_map.py convert samples/adjacent.mid --track 2 --channel 10 --map next-song.csv --output next-song.mid
```

第二首的四项决定均可复用。归一化后的名称须完全一致且唯一才会自动匹配，归一化处理 Unicode 宽度、大小写和连续空白。重名时保留候选键，目标格留空。复用时若音色名称已变或目标键已从当前设备表移除，相应行也须重新确认。`--reuse` 接受部分填完的草稿。有明确键号而没有旧名称的行按用户指定的旧键号复用。两张设备表均可省略；仅有曲谱时，可先列出所有实际使用的键再填写。

[含逐音压力的实际输出 MIDI](evidence/session/session.mid) · [GM 试听，3.2 秒](evidence/session/session.ogg) · [第二首的复用依据](evidence/session/reused-decisions.json)。

### 一次真实的失败与恢复

```sh
python3 drum_map.py convert samples/overlap.mid --track 2 --channel 10 --map samples/merged.csv --output clash.mid --report clash.json
python3 drum_map.py convert samples/overlap.mid --track 2 --channel 10 --map samples/separate.csv --output fixed.mid --report fixed.json
```

第一次在第 1 小节第 1 拍后 92 tick 命中。前一击 42 到 tick 120 才释放，44 在 tick 92 已开始。如果二者均写作 42，tick 120 的释放可能截断后一击。第一条命令保留诊断并阻止输出 MIDI。第二条把脚踩镲独立映射至 GM 44，可直接导入 [恢复后的 MIDI](evidence/demo/recovered.mid)。[冲突报告](evidence/demo/overlap.json) · [恢复报告](evidence/demo/recovered.json) · [GM 合成试听，3.2 秒](evidence/demo/recovered.ogg)。

### 支持范围

* 分别在同轨、MIDI Port、通道和源键中按先入先出配对。目标占用按 MIDI Port、通道和目标键检查。跨轨同 tick 的边界顺序在不同播放器之间可能有差异，因此报告潜在合流。跨轨开始、结束同一击的非常规编码须先整理在同一轨。保留声部中的独立遗留问题仅在可能影响所选声部时报告。
* 逐音压力的键号随鼓击移动，压力值和通道压力原样保留。若改键会让逐音压力作用到另一源键的活跃鼓击，或跨轨声部依赖的压力停留在旧键，审计会给出 tick、事件号和所涉鼓击。可拆分合并映射，或先在 DAW 将相关压力与鼓击整理到同轨。
* 元事件、调速和 SysEx 保留原字节。小节坐标采用轨 1 的拍号，未声明处采用 4/4；中途换拍从新小节开始。拍号的第三字节描述节拍器，第四字节参与计算记谱拍长。SMPTE 时基、格式 2、损坏轨块会有明确错误。控制器全音符关闭、通道重分配 SysEx 和设备自身的截音组不参与音符区间推演。
* 输出以临时文件和硬链接安全发布，目的地须为支持硬链接的文件系统。可先生成到电脑的工作目录，再把已完成的 MIDI 复制到踏板存储卡。已存在的文件保留原内容。如果输出 MIDI 写入出错，已成功发布的审计文件可用于定位此前的处理阶段。

## 复现

```sh
python3 -B samples/make_samples.py
python3 -B checks/v0.py
python3 -B -m unittest discover -s checks -p 'test*.py' -v
python3 -B checks/demo.py my-demo
python3 -B checks/session_demo.py my-session --audio
```

两个演示的目标均须为新目录。session_demo.py 使用 JDK 17+ 对照压力反例、两首样本和新输出；省略 `--audio` 可跳过渲染。demo.py 显示各条 CLI 命令并保存四份审计 JSON、两份 MIDI 和输出记录。加 `--java` 启用 JDK 17+ 的 Java Sound 独立解码对照。加 `--audio` 启用可选的 libfluidsynth、FFmpeg 与本地 `/usr/share/sounds/sf2/TimGM6mb.sf2`。独立使用 `checks/render.py --sf2 PATH` 可以指定其他 GM 音色库。样本音频用 Debian timgm6mb-soundfont 中的 TimGM6mb（Tim Brechbill、David Bolton，GPL-2）离线合成，工程不打包音色库。原创建谱脚本与示例 MIDI、CSV 可按 CC0 1.0 复用。

[阶段记录](evidence/stages.md) · [V3 执行记录](evidence/session/transcript.txt) · [15 项测试](evidence/final-tests.txt) · [规范元数据](project.json)
