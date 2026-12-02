# Anchor Retime · 剪辑版本间的字幕重定时

编辑师可以把旧版字幕和一张声画锚点表交给同事，同事可用同一条命令生成新版 WebVTT，并复查每条字幕和每个逐词时标。适合保留镜头顺序、不同段落播放速度发生变化的剪辑。

## 跑一次完整交付

在本目录使用 Python 3.10 或以上版本，运行时仅依赖标准库。先比较干运行的时标，再保存字幕和机器可读报告。

```sh
python3 retime.py check examples/river.vtt examples/landmarks.csv --details
python3 retime.py apply examples/river.vtt examples/landmarks.csv release.vtt --details --json > release-report.json
python3 retime.py apply --help
```

示例是原创渡船对讲字幕。新版加了一秒片头，原片前六秒以 80% 速度播放，后六秒保持正常速度。旧版 9.000 秒的报铃在新版 11.500 秒响起。原来在第六秒前开始、之后结束的对白，其两个端点分别按对应段落重定时。源片的四条字幕、有重叠的应答和四个逐词时标均存在于输出。可直接比较[原字幕](examples/river.vtt)、[成片字幕](evidence/river-release.vtt)、[编辑台报告](evidence/desk-check.txt)和[逐条 JSON](evidence/retiming.json)。

## 制作自己的锚点表

1. 在两个剪辑中找到同一个声音或动作，从各自片头测量毫秒数。片头、速度改变处和片尾都是适合复核的位置。
2. 按旧版位置排列，写入 UTF-8 CSV。首行是 `source_ms,target_ms`，每行两个非负十进制整数，两列都必须严格递增。至少给两个锚点。[示例表](examples/landmarks.csv)
3. 运行 `check --details`。检查跨段对白、相邻段落的速度差、锚点覆盖范围，再运行 `apply`。已有目标文件需要显式传入 `--replace`。同一文件或其硬链接不能同时作为输入和目标。输出在同一目录暂存，验证通过后原子发布。
4. 按新版中的独立声音抽查结果。锚点处必然精确命中，抽查点应放在锚点之间。

| 参数 | 编辑含义 |
| --- | --- |
| `--outside reject` | 默认检查所有实际时标是否位于首尾锚点之内。越界时给出位置和修复方式。 |
| `--outside offset` | 首锚点之前以及尾锚点之后延续最近锚点的固定偏移。 |
| `--outside extend` | 越界后延续最近一段的速度。任何负的精确目标时间都被拒绝。 |
| `--details` | 逐条显示标识、源和目标区间及逐词时标。JSON 也给出首尾所在段。 |
| `--json` | 标准输出给出 JSON 成功报告。错误报告写入标准错误。退出码 0 表示成功，2 表示数据、策略或目标冲突，1 表示 I/O 失败。 |

## 如何读报告和处理错误

每段斜率是新版时长除以旧版时长的精确分数。`marks` 统计起止和行内时标出现次数，内侧锚点归入右段，末锚点归入最后一个内段。`cue_spans` 统计与段有正长度交集的 cue，包括整段被 cue 穿过且段中没有时标的情形。两侧开放区间用 JSON 的 `null` 表示无界。选择 `reject` 时两侧禁用。重叠数统计“开始时有前一条尚未结束”的 cue 数。

时间映射使用有理数运算，最后一次取整到毫秒，恰好半毫秒时向上。相同源时刻保持相同。两个不同源时刻四舍五入到同一毫秒时，操作会列出两者的源位置及冲突的目标值。这样能保住严格正时长、逐词次序，也能防止很短的交叠或空隙悄悄消失。可调整有关锚点，或在原稿中明确合并时刻后重试。[刻意过度压缩的锚点](examples/too-fast.csv) · [失败诊断与输出前后 SHA-256](evidence/recovery.json)

实际替换的字段只有 cue 起止和字幕正文中的逐词标签。UTF-8 BOM、各种换行、末尾换行状态、长短时间格式、标识、说话人、注释、CSS、区域、设置和转义字符均保留。脚本验证时间结构，设置、CSS 和其余标记按原样传递。一次在内存中处理一个字幕文件，报告默认省略逐条明细。

需要剪掉整段、镜头重排或处理 MPEGTS 回绕的项目有不同的时间线语义。此工具只处理连续单调映射及 WebVTT 字幕/说明文字，拒绝 HLS 的 `X-TIMESTAMP-MAP`，不解释任意元数据轨负载。播放器呈现、说话人语义和语言质量仍应在项目的交付播放器中复核。

## 需求依据与取舍

2026-12-02 核对的三个参照支持下列判断。用 CSV 交接能否节省实际团队工时仍需用户测量。

| 参照 | 已记录的做法 | 本工具的对应选择 |
| --- | --- | --- |
| Subtitle Edit | 编辑师可选取多处正确视频位置，或使用另一份字幕的对应行作为同步点。 | 读取人工选取的锚点，可在没有视频的机器上批量重放。锚点选择仍可在编辑器中完成。[Point sync](https://github.com/SubtitleEdit/subtitleedit/blob/main/docs/features/point-sync.md) · [使用另一份字幕](https://github.com/SubtitleEdit/subtitleedit/blob/main/docs/features/point-sync-via-other.md) |
| Aegisub | 时间平移可以作用于全选、选中或从当前行开始的区间，并支持起止选择和历史。 | 固定偏移是可比较的基线。不同速度段需要单独的斜率。CSV 和 JSON 可随交付保存。[Shift times](https://aegisub.org/docs/latest/shift_times/) |
| W3C WebVTT | 规范允许 cue 重叠，要求合法时序，定义独立的逐词时间、注释、样式和区域。 | 逐词和边界应用同一映射，严格检查毫秒压缩冲突。保真测试比较实际文件字节。[WebVTT](https://www.w3.org/TR/webvtt1/) |

## 复现和来源

```sh
python3 -m unittest -v
python3 evidence/probe.py
python3 evidence/recovery_probe.py
ffprobe -v error -select_streams s:0 -show_packets -show_entries packet=pts_time,duration_time -of csv evidence/river-release.vtt
python3 evidence/browser_probe.py
```

前三条仅需 Python 标准库。后两条为额外的独立解码器检查，分别需要 FFmpeg 和 Playwright Python 包加系统 Chromium。浏览器检查通过原生 TextTrack API 加载两个文件，并读取时长、位置、对齐、标识、文本和逐词节点。[浏览器原始读数](evidence/browser.json) · [FFprobe 数据包](evidence/ffprobe.csv) · [测试结果](evidence/tests.txt) · [迭代记录](ITERATIONS.md)

字幕、锚点、脚本、测试和文档均为本项目原创，按 [MIT 许可证](LICENSE) 发布。原始运行数据由随附脚本或注明的解码器生成。外部资料仅用于理解工作流程和格式语义。
