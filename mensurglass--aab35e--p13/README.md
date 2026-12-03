# 双读谱 · Mensurglass

用一行音符写出两个先错开、再相会的声部。随附的原创小曲《芦声复返》（Where the Reed Returns）长约 12.5 秒。开头两声部的第二音相差一个脉冲，随后合拢。末段左声部等在 D4，右声部在它下方走完最后三音。

**直接听**：[立体声合奏](examples/reed/mix.wav) · [左声部 A](examples/reed/a.wav) · [右声部 B](examples/reed/b.wav)  
**打开乐谱**：[可编辑源谱](examples/reed/score.json) · [合奏 MIDI](examples/reed/mix.mid) · [A 声部 MIDI](examples/reed/a.mid) · [B 声部 MIDI](examples/reed/b.mid)

## 演奏一次

在本目录使用 Node.js 18 或更新版本，无需安装依赖。终端以 ASCII 显示符形与操作。

```sh
node cli.cjs shell
```

逐行输入以下命令。初始会合目标为 A 的源符 #11 和 B 的源符 #9。先听末段，再比较分组编辑。

```text
listen mix
rules 8
at 25
ungroup 8
at 25
undo
insert 7 E4/m
at 26
listen b
save edited-reed.json
export my-performance
quit
```

- 初始的 #8 在 A 声部缩短到 4，因为它与 #9 在三分 brevis 内配成一组。B 的 brevis 为二分，保持 6。
- 移除括号后，B 的 #9 仍在第 25 脉冲起音，A 的 #11 要到第 27 脉冲才进入。两者错开两个 minima。
- 撤销后，在 #7 后面插入一个 minima，原来两个目标 ID 保留。二者都在第 26 脉冲起音，新音获得 #12。
- `LISTEN` 优先使用系统播放器。Linux 尝试 aplay、paplay、ffplay，macOS 使用 afplay，Windows 尝试系统 SoundPlayer。若播放器无法打开音频设备，命令会保留 WAV、显示实际路径和故障原因。正常播放结束后会清理试听用的临时文件。

`show` 逐源符对照音高、起点和长度，`meet` 列真正同时起音的点，`table` 追踪每个时间片里的起音、持续音与尾声。竖向音程是 A 相对 B 的有符号半音数。时间片使用左闭右开区间，共同 minima 为单位。已有乐谱可用 `node cli.cjs shell edited-reed.json` 继续编辑。

## 从自己的旋律开始

```text
source [D4/s F4/s] A4/b G4/m [F4/s E4/m] D4/s [C4/b D4/s] A3/m D4/b
marks a 3 2
marks b 2 3
transpose b -7
lock 11 9
tempo 168
title Where the Reed Returns
rules
meet
```

`/b`、`/s`、`/m` 分别表示 brevis、semibrevis、minima。可以写 `Bb3/s`、`F#4/m` 等音高。方括号声明两个符形的上下文；两枚记号分别取二分或三分。第一个数字 T 控制每个 brevis 的 semibrevis 数，第二个 P 控制每个 semibrevis 的 minima 数。初始音列重输时会重建 ID 并清除旧锁定；局部编辑会保留各音原 ID。

`set` 改已有音，`insert` 与 `cut` 增删，`group` 与 `ungroup` 修改相邻分组，`undo` 可回退最近 100 次成功修改。输入错误会提示原因并保留旧谱。完整命令在 `help`。

## 导出与复核

```sh
node cli.cjs show
node cli.cjs export examples/reed/score.json my-performance
node cli.cjs export-midi examples/reed/score.json midi-performance
node verify.cjs
node test-cli.cjs
```

导出目录须使用新名称。完整导出含可再编辑的 JSON、逐音解释、垂直区间表、三个 Standard MIDI File 及三个线性 PCM WAV。合奏 WAV 将 A 放在左声道、B 放在右声道，单声部文件为单声道。普通音区采用 11025 Hz，高音自动提高采样率。单次 PCM 渲染上限四分钟，长曲可用 MIDI 导出。MIDI 使用 96 ticks/minima，首轨保存速度，两个声部各有独立通道。

[语法边界、手算谱与演奏提示](docs/score-guide.md) · [参照与实现对应](docs/references.md) · [阶段及核验记录](docs/verification.md)

Linux 安装带 SDL ALSA 和 disk 驱动的 ffplay 后，运行 `node test-cli.cjs --audio` 可复验无设备回退与正常播放。详见 [V2 查询记录](docs/V2.md) 和 [V3 播放记录](docs/V3.md)。
