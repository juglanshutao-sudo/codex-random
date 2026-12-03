# 列表编号校样

清样第 5 张图版超出了圈号表，会印成什么？若原来的右括号和尾随空格消失，图版目录就很难对齐。本工具让排版者在交付 CSS 前，一次看清每个整数生成的完整标记、空白码位和回退过程。

在本目录运行（Node.js 20+，无需安装 npm 包；实测 24.22.3）：

```sh
node counter.mjs examples/press.json cs-plate -2,0..5
```

[查看真实 Chromium 排出的单页校样 PDF](evidence/specimen.pdf) · [查看同一次运行的逐项比较](evidence/chromium.txt) · [查看 CLI 输出](evidence/press.tsv)

上述样例取第 1–4 张图版为圈号。第 5 张回退到四位页码，结果是 `"〔0005〕 "`。方括号形标点与最后的 U+0020 来自图版样式；四个数字来自页码样式。编号 −2 输出 `"〔(02)〕 "`，两侧圆括号占用两个补位位置。引号标示字符串边界。

## 哪些编号在成品上会相撞？

在候选编号中运行一次校对：

```sh
node counter.mjs examples/press.json cs-station 1,5,5,9 --audit
```

报告开头的 `collisions` 给出 **E1 → 1、5、9**。这三个不同原值都形成完整的 `"N · "`。重复请求的 5 另列于 `repeatedRequests`，位置为第 2、3 行；单独输入 `5,5` 时碰撞表为空。原始行、顺序、码位及轨迹保存在 `rows`。打印版在涉及的行旁标 E1，在组后列出原值。[四行打印样张](evidence/v2/stations.pdf)

```sh
node counter.mjs examples/accents.json cs-accent 1,2,3,2,4..7 --audit
python3 tests/browser_check.py --pdf accents.pdf examples/accents.json cs-accent 1,2,3,2,4..7
```

