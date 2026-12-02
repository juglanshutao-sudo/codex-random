# 字幕断行尺

用同一套时间码为 WebVTT 重新断行。短视频编辑可指定每行显示宽度、最多行数和阅读速率，导出字幕交给播放器，再用 JSON 定位需要逐条复核的台词。

## 运行一次重排

需要 Python 3.10+ 和 wcwidth。以下命令在项目目录运行。输出目录须尚未存在，其父目录须已存在。

```sh
python3 -m pip install -r requirements.txt
python3 cue_measure.py examples/sintel-en.vtt my-cut --width 33 --lines 2 --cps 17
python3 -m json.tool my-cut/report.json
```

`my-cut/captions.vtt` 可作为 HTML video 的 subtitles track。ID、时间行及设置、NOTE、STYLE、REGION 保留。输出编码 UTF-8，换行统一为 LF。示例的 14 条字幕中有 5 条调整断行、1 条需人工复核。[已生成字幕](evidence/sintel/captions.vtt) · [逐条报告](evidence/sintel/report.json)

## 如何读报告

`number` 从 1 开始，重复或缺少 ID 时仍可定位。`before_widths`、`after_widths` 以显示格为单位。汉字通常两格，组合音标与基字符合为一个字素，表情组合按 wcwidth 的字素规则测量。实际播放器使用比例字体，测量值适合批量筛查。速率以每秒可见的非空白字素计，计入标点；可按发行方要求调阈值。17 是默认参考值。

| 诊断 | 输出行为和编辑操作 |
|---|---|
| high-speed | 阅读速率超过设定值。转交编辑压缩台词或协商播出时长 |
| no-fit | 在既定宽度和行数下没有合法解，原样保留。可提高宽度或人工改写 |
| speaker-lines | 多人对白保留原行，供台词编辑决定各发言人的分行 |
| special-markup / unsupported-entity | 时间标签、ruby 等复杂标记原样保留，宽度与速率可能为 null |
| fixed-spacing / control-character | 原排版含需人工解释的空白或控制符，整条保留 |

行内 b、i、u、c、v、lang 标记以及可解析的单码点实体保留字面写法。候选断点取词间空格与宽字符边缘，避开常见禁则标点及不可断空格。规划先找最少行数，再比较各行剩余格数的平方和及断点代价。英文冠词、介词之后代价较高，逗号或句末之后较低。现有行首行末之外的普通空格按一格处理。中日文不做词典分词，阿拉伯文等复杂字体与比例字幕须在目标播放器复查。

## 复验

```sh
python3 evidence/probe_v0.py
python3 -m unittest -v
ffprobe -v error -show_entries packet=pts_time,duration_time -of csv=p=0 evidence/sintel/captions.vtt
```

[立项、需求与资料](docs/charter.md) · [阶段记录](docs/stages.md) · [素材与授权](docs/sources.md) · [混排输入](examples/mixed.vtt) · [混排报告](evidence/mixed/report.json)


## 用实际字体校样

导出 `captions.vtt` 后，可以让 Chromium 重新读取原生 WebVTT 轨道，按指定 CSS 字体、字号和可用宽度测量最长一行。该步骤需要 Python Playwright 与 Chromium。字体须安装在本机，浏览器按自身规则匹配及回退。校样保留原生解析得到的斜体、粗体与换行，输出 cue ID、起止秒数、行文本、像素宽度和溢出标记。此处在独立校样区测量，播放器私有样式、容器缩放和区域定位需要在实际播出端验证。

```sh
python3 player_audit.py evidence/player-sample.vtt --font "DejaVu Sans" --size 24 --width 90
python3 player_audit.py evidence/sintel/captions.vtt --font "DejaVu Sans" --size 24 --width 420
```

在 Chromium 156 的 24 px DejaVu Sans 下，八个 i 占 53.34 px，八个 W 占 189.84 px。终端模式下两者都是八格。90 px 的校样区能区别这两种交付风险。两个斜体说话人的对白经浏览器重开仍各占一行。[字体样例](evidence/player-sample.vtt) · [实测数据](evidence/visual-widths.json)

[独立评审、反例与复验记录](../_lab/batches/20261202-8fd9f3ac07/reviews/P05/)

本目录的程序由本批次编写。当前仓库未为本项目的原创代码指定单独的开源许可证。项目所用资料与第三方工具的出处见[来源说明](docs/charter.md)。
