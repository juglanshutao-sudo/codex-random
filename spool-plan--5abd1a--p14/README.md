# SpoolPlan · 章节交付台

播客制作人和有声书编辑把剪辑表里的样本序号、秒数和视频帧索引写进同一张表。SpoolPlan 按母带的实际帧数确定末章边界，生成 Audacity 区域标签、FFmetadata、Podcasting 2.0 章节 JSON，以及内嵌章节的 Matroska 音频。程序再从磁盘读取四份产物，逐章比较，并核对音频内容。

## 试听与运行

[试听四个提示音的章节样本](evidence/delivery/episode.mka) · [原始 WAV](examples/four-cues.wav) · [输入表](examples/four-cues.tsv) · [导出标签](evidence/delivery/labels.txt) · [播客章节 JSON](evidence/delivery/podcast.json) · [核对报告](evidence/v3.json)

需要 Python 3.10+、PATH 中的 ffmpeg 和 ffprobe。开发环境为 Python 3.12.14、FFmpeg 7.1.5、Linux。无需联网或安装 Python 包。在本目录运行，编译命令的目标目录须尚未存在。

```sh
python3 spoolplan.py compile examples/four-cues.tsv examples/four-cues.wav /tmp/spool-four-cues
python3 spoolplan.py audit examples/four-cues.tsv examples/four-cues.wav /tmp/spool-four-cues
```

编译先在临时目录写入、封装、重开文件，通过后发布成套产物；任一检查失败返回退出码 2。审计时从输入重新计算，不依赖保存的报告。支持 Matroska 的媒体播放器可打开 episode.mka，Audacity 可以从文件菜单导入 labels.txt。podcast.json 是可交给托管服务的 Podcasting 2.0 章节文件，服务端应提供 application/json+chapters 媒体类型。编译与核验均在本机完成。

## 章节表

UTF-8 TSV 的表头是 `start<TAB>title`，每行一章。首章从 0 秒开始，时间严格递增，最后一章延续到 PCM WAV 母带的末帧之后。标题支持 Unicode 和 `#;=\`，制表符和换行用于分隔。时间可用十进制秒、分数秒、`HH:MM:SS.s` 或 `帧号@每秒帧数`。例如 `30@30000/1001` 等于 1.001 秒，`39961@24000` 表示 24 kHz 音频的第 39961 帧，帧号从零开始。输入与章节边界计算全程使用有理数。FFmetadata 和 Matroska 章节按纳秒量化，Audacity 标签和播客 JSON 按微秒量化，恰好半刻度时向上取整；若章节在标签精度下消失，会指出章号。审计要求读回的时刻恰好等于各格式的目标刻度，报告另给出相对于原始时间的最大绝对误差。

若中间某章的标题恰好以反斜杠结束，FFmpeg 会把下一个章节行并入标题。工具会明确标出这一章，请调整标题结尾再交付。末章通过在文件末尾直接结束标题保留反斜杠。

## 复核与范围

```sh
python3 -B -m unittest -v
python3 spoolplan.py audit examples/four-cues.tsv examples/four-cues.wav evidence/delivery
ffprobe -v error -show_chapters -of json evidence/delivery/episode.mka
```

四章样本含 83,171 个 24 kHz 音频帧。末端在 Matroska 中为 3,465,458,333 纳秒。四个文件中观察到的最大偏差分别为纳秒输出的 1/3 纳秒和微秒输出的 1/3 微秒。程序按块读取 WAV 数据，核对声明的帧数，同时计算原始 PCM 的 SHA-256；重开媒体后比对声道数、采样率、整数位深和整条 PCM 数据的 SHA-256。截断母带或混入时长相同的另一段录音都会使审计失败。

输入支持 Python wave 能读的 8、16、24、32 位整数 PCM WAV，已用 44.1 kHz 双声道逐位验证这些位深的封装保真。按母带起点为零的连续章节表设计，输出采用 stream copy。实测样本是原创短提示音；另以跨 17 小时的时刻单测文本输出的进位。并未实测 17 小时的媒体文件。Matroska 容器内部随机标识会变化，复验以媒体内容和章节时刻为准。

[分阶段目标与实测](evidence/iterations.md) · [测试记录](evidence/v3-tests.txt) · [P13 独立复验记录](../_lab/batches/20261201-5abd1a/reviews/p14-product.md)

## 需求与参照

2026-12-01 查阅下列原始文档。Apple 提供节目描述、RSS 和媒体内嵌章节的工作流，Audacity 说明编辑者可在应用间传递采访片段的时间点。由此推断，同一剪辑表多次交付时，需要发现重录时间或编辑标题产生的分歧。此推断没有使用访谈或估算市场规模。样本可观察到的改善是一张表产生四份可核对的文件，并逐一报告误差。

- Podcast Index 的 JSON Chapters 1.2 规范允许通过 RSS 指向带数值时间的外部章节文件。导出含版本、章名、起止时间；读回时以十进制解析并检查重复键。承载服务与 feed 集成由制作者完成。[JSON Chapters 规范与示例](https://github.com/Podcastindex-org/podcast-namespace/blob/main/docs/examples/chapters/jsonChapters.md)
- Apple Podcasts 创作者文档列出播客制作人维护章节的途径。SpoolPlan 支持本地章节校对，交付的 Matroska 是无损母版。平台托管、RSS 分发和 Apple 端播放未在此验证。[Chapters on Apple Podcasts](https://podcasters.apple.com/support/5482-using-chapters-on-apple-podcasts)
- FFmpeg 的 FFmetadata 文档规定章节时基和特殊字符转义。本项目实际调用 FFmpeg 封装、用 ffprobe 从生成媒体读取原始整数时刻，比较了特殊标题和末帧边界。[FFmpeg Formats](https://ffmpeg.org/ffmpeg-formats.html#ffmetadata)
- Audacity 手册定义制表符分隔的区域标签。导出使用起点、终点、标题三列，并以独立解析器校对；此版仅验证文本数据，未运行 Audacity 图形界面。[Audacity 标签导入与导出](https://manual.audacityteam.org/man/importing_and_exporting_labels.html)

项目号 20261201-5abd1a-P14，负责人 /root/p14。源码与生成音频均为批次原创。示例四音按帧生成，运行 `python3 examples/make_audio.py` 可重建 WAV。FFmpeg、Audacity 和所引文档分别按其上游许可使用，未随项目分发。
