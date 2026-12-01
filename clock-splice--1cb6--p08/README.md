# 字幕时钟拼接 · Clock Splice

将一组本地 HLS WebVTT 片段放回同一条字幕时间轴，并保留每一条字幕来自哪一片、原始时刻及重复决策。可以在播放器中打开产物，也可以给剪辑或字幕审校流程传递逐条 JSON 账本。

在本目录用 Python 3.10+ 运行。输出目录须尚未存在，其父目录须存在。完成解析后才发布整套结果。

```sh
python clock_splice.py examples/tide-clock/index.m3u8 tide-result
python clock_splice.py examples/karaoke/index.m3u8 song-result
ffprobe -v error -show_packets tide-result/track.vtt
python -B -m unittest discover -s tests -v
```

## 时间原点和重复

程序使用 90 kHz 整数时钟。将每个 X-TIMESTAMP-MAP 换算到相同 LOCAL 坐标，再展开 33 位周期。有相邻字幕证据时，以已知字幕的呈现时刻和播放列表经过的时长选择周期；空字幕段仍跟踪时钟映射；即使当前分片没有字幕也更新时钟。相差恰好半个周期时没有唯一结果，程序会报错。默认输出零点对应第一片映射中的 MPEGTS。知道视频零点的用户可使用 `--origin-pts TICKS` 指定。若结果出现负时刻，错误指出相应片段和字幕。数据缺少时钟重置信息的 EXT-X-DISCONTINUITY 播放列表会被拒绝，请按已知连续区段分别处理。

相邻片段可能完整重复跨界字幕。只有映射后的起止、标识、设置及正文全部等价，才按上一片出现的次数逐个匹配。同一片里两条相同字幕会保留。原样保留首份设置的书写顺序、说话人、换行与正文。V3 也换算正文内逐词出现的时间标签，允许相同字幕的各片使用不同 LOCAL 坐标。标签必须在字幕内部严格递增。输出 VTT 四舍五入至毫秒，JSON 中的起止保留整数 tick 精度。

输入是有 ENDLIST 的本地完整媒体播放列表。需 UTF-8 和相对分片地址。支持本项目示例中的 EXTINF、序号、目标片长、VOD 与版本声明。加密、主播放列表、独立初始化文件、远程抓流及 WebVTT STYLE/REGION 块超出此解析器的范围。没有视频时钟与不连续标记可依赖时，孤立相隔超过半个计数周期的片段无法唯一反推。

## 需求依据与实测

- yt-dlp 的用户报告记录了 HLS WebVTT 映射错误和首条字幕出现前计数器已经绕回的问题。这里为每次映射和重复匹配保留定位信息。V0 按报告中的时钟验证；V1 构造连续三个片段，导出四条字幕并去掉两个跨片副本。[映射问题](https://github.com/yt-dlp/yt-dlp/issues/474) · [绕回问题](https://github.com/yt-dlp/yt-dlp/issues/18127)
- hls.js 面向播放期间的字幕映射，本工具面向完成下载后的可复查产物。独立评审改变了同一映射的 LOCAL 锚点和设置排列，V2 修复了误判并保持原文形式。[hls.js 实现](https://github.com/video-dev/hls.js/blob/master/src/utils/webvtt-parser.ts) · [RFC 8216 §3.5](https://datatracker.ietf.org/doc/html/rfc8216#section-3.5)
- FFmpeg 的 ffprobe 独立读取了 Apple 公开样本构成的成品。100 个分片得到 600 个包，第一条为 8–992 毫秒，最后一条为 599000–599992 毫秒。仓内保留校验摘要与时刻，原片段按需由 tools/check_apple_sample.py 获取。V3 的两套局部逐词时刻得到相同的两处全局时间标签。最终复验额外覆盖 LOCAL 与全部字幕同时平移 14 小时，跨片副本仍落在正确的第 3 秒。[FFmpeg 文档](https://ffmpeg.org/ffprobe.html) · [真实测量](evidence/apple-474.json) · [逐词输出](evidence/karaoke/track.vtt)

原创代码及自制示例许可见 LICENSE。外部样本和标准归原权利人。Apple 验证脚本需要联网和系统 ffprobe，其他复现均可离线。
