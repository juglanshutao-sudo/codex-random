# Turn Rest · 分谱翻页校对台

单簧管分谱第 2 小节上声部有整小节休止，下面的声部却一直奏到翻页之后。再往后，第 7 小节有四秒休止，却要在同一段休止里先翻过去、再因反复翻回来。Turn Rest 按实际演奏顺序指出这些位置，给出可在制谱软件里试调的分行。两次调整分谱的分页后，这份练习谱上四秒以内无法完成的翻页从三处降至零处。[初稿报告](evidence/before.txt) · [第一次调页](evidence/first-edit.txt) · [定稿报告](evidence/final.txt)

## 使用

在本目录执行。运行和测试只需 Python 3.10+ 标准库，已使用 Python 3.12.14 验证。

```sh
python3 turnrest.py examples/rehearsal.mxl
python3 turnrest.py examples/revised.musicxml
python3 turnrest.py examples/final.musicxml --format json
python3 turnrest.py examples/rehearsal.mxl --bpm 72 --minimum 3.5 --first-side left --windows-only
python3 -B -m unittest -v
```

请从制谱软件导出带分页、分行的演奏分谱。多分部总谱可用 `--part P1` 选择分部，但总谱的分页可能与纸质分谱不同。页码从第一张含音乐的页面算起。音乐从右页开始时，翻过第 1、3、5 页需要动手；从左页开始时，翻过第 2、4、6 页需要动手。请按实际装订选择 `--first-side`。

