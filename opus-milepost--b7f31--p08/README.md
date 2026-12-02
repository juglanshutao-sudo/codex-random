# Opus Milepost

把一份串接的 Ogg Opus 音频拆成逐链时长账单。音频馆员可以用它为节目片段登记精确的起止样本，查明编码延迟和尾部裁剪各占多少。输出的时钟固定为每声道 48,000 Hz，单声道、立体声与环绕声可以相继出现。

## 从现成音频开始

在本目录运行。CLI 需要 Python 3.10+ 与系统动态库 libopus，示例音频已打包。重建与交叉验证还需要带 libopus 编码器的 FFmpeg 和 ffprobe。本批实测 Python 3.12.14、libopus 1.5.2、FFmpeg 7.1.5，Linux x86-64。

```sh
python3 milepost.py examples/programme.opus --at 18720 --at 18721 --at 28584
python3 milepost.py --json examples/dialogue.opus > ledger.json
python3 -B -m unittest -v
```

| 链 | 声道 | 编码样本 | 首部跳过 | 尾部裁掉 | 可播放 | 文件内播放区间 |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| bell | 1 | 7680 | 312 | 791 | 6577 | [0, 6577) |
| answer | 2 | 12480 | 312 | 24 | 12144 | [6577, 18721) |
| surround | 6 | 10560 | 312 | 385 | 9863 | [18721, 28584) |

programme.opus 三链总计 28,584 个样本，恰好 0.5955 秒。dialogue.opus 保留前两链。JSON 另有十六进制流序列号、字节区间、页数、音频包数、原始采样率提示和 granule 起算位置。所有区间左闭右开。原文件只读，任何一条链不符合审计条件时程序在标准错误报告原因，退出 1。成功时退出 0。

## 反查原始录音

使用零基全局样本索引。可一次指定多个 `--at`，结果保留输入顺序。索引 18,720 对应第二链的最后一个样本，18,721 是第三链的第一个样本。索引等于总长度时返回文件尾标记；负数及超过总长度的索引会报错。零长度链不占样本位置。

```sh
python3 milepost.py examples/programme.opus --json --at 18720 --at 18721 --at 28584
python3 verify_programme.py
```

JSON 的 `locations` 包含链编号、链内可播放偏移、加回 pre-skip 的编码样本偏移、包编号及包内偏移。索引均从零开始，链和包的编号从一开始。`granule_index` 表示这个样本开始前的 granule 刻度，播放完它后刻度加一。目标 Opus 包可能跨页，`first_page` 和 `last_page` 给出首尾物理页序号及其完整字节区间。这些页区间可用于复查封装；精确播放还需要解码器头信息和适当的预卷。示例中 18,721 位于第三链第一个包的偏移 312，该包位于物理字节 [6821, 9585)。见[三链查询账单](evidence/programme.json)。

## 如何核账

工具按物理页顺序读取输入，校验页校验和与连续标志，把跨页分段复原成 Opus 包。映射族 0 用 libopus 校验帧封装并取得帧时长。映射族 1 校验输出声道映射与耦合流数，对每链创建 libopus 多流解码器，按顺序实际解码每个复合包，取返回的每声道样本数。根据首个完成音频包所在页的 granule 与该页样本总数推回起算位置。非末页必须与累计样本逐页对齐。末页允许缩短，单页链可同时交代开头跳过和末尾裁剪。

```text
可播放样本 = 末页 granule − 起算 granule − pre-skip
           = 所有音频包的样本总数 − pre-skip − 末尾裁剪
```

例如已经从长录音裁出的链可能沿用旧时钟。直接把末页 granule 减去 pre-skip 会多算起算偏移。回归测试将所有音频页整体加 9876，并检查账单仍为 6577。

本版接收串行串接、含完整首尾、OpusHead v1 的映射族 0 文件与映射族 1 的 1 至 8 声道文件。复用其他编码、缺页、末页无完整音频包、其他映射族、超过 16 MiB 的单包会给出诊断。工具报告包和时间线的结构，不评估声学质量。逐页扫描时保留当前包、解码状态、每链账单及指定查询的结果。

