# CaptionSplice · 剪辑后重建字幕

把原片的外置 SRT 和最终保留片段的 CSV 交给 CaptionSplice，即可得到新时间线的字幕。剪辑师可以按结果文件逐条查到原字幕、保留的原片时间和对应剪段。适用于单个素材、原速硬切及片段重排或重复播放。

## 从样例开始

需要 Python 3.10 或更高版本，无第三方 Python 依赖。在此目录运行以下命令。导出命令的最后一个位置参数是要新建的目录，其父目录需要先存在。

```sh
python3 caption_splice.py check examples/meter.srt examples/highlights.csv --duration 10
python3 caption_splice.py export examples/meter.srt examples/highlights.csv my-cut --duration 10
```

这段原创仪表校准示例先播结果，再回到操作步骤，最后重放读数。三个字幕片段跨过剪口，需由编辑听看后校字。五个剪段合计 9.75 秒，生成六条字幕。查看 [源字幕](examples/meter.srt)、[剪辑清单](examples/highlights.csv)、[预期成片字幕](examples/expected/edited.srt) 和[逐条来源](examples/expected/provenance.json)。

## 接自己的剪辑

1. 从原片导出 SRT。默认按 UTF-8 读取，支持 BOM、CRLF、多行、原有文字标记与重复编号。其他文本编码可传入 `--encoding cp1252` 或 `--encoding utf-16`。
2. 从 LosslessCut 导出以秒为单位的三列 CSV，或自行用文本编辑器按 `start,end,label` 写入，每行一个剪段，无表头。含逗号的标签要用双引号。空起点表示零，空终点表示忽略该行的标记。区间可以相交或重复，文件行顺序必须与最终播放顺序一致。若视频实际在关键帧处切开，请使用实际切点。
3. 运行 `check` 预览。可用 `--duration 秒` 检查剪段和字幕是否超过真实原片长度。运行 `export`，同时得到 `edited.srt` 和 `provenance.json`。既有目录会触发错误；使用新的输出目录重试。命令成功返回 0，输入与路径错误返回 2。
4. 把 `edited.srt` 导入剪辑软件，与成片对照。来源表中 `clipped` 为真的字幕保留了原句全文；对照音轨手动删改未说出的字。脚本也保留同时说话的重叠字幕。只保留静音区段时，合法结果是空字幕文件。

## 时间与核对

所有区间含起点，不含终点。每次先求源字幕与本剪段的交集，再用此前所有剪段的累计时长换算目标时间。十进制秒在内存中精确到 18 位小数，写 SRT 时统一四舍五入到毫秒。完全落在同一个舍入位置的片段无法用正时长 SRT 表示，会列入 `collapsed`。接缝处会分别生成两条带独立剪段编号的字幕，便于校读。

`segments` 保存每个剪段在原片和成片中的区间；`cues` 的 `output_id` 对应新 SRT 编号。`source_ordinal` 按原文件出现顺序从 1 编号，可区分重复的原 `source_id`。`source_cue_s` 是原字幕完整区间，`kept_source_s` 是保留的小段，`timeline_s` 是剪后精确秒值，`srt_ms` 是实际写入 SRT 的整数毫秒。`source_ordinals_without_output` 含没有出现在任何输出字幕中的源条目。来源表保存两个输入和导出字幕的 SHA-256。

本工具处理单个外置 SRT、一个正常速度的视频源与顺序剪接。转场、速度变化、多机位、逐词时间与视频解码需要另外的输入模型。CSV 接受标准三列秒格式，其他工程格式、带标签额外列或帧编号的 CSV 需先转换。SRT 时间行采用标准逗号毫秒格式；带坐标的扩展时间行会报告错误。

## 复现与来源

```sh
python3 -B -m unittest -v
python3 evidence/probe.py
```

需求来自剪辑者关于外置字幕与剪后时间脱节的记录。区间与文件格式分别参考 LosslessCut、OpenTimelineIO 和美国国会图书馆。项目与示例为本批次原创，参考文档仅供设计对照。工具使用 Python 标准库、网页检索和 FFmpeg。更多来源、技术取舍和验收条件见[项目记录](evidence/design.md)。

## 听看实际导出

下载[9.75 秒成片 MKV](examples/highlights.mkv)，在 VLC 或 mpv 中选择字幕轨。波形来自本项目合成的仪表校准旁白和 440 Hz 测试音。若需完整原片与剪后文件，在装有 FFmpeg、ffprobe、flite 音源和 libx264 编码器的环境运行以下命令。

```sh
python3 examples/render_demo.py meter-demo
```

脚本从实际采样音频剪出各段，再封装可开关的 SRT 轨，最后用 ffprobe 独立检查视频时长与每一个字幕包的起止时间。[解码记录](evidence/render.txt)

## 定位成片中的一个剪口

```sh
python3 caption_splice.py locate examples/meter.srt examples/highlights.csv --at 6.75
```

成片 6.75 秒正好切入第 4 个保留区间，对应原片 6.25 秒。播放器应显示新的第 5 条字幕，来源是原第 3 条测试音提示。返回的 `segment` 表示实际画面来源，每个 `visible_srt_cues` 的剪段号表示该条字幕来源。当切点存在亚毫秒小数时，舍入后的字幕可以比画面早或晚不到半毫秒。静音处返回空字幕列表，终点本身不属于片内时刻。[此命令的输出](evidence/locate.json)

独立产品评审及后续复验见[批次评审](../_lab/batches/20261201-5abd1a/reviews/p05-product.md)。[迭代记录](evidence/design.md)列出长字幕轨的基准输入、前后结果和复现命令。
