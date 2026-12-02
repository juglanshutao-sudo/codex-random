# 研发记录

## V0 · 2026-12-02 · 能否独立读到真实标记

先固定三项手算预期，再编写生成器。用手写 HTML 的原生 ol/li 及两条 @counter-style 排印负数、表内与表外值。Chromium 156.0.8078.79 + Playwright 注入自包含文档并打印，Poppler 抽取后分别得到 `[(010)]`、`[A]`、`[00010]`。已打开渲染图核对。原生打印可作为算法之外的观察通道。此时尚无通用生成或批量比较。

[预定协议](evidence/v0-protocol.txt) · [手写输入](evidence/v0.html) · [原始 PDF](evidence/v0.pdf) · [提取文本](evidence/v0.txt) · [打印预览](evidence/v0-preview.png)

复算：`python3 tests/print_pdf.py evidence/v0.html v0.pdf`，再运行 `pdftotext -layout v0.pdf -`。

## V1 · 2026-12-02 · 给排版交接可直接使用的 CLI

增加六种字符串算法、范围、码位清单、回退轨迹、JSON/TSV 与 CSS 导出。真实输入来自 MDN 的字母表边界；原创图版与会计式负号数据覆盖出版工作流。Node 24.22.3 上 7 个算法测试、Python 3.12 上 4 个 CLI 测试通过，包含坏文件、越界、循环、组合符和故意过长的重复计数。

默认样张 30/30 个无障碍树 ListMarker 逐字符串相同，Poppler 抽取并打开 A4 单页渲染，六组打印内容均可见；互回退样例 6/6，MDN 边界 5/5。附加 thin-space 挑战 0/10，差异均为尾随 U+2009 在该观察通道呈现为 U+0020，未将差异清洗后计为通过。原生无障碍名称与 PDF 文本抽取有各自的空白处理，均不能证明任意文字的视觉等价。当前尚无跨引擎与像素参考比较。

[30 项原始对照](evidence/chromium.txt) · [循环例](evidence/cycle.txt) · [组合字符与薄空格反例](evidence/grapheme.txt) · [MDN 边界](evidence/circled-browser.txt) · [实印抽取](evidence/printed.txt) · [实印预览](evidence/specimen.png)
