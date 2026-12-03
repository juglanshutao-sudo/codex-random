# 返始排练路书 • Score Awake

指挥说「从第二次到记号的地方开始」，可以用这份路书查到具体的演奏序号。工具读取 MusicXML 或压缩 MXL，逐小节说明这次从哪里来、原谱小节出现过几次。两个声部重复导出的标记只执行一次。

## 开始排练

使用 Python 3.9+，无需安装依赖或联网。在本目录运行：

```bash
python3 score_awake.py examples/ds-coda.mxl
python3 score_awake.py examples/ds-coda.mxl --source 2
python3 score_awake.py examples/ds-coda.mxl --step 5
python3 score_awake.py examples/two-endings.musicxml --json > rehearsal.json
```

第一条输出 D.S. al Coda 的路线 **1 → 2 → 3 → 4 → 2 → 3 → 5**。第 5 个演奏小节回到原谱第 2 小节，第 7 个经 To Coda 从原谱第 3 小节进入第 5 小节。第二条显示原谱第 2 小节在演奏序 2、5 各出现一次；第三条把演奏序 5 定位到第 2 小节第 2 次出现。末条将一、二房例谱的完整路书与反向索引写入 JSON，期望路线为 **1 → 2 → 3 → 1 → 2 → 4**。

`source` 是文档顺序，从 1 起。`label` 是印在谱上的标签，可以是 0、3a，也可以重名。`step` 是展开后的演奏序号。`passes` 由外至内给出反复段起点、当前遍、总遍数。`arrival` 解释到达这小节的动作。JSON 的 `measures` 中每个原谱小节都有一项，`steps` 为空表示路线未经过该处。完整输出见 [D.S. 金样](evidence/route.json)。

## 输入与演奏约定

- 输入为 partwise MusicXML 或 MXL。MXL 根据容器清单中的第一份主文档定位，支持子目录与 XML 命名空间。所有声部的小节标签和顺序须对应。标记可只出现在一个声部，同类属性冲突将停止编译。
- 左正反复、右倒反复与嵌套反复均按进入小节的顺序执行。首个无匹配正反复的倒反复可返回谱首。普通反复默认两遍，有 `times` 时采用指定总遍数。
- 常规一、二房以及 `1,2` 房接 `3` 房均可跨多个小节。首房的结尾有倒反复，各房依次紧接，最后一房可用 `discontinue`。房号须完整覆盖遍次。多支倒反复、房内嵌套反复及交叉段须人工检查。
- D.S. 与 To Coda 按 `sound` 中的同名 segno/coda 对接；D.C. 返回谱首。回返后激活 To Coda 和 Fine，各跳转记号最多执行一次。回返遇到普通反复时默认按最后一遍走，可用 `after-jump="yes"` 指定重奏。回返遇到房号时默认走尾房。
- 本版面向整小节排练，不渲染音高、节奏、MIDI 或分页。跳入反复段中部、段内同时触发跳转、显式 `time-only` 回放条件、小节内跳点及仅有文字或视觉标记的常见导航词会返回错误。纯文字检测覆盖英文 D.S.、D.C.、Dal Segno、Da Capo、To/Al Coda、Segno、Coda、Fine。其他语言的散文说明须人工辨认。限制为 32 MiB 文件或单个解包条目、每反复段 10000 遍、展开 100000 个演奏小节。

运行 `python3 score_awake.py examples/missing-segno.musicxml` 可检查故障定位。此例从第 2 小节删去 Segno，程序以状态 2 退出，在 stderr 报出 `missing-target`、声部 P1、谱序 4、标签 4 和失配名字 S。该位置就是发出 D.S. 的原小节。只有编译成功才向 stdout 写出路书。

## 设计参照与验证

工具采用路线表加双向查询的命令行形式。只排谱号的序列无法区分同名小节；树图虽能显示反复嵌套，遇到跨段 D.S. 时指挥需另行追踪；逐条事件日志能复盘，却需再扫全表才能定位原谱。保留原谱序、显示标签和演奏次序的行表可以直接解决这两种查找任务。