第二组样例中，编号 1、3 的开头是 U+00E9，编号 2 的开头是 U+0065 U+0301。三者规范化为相同 NFC 字符串，`canonicalGroups` 将两种原始序列列于 N1；原标记、后缀、码位和 CSS 导出均保留。拉丁 A 和希腊 Α、圈号 ① 和数字 1 在此样例中各自独立。字体造成的外观近似仍需看排版。每份报告仅覆盖选定样式与编号，E/N 组号在各样式中从 1 开始。[带码位的打印样张](evidence/v3/accents.pdf) · [逐项数据](evidence/v3/accents.json) · [Unicode NFC 定义](https://www.unicode.org/reports/tr15/#Norm_Forms)

## 输入与导出

UTF-8 JSON 的顶层是名称到样式描述的对象。自定义名以 `cs-` 及一个小写字母开头，其后可用至多 47 个小写字母、数字或连字符。内置回退为 `decimal`。编号可组合逗号与闭区间，支持降序和重复项。JSON 的重复键由解析器取最后一项。

| 系统 | 必填数据与行为 |
|---|---|
| numeric | `symbols` 至少两个，首项表示零，按位进制 |
| alphabetic | `symbols` 至少两个，按无零进位，两个字母得到 A、B、AA、AB |
| cyclic | 循环用符号。编号 1 取首项，0 取末项 |
| symbolic | 每绕一圈多重复一次同一符号，适用于脚注 |
| fixed | 可设整数 `start`（默认 1）；每个符号仅占一个值 |
| additive | `additiveSymbols` 为严格降序的非负权重和符号对，贪心分解；剩余非零则回退 |

共用字段有 `prefix`、`suffix`、`negative`（一或两个字符串）、`pad`（目标字素簇数和补位符号）、`range`（`"auto"` 或闭区间数组；端点 `null` 表示无界）及 `fallback`。自动范围按系统决定。固定与循环系统直接使用带符号整数。其余系统在范围允许负数时先取绝对值，再处理负号。一个字素簇可以含多个 Unicode 码位。工具保留原始组合顺序，码位栏涵盖首尾标点和空格。实际字形依字体、整形和书写方向而定。

```sh
node counter.mjs examples/press.json cs-note 1..10 --json > notes.json
node counter.mjs examples/press.json cs-plate 1 --css > counters.css
node counter.mjs examples/circled-alpha.json cs-circled-alpha 24..28
node counter.mjs examples/edges.json cs-outer 1..6
```

CSS 导出整族，每个字符写为 CSS 转义，粘贴后可用 `ol { list-style-type: cs-plate }`。JSON 中 `representation` 对应计数表示，`marker` 还加上所选样式的前后缀。轨迹会指明范围外、无法表示、循环、未定义样式或超长。起始样式名拼错会给出错误。命令能输出 TSV、JSON、CSS；出错写 stderr，退出码 2。

## 真实需求与对照

* **需求直接来源**：2019-12-06，网页作者 benface 在 CSSWG 报告无法确定列表与正文之间的间距来源。随后的讨论定位到后缀空格，2024 年的讨论又涉及自定义样式与浏览器画出的标记。这里能查清输入样式的空格及其来源。作者是否愿在排版交接中采用 CLI 是待验证假设。[CSSWG #4571](https://github.com/w3c/csswg-drafts/issues/4571)
* **W3C CSS Counter Styles Level 3**（2021-07-27 快照）给出生成顺序、回退仍保留原样式前后缀、贪心分解及字素补位。本工具实现六种字符串系统；完整规范还含继承、图像、语音和多种复杂内置样式。[章节 2–3](https://www.w3.org/TR/2021/CR-css-counter-styles-3-20210727/)
* **MDN** 的公开示例将 26 个带圈拉丁字母用于 fixed 样式，并从第 25 项起展示边界。这里按 Unicode 连续码位重建同一组输入，第 27 项实测回退十进制并保留空格。MDN 可直接运行 CSS，本工具从结构化描述生成 CSS 并解释回退。[MDN 实例](https://developer.mozilla.org/en-US/docs/Web/CSS/Reference/At-rules/@counter-style#examples) · [本地复算](evidence/circled.tsv)
* **WPT** 的 fallback 参考测试用了互相指向的有限表，首层或次层均可能成功，只有实际访问重复节点才兜底。pad 测试也使用基字母加组合符。这里采用同一类反例，另写较小数据，并以浏览器的 ListMarker 逐项核对。WPT 还能对截图做像素级比较，覆盖范围更广。[fallback 源码](https://raw.githubusercontent.com/web-platform-tests/wpt/master/css/css-counter-styles/counter-style-at-rule/descriptor-fallback.html) · [pad 源码](https://raw.githubusercontent.com/web-platform-tests/wpt/master/css/css-counter-styles/counter-style-at-rule/descriptor-pad.html)

以上资料于 2026-12-02 查阅。实现、印刷样张与脚本为本项目编写，MIT 许可见 [LICENSE](LICENSE)。带圈字母的事实数据依 Unicode 顺序生成。外部参考链接仍按其原许可使用。

## 验证、预算及边界

```sh
node tests/engine.test.mjs
python3 tests/cli_check.py
```

另有原生 marker 核对，需要 Python 3、Python Playwright 和 PATH 中的 Chromium；导出后可用 Poppler 查看打印文本或转图。在已安装这些工具的环境中运行：

```sh
python3 tests/browser_check.py --pdf specimen.pdf
python3 tests/browser_check.py examples/edges.json cs-outer 1..6
python3 tests/browser_check.py -- examples/edges.json cs-grapheme -3..6
```

末条是有意保留的测量反例，当前 Chromium 的无障碍名称把 U+2009 报成 U+0020，十条均报告差异并退出 1。这个结果不能判断视觉布局中的空格宽度。默认校样的 30 项、互相回退的 6 项、MDN 边界的 5 项逐码位吻合。PDF 查看与文本抽取已做，未做跨浏览器或实物印刷实验。每轮原始结果见 [研发记录](RUNS.md)。

最大输入 128 KiB、64 个样式、每表 64 个符号、32 个区间、每字符串 32 个 Unicode 标量，一批 256 个 32 位带符号整数。输出表示超过 512 个码位时记录原因并走回退。预算作用于表示本体，两端标点另计。每个浏览器可选不同长度限制。只接受这里定义的 JSON 字段与字符串符号；CSS 文件解析、级联、extends、语言内置算法和读屏播报在范围以外。控制字符、孤立代理项会被拒绝。结果中的码位标识文本字符，连字、组合音标和字体回退都可能改变页面上实际看见的字形数。

[独立初审、终审及受审提交](reviews/README.md)
