# 研发记录

## V0 · 2026-12-02 · 能否独立读到真实标记

先固定三项手算预期，再编写生成器。用手写 HTML 的原生 ol/li 及两条 @counter-style 排印负数、表内与表外值。Chromium 156.0.8078.79 + Playwright 注入自包含文档并打印，Poppler 抽取后分别得到 `[(010)]`、`[A]`、`[00010]`。已打开渲染图核对。原生打印可作为算法之外的观察通道。此时尚无通用生成或批量比较。

[预定协议](evidence/v0-protocol.txt) · [手写输入](evidence/v0.html) · [原始 PDF](evidence/v0.pdf) · [提取文本](evidence/v0.txt) · [打印预览](evidence/v0-preview.png)

复算：`python3 tests/print_pdf.py evidence/v0.html v0.pdf`，再运行 `pdftotext -layout v0.pdf -`。

## V1 · 2026-12-02 · 给排版交接可直接使用的 CLI

增加六种字符串算法、范围、码位清单、回退轨迹、JSON/TSV 与 CSS 导出。真实输入来自 MDN 的字母表边界；原创图版与会计式负号数据覆盖出版工作流。Node 24.22.3 上 7 个算法测试、Python 3.12 上 4 个 CLI 测试通过，包含坏文件、越界、循环、组合符和故意过长的重复计数。

默认样张 30/30 个无障碍树 ListMarker 逐字符串相同，Poppler 抽取并打开 A4 单页渲染，六组打印内容均可见；互回退样例 6/6，MDN 边界 5/5。附加 thin-space 挑战 0/10，差异均为尾随 U+2009 在该观察通道呈现为 U+0020，未将差异清洗后计为通过。原生无障碍名称与 PDF 文本抽取有各自的空白处理，均不能证明任意文字的视觉等价。当前尚无跨引擎与像素参考比较。

[30 项原始对照](evidence/v1/chromium.txt) · [循环例](evidence/cycle.txt) · [组合字符与薄空格反例](evidence/grapheme.txt) · [MDN 边界](evidence/circled-browser.txt) · [实印抽取](evidence/v1/printed.txt) · [实印预览](evidence/v1/specimen.png)

## V2 · 2026-12-03 · 让不同原值的完全重复可在纸面定位

独立复跑评审例，V1 的四个 marker 相同，老 PDF 标题是 about:blank。新增 `--audit` 按原始完整标记分组，另计相同编号的多次请求；打印工具把组号标在原生 marker 后的正文内，并用文档标题设置 PDF 元数据。样例 1,5,5,9 得到 E1 的三个原值，值 5 出现在第二、三行。以 Chromium 打印时 4/4 原生标记与 CLI 全字符相同。重开 PDF，标题为 Counter specimen — press.json — cs-station，一张 A4。打开栅格图可定位四行的 E1 及两次请求标签。此轮只能报告严格相等的字符串。

[独立评审与复现描述](reviews/product/V1.md) · [V1 冻结原印版](evidence/v1/specimen.pdf) · [V2 校对数据](evidence/v2/stations.json) · [Chromium 结果](evidence/v2/browser.txt) · [实印抽取](evidence/v2/printed.txt) · [实印小样](evidence/v2/stations.png)

## V3 · 2026-12-03 · 找出来源码位不同的规范等价记号

参照 Unicode UAX #15 的 NFC 定义，对完全不同的原始字符串按规范等价分组。新增组合音标、希腊与拉丁字母、兼容字符反例。成品中 E1 关联编号 1、3；N1 同时关联两种原始拼写，各自列出全部码位。5,5 单独运行两种歧义组都为空，仅标重复请求。逐行输出及 CSS 沿用原始序列。以[Unicode 规范](https://www.unicode.org/reports/tr15/#Norm_Forms)核对。

9 个 Node 测试、5 个 Python CLI 测试通过。再次运行默认与 accent 样式，Chromium 156 原生标记分别 30/30、8/8 相同。两份 PDF 重开均为一张 A4，标题含样式族名；从 PDF 重新栅格化并目检。默认印版在左下角提示 E1 的两个原值，accent 印版显示 E1、N1 及两种拼写的码位。字形相似、跨引擎和空间间距仍需独立判断。原 V1 薄空格反例仍保留。

[默认印版](evidence/specimen.pdf) · [默认复算](evidence/chromium.txt) · [重绘](evidence/specimen.png) · [accent 印版](evidence/v3/accents.pdf) · [原生标记](evidence/v3/accent-browser.txt) · [文字抽取](evidence/v3/accents.txt) · [重绘](evidence/v3/accents.png)