## 证据与来源

2026-12-01 直接工作流试验用 FFmpeg 的正弦源生成 431 Hz 单声道和 719 Hz 双声道片段，分别截取 6577、12144 个样本。对归档文件调用 ffprobe，stream.duration_ts 分别为 6889 和 12456。逐段解码为 s16le，按声道数和样本字宽换算，才得到原始样本数。这体现了实际核账时容器时长和可听时长的差异。没有用户访谈或使用率数据。重跑 `python3 baseline.py`。原始输出见 [V0 解码对照](evidence/v0-oracle.json)。

| 参照与实际查看方式 | 在本项目的对应能力 | 当前差距 |
| --- | --- | --- |
| [opusfile 0.12 Stream Information](https://opus-codec.org/docs/opusfile_api-0.12/group__stream__info.html)，阅读 op_link_count、op_serialno、op_pcm_total | 一份文件逐链及合计，输出物理和播放区间 | opusfile 有寻址和解码接口 |
| [libopus 1.5 Decoder API](https://opus-codec.org/docs/opus_api-1.5/group__opus__decoder.html)，阅读并调用 opus_packet_parse、opus_packet_get_samples_per_frame | 逐包取得编码样本并检查帧边界 | 族 1 逐包解码使用更多 CPU；未实现映射族 2 等布局 |
| [FFprobe 文档](https://ffmpeg.org/ffprobe.html)，阅读 show_entries 并实际查询两个音频；同时运行 FFmpeg 解码 | 拆出容器时长、头部延迟、尾裁及可听长度 | FFmpeg 支持的容器与音频编码范围更广 |
| [RFC 7845 §4.2–4.5](https://www.rfc-editor.org/rfc/rfc7845.html#section-4.2) 和 [RFC 6716 §3](https://www.rfc-editor.org/rfc/rfc6716.html#section-3)，阅读规格 | 单页、跨页、裁切后的非零起点及结束时间的计算 | 未覆盖广播接入时的残包恢复 |

第三段示例为六个不同频率组成的 5.1 音频，编码为四路 Opus 流，其中两路耦合。逐链提取账单标出的原始字节、用 ffprobe 读声道数并用 FFmpeg 解为 s16le，得到 13154、48576、118356 字节。分别除以 2、4、12，与账单的 6577、12144、9863 完全吻合。另用两路时长不同的编码包验证错误路径。参考 [RFC 7845 §5.1.1](https://www.rfc-editor.org/rfc/rfc7845.html#section-5.1.1)、[libopus 多流解码接口](https://opus-codec.org/docs/opus_api-1.5/group__opus__multistream.html)和[逐链实际解码输出](evidence/programme-decode.json)。

重点难点是起算位置与首末页重合的情况。验收要求真实双链各自的样本数与逐链 PCM 解码相等，跨页重排保持时长，损坏或矛盾的输入产生失败诊断。CLI 和 JSON 账单是完整交付入口。作者为 P08，目录为 opus-milepost--b7f31--p08。查看 [阶段记录](STAGES.md)、[真实 JSON 账单](evidence/dialogue.json) 与 [最终回归输出](evidence/v3-tests.txt)。

源码和本项目生成的音频样本均使用 MIT 许可。原始音频由本项目的脚本生成，运行 `python3 make_demo.py` 可用本机编码器重新生成；不同编码器版本可能影响字节与包大小。外部软件沿用各自许可证。

## 本批独立验收

已验证源码版本 [`ece9fafdbd`](https://github.com/juglanshutao-sudo/codex-random/tree/ece9fafdbd4699d58177cbff64d65501da388634/opus-milepost--b7f31--p08)。独立审查记录见 [P08-p07](../_lab/batches/20261201-b7f31/reviews/P08-p07.md)、[P08-root](../_lab/batches/20261201-b7f31/reviews/P08-root.md)。
