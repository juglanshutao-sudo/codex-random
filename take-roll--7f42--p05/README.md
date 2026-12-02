# Take Roll ｜ 声场交班单

两台录音机都录了 12B 场第 03 条。剪辑师要找 A 机 Boom：在示例的通道表里，`Unit A/12B-03.wav` 的**文件声道 1**对应**录音机输入 4**。相对路径、录音机卷号、轨道名和原始 iXML 标签可一起交给下一班核对。

## 生成交班表

需要 Python 3.10 或更新版，仅使用标准库。已在 Linux、Python 3.12.14 验证。进入本目录运行：

```sh
python3 take_roll.py "examples/day/Unit A" roll-A
python3 take_roll.py examples/day roll-day
```

第一条写出一份干净的单机报告。第二条处理同名的双机文件、一条无场记的环境声和一条刻意截断的素材，输出 4 个文件的记录并以 **1** 退出。直接打开[示例素材表](examples/report/clips.csv)、[声道表](examples/report/channels.csv)、[异常表](examples/report/diagnostics.csv)或[字段来源](examples/report/sources.csv)看看结果。

输入可为单文件或目录，目录按相对路径递归，匹配 `.wav`、`.wave`、`.bwf`，忽略扩展名大小写。输出必须是新的目录。重扫请换一个报告名，便于保留交班时的版本。成功生成且没有文件级错误时返回 0（可有 warning），遇到损坏或不支持的文件仍写出整批，返回 1；输入、输出路径或写盘错误返回 2。

## 阅读顺序

1. 打开 `clips.csv`，按 `status` 筛选。错误行可能有成功读取的局部信息，例如损坏文件的音频块完整，但尾部 iXML 损坏。查看 `diagnostics.csv` 的对应路径、错误码、字节位置或说明。
2. 用 `scene`、`take`、`tape` 和文件路径找素材。将 CSV 按 UTF-8 导入表格软件，路径、场号、条号、录音卷、备注、轨道名和来源值设为**文本**，保留前导零与原文字面值。字段保留原素材文本，导入未知来源文件时关闭表格公式求值。
3. 在 `channels.csv` 按 `file` 和 `file_channel` 排序。文件声道从 1 开始，由 PCM 的通道数决定。iXML 的 INTERLEAVE_INDEX 决定名称所属声道；CHANNEL_INDEX 表示设备输入编号。若两个 TRACK 抢占同一文件声道，归属字段留空，原始值仍在 `sources.csv`。
4. 以 `file`、`field`、可选的 `file_channel` 核对 `sources.csv`。其中路径保留原 TRACK 在文档中的顺序，`offset` 是从文件开头计数的零基字节位移。XML 标记对应 iXML 数据起点；固定 BEXT 字段对应字段起点；技术字段对应 fmt 或 data 数据起点。CSV 允许逗号、引号和换行。缺失值以空单元格表示。

时长基于完整 PCM 帧（所有声道的一个采样时刻）。`frames` 和 `duration_fraction` 是精确值，`duration_s` 是保留九位小数的显示值。BEXT 的 64 位 TimeReference 单位是自午夜以来的采样帧，同名 iXML HIGH/LOW 副本不一致时保留两个候选来源，素材行留空。BEXT 描述保持自由文本。开发时没有将机器厂商的描述字符串猜作场号、轨名或 SMPTE 帧码。

## 支持范围与参照

读取小端 RIFF/WAVE、整数 PCM（8/16/24/32 位整字节、最多 1024 声道）、WAVE_FORMAT_EXTENSIBLE 的整数 PCM 子格式、BEXT 固定头常用字段、无命名空间 BWFXML 的场记与 TRACK_LIST。音频以 seek 跳过；单个 iXML 限制 4 MiB。XML 格式错误、缺少场/条、轨道数与映射歧义均有诊断。RF64、BW64、压缩音频与厂商专属标签需要其他检查。样例是原创合成音，尚未在录音机实录档案或 Avid 回写流程上验证。

| 参照与依据 | 借鉴及当前差距 |
| --- | --- |
| [Sound Devices Wave Agent 用户手册，第 23 页](https://cdn.sounddevices.com/wp-content/uploads/2019/04/waveagent_en.pdf#page=23) | 采用场、条、圈选、卷名、备注等声报字段。Wave Agent 支持试听和交互式编辑，本工具交付只读批处理 CSV。 |
| [AETA 4MinX iXML 实现表](https://www.aeta-audio.com/downloads/legacy/4minx/AETA_4MinX_iXML_Implementation.pdf) | 分开处理 INTERLEAVE_INDEX 与 CHANNEL_INDEX。尚缺 4MinX 实机样本，无法替厂商特有扩展作兼容保证。 |
| [BWF MetaEdit 技术视图](https://mediaarea.net/BWFMetaEdit/tech_view_help) | 从技术字段回溯 RIFF 块，显式显示缺失或损坏的证据；覆盖面集中于现场交接，没有全套归档规范校验。 |
| [FFmpeg 用户邮件，2024-09-20](https://ffmpeg.org/pipermail/ffmpeg-user/2024-September/058703.html) | 用户在音频探测输出与剪辑软件所示轨道数据之间遇到差异。这里直接提取轨道字段并保留来源。 |

## 复核与归属

```sh
python3 -B -m unittest discover -s tests -v
python3 examples/make_day.py generated-day
python3 take_roll.py generated-day generated-report
ffprobe -v error -show_entries stream=codec_name,channels,sample_rate,duration_ts,time_base -of json "examples/day/Unit A/12B-03.wav"
```

另有 [FFmpeg 生成的六声道 24 位文件](examples/interop/surround.wav)和[对应报告](examples/interop-report/clips.csv)。运行 `sh examples/make_surround.sh new-surround.wav` 可重新生成。扩展头提供有效位宽和扬声器掩码，掩码描述声道布局，录音机输入号仍取自 iXML。扫描因损坏中断后，尚未定位的元数据标为 `unverified`。

测试从磁盘生成声音文件，调用 CLI，再用 CSV 解析器重新打开输出；ffprobe 为可选的独立技术参数对照。样例生成器只接受新的目录。[阶段记录](evidence/stages.md)列出实现变化、验收证据和剩余检查。

负责人为 20261201-7f42d6a9/P05/lead。项目目录 `take-roll--7f42--p05`。原创 Python 代码、样例声音与生成的示例报告采用 [MIT 许可](LICENSE)。外部链接仅用于设计、需求与技术对照，未随包再分发手册或第三方录音。

[独立审查、发现的问题与复验](reviews/README.md)
