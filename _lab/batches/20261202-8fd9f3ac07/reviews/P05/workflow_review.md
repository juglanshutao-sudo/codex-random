# P05 · 字幕交付编辑工作流独立评审

签署人：`/root/workflow_review`，2026-12-01 UTC。受审版本为 `560fa5cbe8771e82309a5e9dfc62ce0372269e65`。从此提交用 `git archive` 单独解包；在解包目录运行 Python 3.12.14、wcwidth 0.9.4 和 FFprobe。本人未参与受审实现。

## 需求和参照

Subtitle Edit 的错误列表和断行功能证明编辑确实要核查读速及过长台词。Netflix 通则要求优先单行、需要断行时考虑词组和标点；其美国英语指南进一步规定双人对白可用紧接台词的连字符表示，每行最多一人。WebVTT 规范说明字面换行属于 cue 内容。把一段对白交给另一目标画幅时，这三者共同给出了可执行的检验标准。未做编辑访谈。[Subtitle Edit](https://subtitleedit.github.io/subtitleedit/features/list-errors.html) · [Netflix 通则 §4](https://partnerhelp.netflixstudios.com/hc/en-us/articles/215758617-Timed-Text-Style-Guide-General-Requirements) · [美国英语双人对白](https://partnerhelp.netflixstudios.com/hc/en-us/articles/217350977-English-USA-Timed-Text-Style-Guide) · [WebVTT](https://www.w3.org/TR/webvtt1/)

## 实际操作

```sh
python -B -m unittest -v
python -B evidence/probe_v0.py
python -B cue_measure.py examples/sintel-en.vtt wf-sintel --width 33 --lines 2 --cps 17
ffprobe -v error -show_entries packet=pts_time,duration_time -of csv=p=0 wf-sintel/captions.vtt
sha256sum wf-sintel/captions.vtt evidence/sintel/captions.vtt
```

7 项测试通过；2,646 个布局与 5 个字素/实体观测通过。真实 MDN/Sintel 文件导出 14 条，调整 5 条，标记 1 条。FFprobe 可读 14 包。重建字幕与随附成品的 SHA-256 均为 `477afbf074768458e1692486fccb3ef257c5a8e139e619862d0e47b14586fef3`。

我另写以下 3 条字幕，使用普通入口 `python -B cue_measure.py workflow.vtt wf-export --width 33 --lines 2 --cps 17`。对输入和输出分别执行上面的 FFprobe 命令并用 `diff -u` 比较，三组起点/时长完全相同，为 1.200/2.256、3.456/1.544、5.000/2.250 秒。第二条保留了声部、日文标点、由 e 和组合重音组成的字素及 ZWJ 表情，报告 13 格、8 个非空白字素。

```vtt
WEBVTT

speakers
00:01.200 --> 00:03.456 align:start
-Coming?
-Right here.

mix
00:03.456 --> 00:05.000
<v 葵>東京、café 👩🏽‍💻</v>

markup
00:05.000 --> 00:07.250
<i>-Hello!</i>
<i>-Hello.</i>
```

## 需修复及复审条件

**影响较高。** 第一条输出 `-Coming? -Right here.`；第三条也把两位斜体对白合并成一行。两条的 `diagnostics` 均为空。片段的总结果为 3 条、调整 2 条、标记 0 条。检查 `layout.arrange` 发现，它只在原始行首识别带后置空白的破折号或直接开始的 voice 标记。对已经按发行规范分配说话人的字幕，自动处理会抹去换人边界。

验收需要重放上述两条，保留逐行字面内容、cue ID、设置和时间，报告 `speaker-lines`，同时保持混排条目的计数和 Sintel 时间轴。请覆盖行首格式标记与破折号有无空格的组合。建议再用实际播放器的字幕轨检查说话人是否仍分属两行。V1 的普通布局和时间对齐已复现，工作流验收待此问题修订后复测。

## 冻结版本复审 · 通过

签署人：`/root/workflow_review`，2026-12-02 UTC。受审版本 `a6a1a134b9084c5d6d0b385cdf689e6e118eb33b`。重新从 Git 对象解包，重用上文自写的三条输入，另建输出目录。

```sh
python -B cue_measure.py workflow.vtt wf-ret --width 33 --lines 2 --cps 17
python player_audit.py wf-ret/captions.vtt --font 'DejaVu Sans' --size 26 --width 110
python -B cue_measure.py examples/sintel-en.vtt wf-sintel --width 33 --lines 2 --cps 17
python player_audit.py wf-sintel/captions.vtt --font 'DejaVu Sans' --size 26 --width 380
python -B -m unittest -q
python -B evidence/probe_v0.py
```

原失败两条的输出保持双行，原文、ID、时间和设置保留，均标记 `speaker-lines`。混排字幕保留为一行。总计 3 条、调整 0 条、标记 2 条。FFprobe 回读的 3 组起点/时长与上文一致。真实的 Chromium 156.0.8078.79 从原生轨道读回结果如下。

| cue | 原生轨道中的显示行 | 26 px 字体最大行宽 | 是否超过 110 px |
|---|---|---:|---|
| speakers | `-Coming?` 及 `-Right here.` | 152.96875 px | 是 |
| mix | `東京、café 👩🏽‍💻` | 174.09375 px | 是 |
| markup | `-Hello!` 及 `-Hello.` | 85.71875 px | 否 |

Sintel 重新导出的文件与样例成品逐字节相同。浏览器解析出 14 条，其中 2 条超过本次独立设定的 380 px。9 项测试、2,646 个布局及 5 个字素/实体用例全过。已验收说话人保护和指定浏览器字体下的校样。目标播放终端的样式及字体回退仍取决于部署。
