# 环点账簿

给 WAVE 乐器采样写入循环区和根音，另存一份可交给采样器的 WAV。一次修改配一份可读的 JSON，可以复查每一帧、重新导入并导出有限次数的试听。Python 3.10+ 标准库，无需安装依赖；开发验证环境为 Linux、Python 3.12.14。

## 用长笛录音试一次

在本项目目录执行下面的命令。原音有 66,150 帧、双声道 24 位，例子选中第 22,050 至 43,102 帧，共 21,053 帧。两端均从零计数、包含在循环内。普通播放器可打开试听文件直接听到三轮循环。

```sh
python3 loop_ledger.py inspect examples/flute.wav
python3 loop_ledger.py apply examples/flute.wav examples/sustain.json my-flute.wav
python3 loop_ledger.py inspect my-flute.wav
python3 loop_ledger.py verify examples/flute.wav my-flute.wav --definition examples/sustain.json
python3 loop_ledger.py regions my-flute.wav -o my-regions.tsv
python3 loop_ledger.py render my-flute.wav my-audition.wav --loop 0 --cycles 3
```

[原始采样片段](examples/flute.wav) · [编辑定义](examples/sustain.json) · [已埋标记的乐器](examples/instrument.wav) · [三轮试听](examples/audition.wav) · [循环区间表](examples/regions.tsv)

## 编辑自己的录音

运行 `python3 loop_ledger.py inspect 自己的.wav -o 曲目.json`，用文本编辑器编辑文件，再按上方的 `apply` 和 `verify` 另存核对。每次指定一个新输出文件名，原文件和已存在的输出由系统保护。

| 字段 | 如何使用 |
| --- | --- |
| `source`、`schema` | 保留导出值。文件通过音频数据 SHA-256、时钟及声道几何绑定。 |
| `unity_note` | 原音对应的 MIDI 音高，0 至 127；本例 69 对应约 440 Hz。 |
| `pitch_fraction` | 无符号 32 位，1 半音等于 2³² 个单位。例如升 50 音分填 2147483648。 |
| `loops` | 数组顺序就是试听索引；复制一整行循环对象可新建循环，删行可移除，空数组清除所有循环。 |
| `id`、`mode` | 保持现有 cue 标识符；新例采用 1。模式支持 `forward`、`alternating`、`backward`，也能无损保存数值型扩展模式。 |
| `start_frame`、`end_frame_inclusive` | 帧是所有声道同一采样时刻。单帧循环允许起止相同，最后可用帧号是总帧数减一。 |
| `fraction`、`play_count` | 保存原始无符号 32 位循环小数和次数。0 次在 smpl 中指定无限重复。 |

对没有 `smpl` 的文件，inspect 提供根音 60 和空循环作为编辑起点。apply 将完整的乐器定义写进新文件；已有 `smpl` 则就地保留其块位置、厂商标识、产品、时钟、SMPTE 信息、厂商尾部和填充字节。音频块、广播元数据和未知块均按原顺序逐字节核对。verify 可选的 `--definition` 还会检查根音和整个循环表是否与预期相符。

regions 把每个循环的闭区间和半开区间并排列出，附帧数和秒数。例中 RIFF 的末帧为 43102，使用半开区间的程序应取 43103 作为停止位置；表中的时间列按整数帧边界换算，小数循环偏移仍保存在编辑定义中。

试听独立选择一个循环，按 `--cycles` 生成有限副本。交替型播放顺序如 1,2,3,2，再从 1 开始；反向型如 3,2,1。试听使用原速原音高，不模拟调音、键盘、音符释放或硬件的重复计数。扩展模式和小数分帧循环可保存，无法精确试听时会报错。试听文件只含 fmt 和 PCM 音频块，最大输出音频 128 MiB。

支持小端 RIFF WAVE 整数 PCM 8/16/24/32 位、交错多声道，支持 WAVE_FORMAT_EXTENSIBLE 的整数 PCM 子类型，校验有效位数和声道掩码。整文件读入内存。浮点、压缩、RF64、多个 fmt/data/smpl、截断与长度矛盾均会报错。采样器各自决定是否采用第二个循环或调音信息。

## 复现与来源

```sh
python3 -B -m unittest -v
# 可选的第三方回读，需系统安装 libsndfile
python3 -B evidence/readback.py
```

源码入口为 `loop_ledger.py`，底层 RIFF 读写见 `riff.py`。负责人 P08。需求场景、三个产品参照和样本授权见[资料与样本](SOURCES.md)；风险与测量见[迭代证据](evidence/iterations.md)。
