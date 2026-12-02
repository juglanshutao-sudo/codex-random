# Anchor Retime · 剪辑版本间的字幕重定时

编辑师可以把旧版字幕和一张声画锚点表交给同事，同事可用同一条命令生成新版 WebVTT，并复查每条字幕和每个逐词时标。适合保留镜头顺序、不同段落播放速度发生变化的剪辑。

## 跑一次完整交付

在 Linux 或支持 POSIX 文件权限和硬链接的文件系统中，使用 Python 3.10 或以上版本。运行时仅依赖标准库。先比较干运行的时标，再保存字幕和机器可读报告。

```sh
python3 retime.py check examples/river.vtt examples/landmarks.csv --details
python3 retime.py apply examples/river.vtt examples/landmarks.csv release.vtt --details --json > release-report.json
python3 retime.py apply --help
```

示例是原创渡船对讲字幕。新版加了一秒片头，原片前六秒以 80% 速度播放，后六秒保持正常速度。旧版 9.000 秒的报铃在新版 11.500 秒响起。原来在第六秒前开始、之后结束的对白，其两个端点分别按对应段落重定时。源片的四条字幕、有重叠的应答和四个逐词时标均存在于输出。可直接比较[原字幕](examples/river.vtt)、[成片字幕](evidence/river-release.vtt)、[编辑台报告](evidence/desk-check.txt)和[逐条 JSON](evidence/retiming.json)。

## 制作自己的锚点表

1. 在两个剪辑中找到同一个声音或动作，从各自片头测量毫秒数。片头、速度改变处和片尾都是适合复核的位置。
2. 按旧版位置排列，写入 UTF-8 CSV。首行是 `source_ms,target_ms`，每行两个非负十进制整数，两列都必须严格递增。至少给两个锚点。[示例表](examples/landmarks.csv)
3. 运行 `check --details`。检查跨段对白、相邻段落的速度差、锚点覆盖范围，再运行 `apply`。已有目标文件需要显式传入 `--replace`。发布仅支持常规文件，拒绝符号链接、管道、目录和输入硬链接。输出在同一目录暂存，验证通过后原子发布。
4. 在拟合点之间挑选可辨认的声音，另存核查表；加入容差后可让交付脚本自动拦住超差的字幕。

| 参数 | 编辑含义 |
| --- | --- |
| `--outside reject` | 默认检查所有实际时标是否位于首尾锚点之内。越界时给出位置和修复方式。 |
| `--outside offset` | 首锚点之前以及尾锚点之后延续最近锚点的固定偏移。 |
| `--outside extend` | 越界后延续最近一段的速度。任何负的精确目标时间都被拒绝。 |
| `--details` | 逐条显示标识、源和目标区间及逐词时标。JSON 也给出首尾所在段。 |
| `--observations FILE` | 核查独立观测点，在两种命令中均可使用。 |
| `--max-error-ms N` | 搭配核查表，设置最大绝对误差。超过容差返回 3 并保留原交付。 |
| `--json` | 完成计算后在标准输出给出 JSON 报告，超差时也保留全部读数。诊断写入标准错误。退出码 0 表示成功，1 表示 I/O 失败，2 表示输入或目标错误，3 表示观测超差。 |

## 用独立声音核查分段准确度

核查表首行是 `source_ms,observed_ms,label`。两列毫秒是同一事件在旧版和新版的实测时间。每条源时刻只能出现一次，并且与拟合锚点分开。标签可以包含用 CSV 引号包住的逗号。无需重排记录。核查沿用当前映射及越界策略，并使用与实际字幕相同的毫秒取整。

下面的第二版渡船剪辑在尾段引入两次额外速度变化。先用原锚点核查，再用剪辑表里的两个额外变速边界重建。两次核查使用相同的七个声音，20 ms 是这个示例选择的容差。

```sh
python3 retime.py check examples/river.vtt examples/landmarks.csv --observations examples/observations.csv --max-error-ms 20
python3 retime.py apply examples/river.vtt examples/landmarks-final.csv final.vtt --observations examples/observations.csv --max-error-ms 20 --json > final-report.json
```

第一次运行返回 3。旧 11.300 秒的船尾标记观测于新版 14.060 秒，原锚点预测 13.800 秒，提前 260 ms。最终映射预测 14.059 秒，这个点提前 1 ms。七点的绝对误差中位数由 3 ms 降至 2 ms，最大值由 260 ms 降至 8 ms。单看中位数会漏掉第一次运行的局部漂移。[两版锚点](examples/landmarks-final.csv) · [核查表](examples/observations.csv) · [首次报告](evidence/observations-before.json) · [最终报告](evidence/observations-after.json) · [字幕成品](evidence/river-final.vtt)

残差按“预测值减实测值”计算，正数表示字幕偏晚。报告提供逐点残差、带符号中位数、绝对误差中位数、95 百分位、最大值和超限数。百分位取向上整数秩，偶数点的中位数取两个中央值中较小者。容差包含边界。省略容差只测量。观测点只约束是否允许发布，字幕的重定时始终只使用拟合锚点。小样本和没有观测的区间仍需人工判断。

## 如何读报告和处理错误

每段斜率是新版时长除以旧版时长的精确分数。`marks` 统计起止和行内时标出现次数，内侧锚点归入右段，末锚点归入最后一个内段。`cue_spans` 统计与段有正长度交集的 cue，包括整段被 cue 穿过且段中没有时标的情形。两侧开放区间用 JSON 的 `null` 表示无界。选择 `reject` 时两侧禁用。重叠数统计“开始时有前一条尚未结束”的 cue 数。

时间映射使用有理数运算，最后一次取整到毫秒，恰好半毫秒时向上。相同源时刻保持相同。两个不同源时刻四舍五入到同一毫秒时，操作会列出两者的源位置及冲突的目标值。这样能保住严格正时长、逐词次序，也能防止很短的交叠或空隙悄悄消失。可调整有关锚点，或在原稿中明确合并时刻后重试。[刻意过度压缩的锚点](examples/too-fast.csv) · [失败诊断与输出前后 SHA-256](evidence/recovery.json)

新建文件权限为 0600。替换已发布的常规文件时继承已有的九个读取、写入和执行权限位。新文件的所有者、组和 ACL 由系统创建规则决定。若暂存期间检测到已有目标被替换或变动，操作会停止。适用于由可信制作者控制的输出目录。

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
python3 evidence/observation_probe.py
ffprobe -v error -select_streams s:0 -show_packets -show_entries packet=pts_time,duration_time -of csv evidence/river-release.vtt
python3 evidence/browser_probe.py
```

前四条仅需 Python 标准库。核查探针合成两份带 12 个脉冲的 8 kHz PCM WAV，重新解码两轨、测量起点，再用实际 CLI 驳回旧方案并保存新版。可加 `--audio-dir clicks` 导出两份音轨。脉冲是可复现实验材料。[音频观测与交付哈希](evidence/audio-check.json)

后两条为额外的独立解码器检查，分别需要 FFmpeg 和 Playwright Python 包加系统 Chromium。浏览器检查通过原生 TextTrack API 加载两个文件，并读取时长、位置、对齐、标识、文本和逐词节点。[浏览器原始读数](evidence/browser.json) · [FFprobe 数据包](evidence/ffprobe.csv) · [测试结果](evidence/tests-v3.txt) · [迭代记录](ITERATIONS.md)

字幕、锚点、脚本、测试和文档均为本项目原创，按 [MIT 许可证](LICENSE) 发布。原始运行数据由随附脚本或注明的解码器生成。外部资料仅用于理解工作流程和格式语义。
