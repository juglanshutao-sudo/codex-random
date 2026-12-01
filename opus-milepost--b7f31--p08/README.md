# Opus Milepost

把一份串接的 Ogg Opus 音频拆成逐链时长账单。音频馆员可以用它为节目片段登记精确的起止样本，查明编码延迟和尾部裁剪各占多少。输出的时钟固定为每声道 48,000 Hz，单声道与双声道可以相继出现。

## 从现成音频开始

在本目录运行。CLI 需要 Python 3.10+ 与系统动态库 libopus，示例音频已打包。重建与交叉验证还需要带 libopus 编码器的 FFmpeg 和 ffprobe。本批实测 Python 3.12.14、libopus 1.5.2、FFmpeg 7.1.5，Linux x86-64。

```sh
python3 milepost.py examples/dialogue.opus
python3 milepost.py --json examples/dialogue.opus > ledger.json
python3 -B -m unittest -v
```

| 链 | 声道 | 编码样本 | 首部跳过 | 尾部裁掉 | 可播放 | 文件内播放区间 |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| bell | 1 | 7680 | 312 | 791 | 6577 | [0, 6577) |
| answer | 2 | 12480 | 312 | 24 | 12144 | [6577, 18721) |

两链总计 18,721 个样本，约 0.390021 秒。JSON 另有十六进制流序列号、字节区间、页数、音频包数、原始采样率提示和 granule 起算位置。所有区间左闭右开。原文件只读，任何一条链不符合审计条件时程序在标准错误报告原因，退出 1。成功时退出 0。

## 如何核账

工具按物理页顺序读取输入，校验页校验和与连续标志，把跨页分段复原成 Opus 包。每包用 libopus 校验帧封装并取得帧时长。根据首个完成音频包所在页的 granule 与该页样本总数推回起算位置。非末页必须与累计样本逐页对齐。末页允许缩短，单页链可同时交代开头跳过和末尾裁剪。

```text
可播放样本 = 末页 granule − 起算 granule − pre-skip
           = 所有音频包的样本总数 − pre-skip − 末尾裁剪
```

例如已经从长录音裁出的链可能沿用旧时钟。直接把末页 granule 减去 pre-skip 会多算起算偏移。回归测试将所有音频页整体加 9876，并检查账单仍为 6577。

本版接收串行串接、含完整首尾、OpusHead v1 且通道映射族 0 的单声道与立体声文件。复用其他编码、缺页、末页无完整音频包、其他映射族、超过 16 MiB 的单包会给出诊断。帧内容的声学质量和解码误码检查仍需实际解码。扫描过程中仅保留当前跨页包及已完成链的账单。

## 证据与来源

2026-12-01 直接工作流试验用 FFmpeg 的正弦源生成 431 Hz 单声道和 719 Hz 双声道片段，分别截取 6577、12144 个样本。对归档文件调用 ffprobe，stream.duration_ts 分别为 6889 和 12456。逐段解码为 s16le，按声道数和样本字宽换算，才得到原始样本数。这体现了实际核账时容器时长和可听时长的差异。没有用户访谈或使用率数据。重跑 `python3 baseline.py`。原始输出见 [V0 解码对照](evidence/v0-oracle.json)。

| 参照与实际查看方式 | 在本项目的对应能力 | 当前差距 |
| --- | --- | --- |
| [opusfile 0.12 Stream Information](https://opus-codec.org/docs/opusfile_api-0.12/group__stream__info.html)，阅读 op_link_count、op_serialno、op_pcm_total | 一份文件逐链及合计，输出物理和播放区间 | opusfile 有寻址和解码接口 |
| [libopus 1.5 Decoder API](https://opus-codec.org/docs/opus_api-1.5/group__opus__decoder.html)，阅读并调用 opus_packet_parse、opus_packet_get_samples_per_frame | 逐包取得编码样本并检查帧边界 | 目前解析单一编码流的 Ogg 包 |
| [FFprobe 文档](https://ffmpeg.org/ffprobe.html)，阅读 show_entries 并实际查询两个音频；同时运行 FFmpeg 解码 | 拆出容器时长、头部延迟、尾裁及可听长度 | FFmpeg 支持的容器与音频编码范围更广 |
| [RFC 7845 §4.2–4.5](https://www.rfc-editor.org/rfc/rfc7845.html#section-4.2) 和 [RFC 6716 §3](https://www.rfc-editor.org/rfc/rfc6716.html#section-3)，阅读规格 | 单页、跨页、裁切后的非零起点及结束时间的计算 | 未覆盖广播接入时的残包恢复 |

重点难点是起算位置与首末页重合的情况。验收要求真实双链各自的样本数与逐链 PCM 解码相等，跨页重排保持时长，损坏或矛盾的输入产生失败诊断。CLI 和 JSON 账单是完整交付入口。作者为 P08，目录为 opus-milepost--b7f31--p08。查看 [阶段记录](STAGES.md)、[真实 JSON 账单](evidence/dialogue.json) 与 [测试输出](evidence/v1-tests.txt)。

源码和本项目生成的音频样本均使用 MIT 许可。原始音频由本项目的脚本生成，运行 `python3 make_demo.py` 可用本机编码器重新生成；不同编码器版本可能影响字节与包大小。外部软件沿用各自许可证。
