# P05 — WebVTT 时间轴审校

研究日期 2026-12-01。受众是负责交付录播课、访谈字幕的编辑、无障碍制作人员及运行发布检查的维护者。

## 需求和参照

W3C WAI 指出时间戳制作费时，自动生成的字幕通常需要编辑，且内容应与音频同步。这里的可自动化步骤是导出后的静态时间轴检查。直接改变时间或措辞需要听原音。[WAI 字幕制作指南](https://www.w3.org/WAI/media/av/captions/#skills-and-tools)

WebVTT 当前候选推荐草案 §4.1 规定起始时间需按非递减顺序排列，每条结束时间须晚于起始时间，允许不同提示区间交叠。章节还有嵌套要求。可选择面向单行字幕的单独编辑规则，但不能把一般重叠报告为 WebVTT 格式错误。[WebVTT §4.1](https://www.w3.org/TR/webvtt1/#webvtt-cue-timings) [WebVTT §4.5](https://www.w3.org/TR/webvtt1/#webvtt-file-using-only-nested-cues)

| 参照 | 实际阅读的工作方式 | 设计取舍 |
| --- | --- | --- |
| [W3C webvtt.js](https://github.com/w3c/webvtt.js#api) | WebVTTParser 接收字符串并产生语法树，WebVTTSerializer 根据 cue 树写回。 | 将该工具留给完整语法验证。P05 提供面向文件行号的时间问题、编辑预览及仅替换局部字节的导出。 |
| [webvtt-py](https://webvtt-py.readthedocs.io/en/latest/usage.html) | 提供 cue 起止时间、标签原文与显示正文的不同访问方法，也支持区间查询。 | 可用作需要解析后重组字幕的脚本。P05 的补丁直接绑定原始行，以避免从对象重组无关片段。 |
| [FFmpeg](https://www.ffmpeg.org/ffmpeg-formats.html#webvtt) | WebVTT 解复用器支持多种轨道类型和分片时间映射。 | 适合媒体转换，包含字幕与音轨封装。小型实验给出重新导出对编辑材料的影响。 |

## 小型可复验实验

原创双人同时发言样例为 overlap.vtt，带 UTF-8 BOM、CRLF、头部标题、NOTE、STYLE、cue 标识符、位置设置和说话人标签。以下命令仅写标准输出。

```sh
ffprobe -v error -show_entries packet=pts_time,duration_time -of csv=p=0 overlap.vtt
ffmpeg -v error -i overlap.vtt -f webvtt -
```

两条字幕被本机 FFprobe 分别读取为 1.000–4.000 秒及 3.000–4.500 秒。FFmpeg 默认解码并导出时保留两组时间和文字，移除了头部标题、注释、样式、ID、位置和说话人标签，换行也改变了。结论仅针对该命令和样例，未测试其他模式。

## 候选及选择

1. 优先选择 vtt-timeline-review。入口为离线 Python CLI，读取单个 UTF-8 WebVTT 字幕。审查报告显示行号、定位用 cue ID、严重级别和原因。格式修复只处理可明确恢复的 ASCII 逗号毫秒分隔或箭头两侧缺空白的时间行，编辑者先看差异，再写新文件。非正时长、倒序和过界时间不猜测修复值。后者可能需要听音。默认允许同时说话；可配置单轨交叠提示。在包含嵌套区间的时间线上，逐条仅与前一条比较会漏报。
2. 备选 hls-vtt-mapcheck。目标是给流媒体打包人员检查播放列表中的多个 WebVTT 片段在媒体时间轴上的连续性。输入包括播放列表、分片和 X-TIMESTAMP-MAP，须处理 33 位 MPEGTS 回绕及 discontinuity。与现有工具的复用点是 FFmpeg 的时间映射。该方向更依赖多份真实分片与边界比对，所以本批建议选择前者。[HLS RFC §3.5](https://www.rfc-editor.org/rfc/rfc8216#section-3.5)

## 验收判据

- 正常运行可以按行找到错误，兼容可选小时和 >=100 小时，不把时间字段的分秒溢出当作可修复的标点问题。
- 含合法重叠及多条同时显示的普通字幕默认通过。单轨审查能识别非相邻重叠，邻接端点相同不算重叠。
- 修复应能预览，只有目标行中的必要标点或空白改变；无修复时输出与输入逐字节相同，再次预览为空。
- 样例至少覆盖 BOM、LF/CRLF/CR、无末尾换行、多行字幕、多语言、NOTE、STYLE、REGION、HLS 时间头信息、非空 ID、设置、语音标签；无效 UTF-8 和输出文件冲突产生明确错误。
- 范围是静态字幕时间行审校。合成、逐字 ASR 纠错、阅读速度行业阈值、完整 WebVTT 渲染、音视频对齐和 WCAG 符合性认证均需额外输入或流程。
