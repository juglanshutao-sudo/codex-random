# 台词抽页室 · Rehearsal Sides

场记选一个角色和当天排练的场号，即可把本地 Fountain 剧本抽成演员用的排练单。每一段保留入戏前最后一行对手对白、自己的完整对白和括注。合说的两人印在同一行，源行号让演员能和场记对稿。

[打开两页 A4 演示 PDF](demo/sides.pdf) · [打开离线 HTML](demo/sides.html) · [原始剧本](examples/last-ferry.fountain) · [逐行索引](demo/index.json)

## 用自己的稿件

需要 Python 3.9 或更高版本和 UTF-8 文本。程序只用标准库。下载项目后，在本目录运行以下命令。先看场号、角色名和诊断，再选择角色导出到新目录。

```sh
python3 sides.py inspect examples/last-ferry.fountain
python3 sides.py export examples/last-ferry.fountain --role Lin --scenes 12,12A --out my-sides
```

打开 `my-sides/sides.html` 即可阅读。在浏览器按 Ctrl+P 或 ⌘P，选择 A4 和默认缩放，关闭浏览器页眉页脚。要发给演员，可保存为 PDF。交付的 HTML 是独立文件。CLI 输出中的解析告警写到标准错误，供场记在发稿前检查。每次导出使用一个新目录，防止覆盖已发的版本。

省略 `--scenes` 时，导出该角色有台词的所有场次。逗号分隔的场号按原稿顺序排列；没有显式场号时使用从 1 开始的场景序号。未识别角色、未知场号、重复场号、所选场次没有该角色台词、坏编码和已有的输出目录都会以状态 2 退出。

## 拿演示对一次词

| 场 | 演员如何起句 | 对稿 |
|---|---|---|
| 12，候船厅 | DISPATCHER 问用哪只钟，Lin 按括注倾听后回答。下一次听到 “Then give me a minute.” 再接话。 | 两次提示在 L11、L18。自己的正文在 L14–15、L21。L10 属于对方同一段里更早的对白。 |
| 12A，机舱 | Lin 以画外音独白起场。随后等 PORTER 问 “This one?”，两人一起说 “On three.”。 | 独白在 L29–30。提示是 L34。自己的 L37 和对手的 L40 在同一发言组。 |
| 17，东码头 | Lin 没有台词。 | HTML、PDF 和演员索引均跳过这一场。 |

页脚有源文件字节 SHA-256 的前八位。JSON 索引保留完整指纹、场标题行、角色声明行以及每一行实际显示的文字和原始行号。排练单里的 L 范围指正文，范围不含说话人声明。换版后可用 `shasum -a 256 draft.fountain` 或 `sha256sum draft.fountain` 核对。

## 语法和提示策略

- 识别 INT、EXT、EST、INT./EXT、INT/EXT、I/E 和以单点紧接字母或数字起首的强制场标题。支持末尾的 `#12A#` 场号。场标题后需空一行，首个标题前的封面和前言跳过。
- 单词全大写且紧跟对白的段落按 Fountain 角色解析。多词全大写短语既可能是角色，也可能是动作。本实现记录行号、跳过整个歧义段，提示场记用 `@FIRST MATE` 或 `!THE LIGHT GOES OUT` 消歧。单词动作也可能符合角色语法，请作者用 `!` 明示。混合大小写或中文角色可用 `@Lin`、`@阿宁`。
- 角色名比较忽略大小写和重复空格，末尾一个或多个半角括号扩展不参与身份匹配。显示保留 V.O.、O.S.、on radio 等原扩展。单独一行的半角括注在目标对白中完整保留。
- 只有紧邻的前一发言组可以提供提示。每位对手只取最后一行非括注对白。前一组若已印出自己的对白则不重复提示。场景、动作、转场等中断提示。此处的“一行”按作者换行计，一行可包含几句话。
- 第二角色名末尾的 `^` 与相邻的未配对角色组成双声部。输出按原左右顺序排列，窄屏按同一合说标题上下排。合说组用作提示时保留双方各一行。孤立 `^` 会告警并按单人块处理。
- 可见对白保留原来的字符和行内空白，括注与角色声明分开呈现。`[[…]]` 和 `/*…*/` 在识别对白前移除。未闭合时从标记起隐去剩余稿件并告警。空白行（含只剩备注的行）分段。
- 动作、居中、转场、章节、概要、歌词和分页符不作为对白。强调标记按正文原样显示。带双空格的空白对白行、嵌套或转义备注、多行括注排版、无空行分段、跨页 MORE/CONT’D、FDX/PDF 输入及角色别名合并不在本版支持范围。歌唱或特殊排版段落请先人工核对。

## 复验

```sh
python3 -m unittest discover -s tests -v
python3 sides.py inspect examples/ambiguities.fountain
```

标准库回归覆盖八组场景，包括逐行真值、角色位于合说左右两侧、承接两路提示、跨动作与跨场隔离、备注抑制、异常输入、转义、输出重复生成和覆盖保护。[实测日志](evidence/test-run.txt) · [歧义探查原始输出](evidence/risk-probe.txt)

演示使用 Chromium 156 在 Linux 上实际渲染。生成同款 PDF 和桌面、窄屏图可运行 `python3 evidence/render_demo.py`，额外需要 Playwright 1.62 和 Chromium。普通导出、打开现有 PDF 无须这两项依赖。[双页渲染图](evidence/printed.png) · [实际印出文本](evidence/printed.txt) · [桌面](evidence/desktop.png) · [窄屏](evidence/phone.png)

## 设计依据与进展

需求、参照、选择原因和局限见[立项记录](research.md)。源码分为 `sides.py`（读取、解析、抽取和写出）与 `sheet.py`（屏幕和打印模板）。样稿为项目原创。负责人为 P11，批次 20261202-18dc73。[阶段记录](stages.md)
