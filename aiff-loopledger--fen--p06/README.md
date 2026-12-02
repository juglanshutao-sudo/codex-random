# 音色循环账 · AIFF Loop Ledger

从老采样器音色中找出按住琴键和松键后分别使用的循环，导出完整的循环片段，或生成按循环方向重复播放的 WAV。适合迁移 AIFF 音色库时核对丢失的端点与播放方式。

**试听原创建模钟声**　[原始 AIFF](samples/bell.aiff) · [按键保持段，0.5 秒](samples/held.wav) · [松键往返，两周期约 1.8 秒](samples/release.wav) · [原始标记与区间读数](evidence/demo.json)

## 运行

Python 3.9 或以上，使用标准库。在本目录运行以下命令，输出文件名需尚未占用。

```sh
python3 loopledger.py inspect samples/bell.aiff
python3 loopledger.py extract samples/bell.aiff sustain held-copy.wav
python3 loopledger.py audition samples/bell.aiff release bounce.wav --cycles 2
```

| 操作 | 得到的结果 |
| --- | --- |
| `inspect` | JSON 中列出位深、声道数、采样率、PCM 起始字节、标记号与名称、乐器参数及两种循环的解析结果。没有 INST 的普通音频会返回空循环表。 |
| `extract` | 将 `sustain` 或 `release` 对应的源音频区间按原序写入新 WAV。 |
| `audition` | 按所选角色的正向或往返方式展开指定数量的周期，默认三次。 |

样例的 `sustain` 引用标记 7 与 19，对应双声道帧区间 [4000, 12000)。在 16000 Hz 下恰好半秒。`release` 引用标记 22 与 36，对应 [14800, 22000)。每个往返周期包含 7200 个正向帧和 7198 个反向内部帧。转向时两个端点各播放一次。对于只有一帧的循环，每周期播放该帧一次。试音直接使用源幅值和速率，保留 MIDI 音高、力度和增益字段供查阅。

## 批量迁移核查

```sh
python3 loopledger.py catalog samples > source-inventory.json
python3 loopledger.py catalog samples --target trinity-pbs > trinity-inventory.json
```

`catalog` 递归检查扩展名为 .aif、.aiff 和 .aifc 的普通文件，跳过链接，按相对路径排序。每行音色记录显示活动循环、原始乐器字段、结构诊断与预期播放差异。损坏或格式不受支持的文件保留在报告中，其余音色继续检查。查看 `scan_errors` 可定位读取失败的子目录。

`source` 只检查源文件。选用 `trinity-pbs` 时，松键循环会标记为在该机型上忽略，往返保持循环会提示在该机型上按正向播放。样例报告有一个需要复核的音色。核查依据是 Trinity PBS 指南所述的循环行为；音量包络、音高映射、插值和不同固件的听感需在相应设备上检查。[样例迁移清单](evidence/catalog.json) · [Korg 指南](https://cdn.korg.com/us/support/download/files/09191bb1b4d91667196a8750bd827288.pdf#page=38)

目录报告状态码为 0 表示完整扫描且无发现，1 表示已输出报告并有待查项，2 表示命令或目录无效。单文件操作中，超界 MIDI 音符、音分、力度或倒置范围会作为结构化 `warnings` 同时出现在查看和导出回执中，附原值、字段名与约束。循环端点有效时仍可导出 PCM，严重结构错误以 2 退出。

## 文件与时序

- 支持 FORM AIFF 中单声道或双声道、8/16/24/32 位有符号大端整数 PCM。输出 WAV 采用小端整数，8 位数据转换为无符号。AIFC、浮点、其他位深或声道布局会报错。分数采样率能查看，导出时会提示 WAV 的整数采样率限制。
- 从 FORM 边界扫描块目录，处理奇数字节填充。MARK 内的 Pascal 名称按 MacRoman 显示，依标记 ID 解析 INST 引用。MARK 位置以采样帧计，与它在表中的序号及 SSND 字节偏移各自独立。
- `start` 包含首帧，`end` 指向最后一帧之后。SSND 起始跳过 offset，音频长度由 COMM 帧数确定。循环关闭时忽略引用，遇到活动循环引用缺失、倒置或超出长度会报错并以状态码 2 退出。
- 分块读取前进和后退的交错声道，导出后重新打开 WAV，核对位深、通道、速率、长度及 PCM SHA-256，再将结果发布到目标路径。源文件始终只读。输出目录所在文件系统需要支持硬链接。WAV 是供听审的音频，归档时宜将原 AIFF 与标记信息一起保留。

## 需求与参照

1. Korg Trinity 的扩展指南记录了真实迁移差异。该机型保留一个循环，遇到 AIFF 的往返设置会按正向播放，并忽略松键循环。两个角色可分别提取，让维护者听到迁移前后的差异。本文使用原始文件生成预览，没有进行实体 Trinity 试验。[Korg 选件指南，第 35 页](https://cdn.korg.com/us/support/download/files/09191bb1b4d91667196a8750bd827288.pdf#page=38)
2. Apple AIFF 规范把标记放在采样帧之间，MARK 的 ID 可与排列次序不同。实现依此使用半开区间，并用带奇数长度块、非零 SSND 偏移、乱序标记的双声道音色验收。规范没有给出每台硬件在转向处的逐样本取舍，预览采用上文明确的单次端点策略。[Apple AIFF 1.2，McGill 镜像](https://ich.music.mcgill.ca/classes/synth/AudioIFF1.2.1/AudioIFF1.2.1.html)
3. LibAiff 同时提供乐器调音、MIDI 范围及 sustain/release 的解析位置，并在停用时忽略循环指针。账单同时给出原始标记号、名称与解析后帧号，能回到源文件查证。[LibAiff 手册，第 14 节](https://aifftools.sourceforge.net/libaiff/MANUAL.html)
4. FFmpeg 作为独立 PCM 解码器参与验证。V0 将解出的每个声道采样与制作音色时的缓冲区逐字节比对。它只作为开发校验依赖。[FFmpeg 文档](https://ffmpeg.org/ffmpeg.html)

## 复现与归属

```sh
python3 -m unittest -v
python3 evidence/v0.py       # 需要 ffmpeg
```

[源码](loopledger.py) · [样例生成器](samples/make_demo.py) · [自动化测试](test_loopledger.py) · [阶段与验收记录](STAGES.md) · [独立审查](../_lab/batches/20261201-fen-781d/reviews/P06-review.md)

项目 `20261201-fen-781d-P06`，负责人 `/root/p06`。Python 实现、夹具和音色为本项目原创。外部格式规范及手册仅用于行为对照，未打包其代码、文本或样本。

## 交付核对

已复验版本 `3bebe0947c4a`。可在本目录运行 `python3 loopledger.py inspect samples/bell.aiff`。[最终独立复验](../_lab/batches/20261201-fen-781d/reviews/P06-final.md) · [批次记录](../_lab/batches/20261201-fen-781d/report.md)