| 实际查阅的参照 | 本项目采用的做法 | 可比范围与差距 |
| --- | --- | --- |
| W3C MusicXML 4.0 的 [sound 元素](https://www.w3.org/2021/06/musicxml40/musicxml-reference/elements/sound/)和 [repeat 元素](https://www.w3.org/2021/06/musicxml40/musicxml-reference/elements/repeat/) | 区分显示文字与 playback，按目标名字配对，以 `after-jump` 控制回返后的反复。 | 规范还支持按遍次生效的 `time-only` 和位置偏移。本版对不能整小节解释的控制指令给出源位置。 |
| [music21 Expander.measureMap](https://music21.org/music21docs/moduleReference/moduleRepeat.html#music21.repeat.Expander.measureMap) | 将小节序号与可重复的印刷标签分别存储，采用文档中的两个单小节反复案例作外部已知映射。 | 该例展示索引 `0,1,1,1,2,3,3,4`。测试中将它转换为一基再比对。未运行完整 music21 曲库。 |
| [Verovio 的重复展开](https://book.verovio.org/advanced-topics/expansions.html) | 参考原谱和展开谱的链接思路，为每个演奏序号保留稳定原谱身份，同时预建反向索引。 | Verovio 还支持 MEI 中明确指定的 expansion 和渲染，本工具只读取 MusicXML 回放标记，不做 MEI 乐谱渲染。 |

```bash
python3 evidence/v0_probe.py
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest -v
```

V0 用两个独立的短状态轨迹检验「第二遍跳过一房」与「首次经过 To Coda 继续顺行」能否由小节状态表达。原始输出在 [v0.txt](evidence/v0.txt)。V1 加入多声部合并、MXL 解析、嵌套段、命名跳转、双向索引与拒绝见证，21 项自动验证通过。[V1 测试记录](evidence/v1-tests.txt)

## 截取下一段排练

要排「第二次到原谱第二小节起的三小节」，可直接使用原谱位置和出现次。命令打印演奏序 5、6、7，对应原谱 2、3、5。即使片段从回返中途开始，首行仍保留 D.S. 来源，进入尾声时保留 To Coda 来源。

```bash
python3 score_awake.py examples/ds-coda.mxl --start-at 2:2 --count 3
python3 score_awake.py examples/ds-coda.mxl --start-at 2:2 --count 3 --json
```

未指定长度时取 8 个演奏小节。片段在谱尾或 Fine 截止，JSON 同时给出要求长度和实际长度。找不到指定出现次时，错误中列出原谱该小节实际对应的演奏序。[片段输出](evidence/rehearsal.json)

## 审查与深化

| 阶段 | 改动和检查 | 证据 |
| --- | --- | --- |
| V2 | 独立审查以普通弓法指示和下乐章提醒触发了误拒。纯文字识别改为匹配完整导航短语，保留裸 Fine、D.S. al Coda 的缺标诊断。重跑原评审探针，裸 Fine 退出 2，两句普通文字均退出 0。 | [原探针重跑](evidence/v2-review-probe.txt) · [22 项测试](evidence/v2-tests.txt) |
| V3 | 增加指定出现次的排练片段。对明确写有「al Coda / al Fine」的回返，实际路线需触发相应动作。去掉整条 To Coda 指令会在原 D.S. 处指出缺失，错误的 Fine 会指出冲突位置。多声部提供的跳转保留原始声部名。此外用直接拼接的预期路线独立核对 100 组两层嵌套反复。 | [28 项测试](evidence/v3-tests.txt) · [代码 SHA-256](evidence/v3-sha256.txt) |

实际使用范围仍以整小节为单位。一般散文、语言变体或未按上述办法编码的演奏习惯需要指挥判断。测试包含官方文档的索引案例和原创小谱，尚未经过真实乐团合排验证。

[独立终验](../_lab/batches/20261202-713f199d/reviews/P08/final.md) · [需求与参照](../_lab/batches/20261202-713f199d/references.md) · [批次集成测试](../_lab/batches/20261202-713f199d/integration-tests.md)