默认按谱中可机读的速度计算。未标注初始速度时请用 `--bpm` 输入四分音符每分钟数，该选项会覆盖整份速度表。最低翻页时间由 `--minimum` 设定；默认四秒来自新加坡交响乐团的分谱指南。需要进入表格、脚本或留档时可用 `--format json > report.json`。[新加坡交响乐团交稿指南，第 8 页](https://web-assets.sso.org.sg/documents/SSO-Music-Preparation-Guidelines_Updated2023.pdf#page=8)

| 报告项 | 读法 |
|---|---|
| `visit`、`from`、`to` | 第几次进入小节、离开与进入的书面小节号，反复后会重新出现相同小节号 |
| `before_seconds`、`after_seconds` | 离开前一页的末次发音至分界、分界至翻到页的初次发音，有连续整小节休止时可跨小节累计 |
| `WINDOW` | 可用的连续静默足以容纳同一空档内的全部翻页 |
| `SHORT` | 可用秒数不足。多次翻页共享空档时，需将每次翻一张纸的最低时间相加 |
| `MANUAL` | 此处涉及跨越多张的回跳或跨页，同一空档内的动作须人工核对 |
| `SINGLE BREAK MOVES` | 分别尝试将某一分页移至相邻谱表系统的起点，模拟整首曲子后按问题数排序。每条是一项独立改动，实际排印后的版面需重新核查 |
| `PAGINATION UNKNOWN` | 文件没有显式的内部分页。程序仍给出有时间依据的小节分界，不能判定哪几处翻动纸页 |

`--windows-only` 按指定阈值筛出符合时长要求的翻页；分页未知时，筛出符合要求的小节边界。解析错误或不支持的记谱返回码为 2，正常生成报告返回 0，符合时长要求的条目仍应检查提示、换乐器和实际印出的谱面。

## 场景与参照

美国国家交响乐团首席谱务 Marcia Farabee 在一手工作记录中写到排练前要修复翻页。MuseScore 文档也描述先确定翻页、再移动系统的制谱流程。逐次列出不足的窗口，可让谱务在改版前后核对同一问题。尚未进行现场演奏者试用。[谱务工作记录](https://iml.esm.rochester.edu/polyphonic-archive/article/your-librarian-and-your-orchestra-just-how-do-the-players-get-the-music/index.html) · [MuseScore 分谱分行工作流](https://handbook.musescore.org/formatting/systems-and-horizontal-spacing)

- LilyPond 的最优翻页同时考虑反复首尾的回翻。Turn Rest 通过展开演奏路径，在导出的分谱上重现回翻，并标出共享空档。实际的排版宽度、撑满或压缩乐谱的计算仍交给制谱软件。[LilyPond 2.24](https://lilypond.org/doc/v2.24/Documentation/notation/page-breaking)
- MuseScore 可移动小节、锁定系统并查看版面。Turn Rest 的修订候选以真实导出的系统起点为锚点；允许调入更多小节的实际页高须在编辑器里核对。[MuseScore 页与垂直间距](https://handbook.musescore.org/en_gb/formatting/pages-and-vertical-spacing)
- MusicXML 使用 backup/forward 协调声部、print 表示分行分页。程序用精确分数累计时值，按全部声部上实际发声区间的并集计算，速度改变时分段积分。有限的反复支持常规小节上的前后反复、指定次数与首次隐式回到第一小节，回到反复开始后使用该书面位置的速度。延音线所在的音符照常占用演奏时间。提示音按发声保守处理。[声部推进](https://www.w3.org/2021/06/musicxml40/musicxml-reference/elements/backup/) · [分页](https://www.w3.org/2021/06/musicxml40/musicxml-reference/elements/print/) · [反复](https://www.w3.org/2021/06/musicxml40/musicxml-reference/elements/repeat/)

以上对照均查看文档。没有安装并使用 LilyPond 或 MuseScore 排印本示例。装订前由谱务检查的项目包括自由速度、呼吸、弱音器、脚踏、翻谱人的手势等。程序遇到第一第二结尾、跳转、嵌套反复、倚音、多小节折叠休止、显式插入空白页等会报告相应小节并停止。仅用文字写出的导航或速度指令需要人工核对；报告列出 words 所在小节。

## 开发与复现记录

| 阶段 | 实际变更及检验 | 证据与剩余问题 |
|---|---|---|
| V0 | 建立多声部发声并集／静默窗口查询；对四拍内双声部的 256 种占用组合、每组合的五个边界，与独立逐格扫描比较 | 1,280 次对照通过。[测试源码](test_windows.py) · [原始输出](evidence/v0.txt)。当时尚未解析实际文件 |
| V1 | 实作 MusicXML/MXL 导入、精确时值、速度、反复、物理纸页、候选改版、文本／JSON 和可运行练习谱 | 十二项测试通过。[测试记录](evidence/tests-v1.txt) · [定稿 JSON](evidence/final.json)。原谱问题数 3 → 2 → 0。导出软件容许没有显式页边界，需向使用者提示 |

**真实导出检验（2026-12-01 UTC）。** MusicXML 出版方提供的 Finale 导出《越後獅子》有 47 小节；其 MXL 展开得到 46 个演奏分界。原谱 divisions 为 8，初始四分音符速度 92；第 4 小节末尾 4 个 divisions 的休止，手算 `(4/8) × 60/92 = 0.326087` 秒，与报告相符。文件有分行却无显式内部分页，因此没有计入任何实际纸页翻动。另用出版方的 Saltarello 检查含导航记号的错误路径，第一小节即返回需人工检查。[出版方样例与出处](https://www.musicxml.com/music-in-musicxml/example-set/) · [实际运行 JSON](evidence/echigo.json) · [Saltarello 实际诊断](evidence/saltarello.txt)

```sh
curl -fsSL https://wpmedia.musicxml.com/wp-content/uploads/2021/06/Echigo-Jishi.mxl -o /tmp/turn-rest-echigo.mxl
python3 turnrest.py /tmp/turn-rest-echigo.mxl --format json
curl -fsSL https://wpmedia.musicxml.com/wp-content/uploads/2021/06/Saltarello.musicxml -o /tmp/turn-rest-saltarello.musicxml
python3 turnrest.py /tmp/turn-rest-saltarello.musicxml --part P1 --bpm 96
```

核验文件 SHA-256 分别为 `e22c3d5181cab2897ebeb8bde8baafe03ff207f939a5a3a520eabc958f50f575`、`34fb162c41efa1c1a32e3957b2ec53c83bbed160bdd3f919b1be731f27b34973`。项目内程序、测试及「Changing Leaves」练习谱均在本次项目中编写；外部乐谱仅发布来源、校验值与本工具的检测结果，原文件依出版方条件使用。本目录没有单独授予额外的软件许可。工程采用 Superpowers 的测试先行做法、Python 标准库与公开 MusicXML 规范。

## 审查修正与调页复核

另一位评审者在带有 release 的大提琴分谱中发现一处误报。第 17 小节末音延后一个四分音符释放，初版错误地把翻页前后的静默相加成三秒。V2 按各音符位置的 divisions 读取 attack 和 release，独立移动实奏起点和终点，保留书面时值与分页时刻。相同输入现在给出页前 0 秒、页后 2 秒，标为 SHORT；普通输入仍为 1 + 2 秒。测试覆盖提早和延迟、正负小数、零值、MXL 和筛选。跨出书面小节或导致零／负发声时长的偏移会给出小节号并停止。起音和延音线的组合遵循 MusicXML 的约束。[属性定义](https://www.w3.org/2021/06/musicxml40/musicxml-reference/elements/note/) · [V1 重现](evidence/review-original.txt) · [V2 复测](evidence/review-fixed.txt) · [15 项测试](evidence/tests-v2.txt)

V3 增加两个谱务操作。打开 `--explain` 会列出静默窗口两端所有限制该窗口的音符，包括小节、演奏遍次、谱表、声部和音高。没有前音或后音时，对应一侧显示乐曲端点。使用 `--compare` 可直接对照同一分谱两次导出，每条差异对应唯一的演奏遍次，含前翻和回翻。比较前须确认两份导出都含显式分页，且选定分部除 print 排版指令、XML 空白及属性顺序外完全相同；若原谱、音高、休止、小节编号或速度指令变化，程序要求分别分析这两份谱。

```sh
python3 turnrest.py examples/rehearsal.mxl --explain --compare examples/final.musicxml
python3 turnrest.py /tmp/turn-rest-echigo.mxl --explain --format json
python3 -B -m unittest -v
```

在示例初稿中，声部 2 的 G4 限制第 2 → 3 小节的页前和页后。改版后，第 8 次进入小节时原需回翻的动作消失；全曲另外出现两个四秒可用的正向翻页，两者均列在差异报告中。对真实《越後獅子》原 XML 的音高、时值和声部再核对，第 4 → 5 小节的 0.326087 秒窗口两端均为声部 1 的 F4，分别位于演奏遍次 4 和 5。[调页对照](evidence/editions.txt) · [机器可读差异](evidence/editions.json) · [真实导出的定位结果](evidence/echigo-anchors.json) · [V3 全部 19 项测试](evidence/tests-v3.txt)

当前工具只给出谱上可读的静默证据。实际排印、现场换页时间以及个别乐器的放手方式仍需谱务和演奏者核对。V2 与 V3 的复核运行使用同一套独立反例；作者修复后复跑了它，独立复验由批次评审进行。
