# 停渡簿

一座渡口撤了站牌，还剩最后一趟船。你是北岸售票窗的经手人。从白瓷扣、渡字戳和铜铃舌中挑一件，读到第五章，再决定把它带走还是留下。母亲在簿上留下的笔迹，会在江面上再出现一次。

[阅读入口](index.html) · [一页 A4 样书](evidence/folio.pdf) · [纯文字样书](evidence/sample.txt) · [桌面](evidence/desktop.png) · [手机](evidence/mobile.png) · [读者落笔前](evidence/awaiting-choice.png) · [对读本](evidence/paired-edition.html)

## 读一卷

在项目目录运行以下命令，再访问终端显示的本地端口下的 `/index.html`。可将 8010 换成空闲端口。页面使用浏览器内置能力与本地字体，无外部依赖。

```sh
python3 -m http.server 8010 --bind 127.0.0.1
```

输入 1–40 个可见字符作为种子，选择物件并按「用这枚种子排印」。第五章后初次打开时两种去向都留白；选定一岸，第六章才排印。选择可改，前五章保留。打开「对读两种封底」，相同句子在两岸之间起笔、收拢，变化的句子分别排在岸名下。下载独立 HTML 可保存整卷与两个书签，单卷文本文件名也标出去向。收藏地址栏可以复读。未决定去向时收藏此卷，重开仍留白；历史版本中已有去向的书签直接展卷。下载文本末尾也附书签。用「打印此卷」打开浏览器的打印或保存 PDF 对话框；A4 默认边距已排定，建议关闭浏览器页眉页脚。纸本尾注记录谱本、种子、交接物与去向。

Node.js 18 或更新版本可以独立排印。网页与命令行读取同一部谱本。`--format json` 同时输出感官轨迹与回指位置，位置从 0 起计。

```sh
node cli.cjs --seed 芦花白 --motif button --act cross
node cli.cjs --seed 大雨 --motif bell --act keep --format json
node cli.cjs --bookmark 'v=1&seed=芦花白&motif=button&act=cross'
```

## 写作约束

这份交接簿追问的是，公共的东西停用以后，私人记忆还有没有地方存放。印机由一组原创中文片段组成。每一站各有可见、可听、可触的物件细节。选择一条边会写出一句从这个细节转向另一种感官的动作，后一站承接它；物件指定第一站的感官。六站共 36 条局部转移。另有独立抽选的候船人片段。

每件物有两段身世。白瓷扣可以是还穿着蓝线的旧扣，也可以是母亲叫作缺月的破扣。第一章埋下的细节在第四章换一种动作出现，最后随去向改变用途。第二章的点名手势则在第五、六章分别换成江面的形状与经手人的笔迹。每卷有两个跨章回指。分用途计算的 32 位选择器使去向只影响结尾。排印不使用时钟或语言模型。不同种子有可能得到相同正文。

四种版式曾列入设计比较。竖排册页保留纸书气息，但窄屏横向翻章会妨碍对读。电报码用紧凑的黑白列容纳书签，长句容易显得像数据。水文长卷可以沿水线导航，打印后失去尺寸优势。采用的「售票窗口和交接簿」在桌面并列封面与正文，在小屏将封面收成横签，打印时只出书页。水面、渡船和栈桥用 Canvas 线刻笔画绘制，种子决定船位和波纹。

## 参照与差距

2026-12-01 阅读了以下资料。作品没有取用其文本、代码或图像。

- Nick Montfort 在作者说明中解释了《Taroko Gorge》如何用 path 开合段落，以 site 和 cave 控制中段与段间节奏。这里也为各段分配不同的叙事职责，以六章完结和两次回指检验节制。原作不断延展的观看节奏在单页纸本上没有对应物。[作者说明与作品条目](https://directory.eliterature.org/individual-work/4878/)
- Kate Compton 的 Tracery README 示范绑定 hero 与 heroPet，使同一语法展开中提到的名字一致。这里存储的对象包含开头、复现及两个结尾，复现时改写其动作。Tracery 的任意嵌套符号与创作者编辑器超出本谱本的规模。[语法与展开示例](https://raw.githubusercontent.com/galaxykate/tracery/master/readme.md)
- ink 的《Writing with ink》以选择、重聚点和嵌套分支组织行文。此作把分支推迟到第五章，允许在同一卷直接翻看物件的两个去处。ink 可以承载更长的状态历史与多级决定，本作只保存一项终局决定。[Part 2, Weave](https://github.com/inkle/ink/blob/master/Documentation/WritingWithInk.md#part-2-weave)

## 复验与版本

```sh
node tests/core.cjs && python3 tests/cli.py
python3 tests/browser.py
```

核心与命令行无第三方依赖。浏览器复验使用 Python Playwright 和系统 Chromium（本次 156.0.8078.79），须允许本地回环端口。脚本使用临时目录；传 `--capture /tmp/verse-wheel-review` 可保存自己的截图与 PDF。以上测试与打印走查都在 Linux / Noto CJK 执行。其他系统的字形和分页可能有差异。当前浏览器管理策略禁止 file:// 导航，实际浏览器证据来自本地 HTTP。原始程序、插图与中文谱本均为本项目原创，未打包第三方字体。

| 阶段 | 目标与实际变化 | 实验或作品证据 | 剩余问题 |
|---|---|---|---|
| V0 | 先建立可复现的感官路径，使上章结尾决定下章入口 | [256 种子 × 3 起点](evidence/v0-probe.txt)；六种有向边均出现，156 条独特路径 | 此阶段只有路径，没有故事 |
| V1 | 六章原创正文、两道回指、第五章分支、重放书签、命令行、下载和打印 | [组合回归](evidence/core-v1.txt)、[浏览器实测](evidence/browser-v1.json)、[一页六章 PDF](evidence/folio.pdf)；三物两结尾均覆盖 | 统计检查能定位失配词，但不同读者对隐喻衔接的感受还待独立审读 |
| V2 | 据 V1 独立审读将初读和已决定书签分开。新卷五章止笔，选择后才可印、下载；旧卷的同一物件与去向仍逐字相同 | [实际 Chromium 流程](evidence/browser-v2.json)，关闭前保存待决定书签并重开仍无选项；显式 V1 书签恢复旧蓝线的结尾 | 同一窗口内仍需手工切换两个结果 |
| V3 | 将 ink 重聚的方法用于对读。封底按完整句对齐，分别列出两岸的动作；可存完整共读五章、分歧与重聚、双书签成独立 HTML | [桌面夹页](evidence/paired-endings.png)、[手机夹页](evidence/mobile-comparison.png)、[独立样本](evidence/paired-edition.html)、[实测](evidence/browser-v3.json)。两列分别拼接共同上下文，逐字等于各自单卷；重新解析下载件，核对六章、两书签与无外部资源 | 故事是一夜六章，两个去向只改变物件在封底的去处。实体打印机与跨浏览器字形未实测 |

V1 的独立审读由批次主控完成，记录在仓库根目录的 `_lab/batches/20261201-b7f31/reviews/P10-root.md`。V2、V3 已做作者复验并交给主控复核。

负责人为本批次 P10。项目不依赖其他批次目录。设计采用 Codex Designer 的自主创作分支方法，实际执行工具为 Node.js、Python、Chromium、Playwright 和 Poppler。阶段状态见 [project.json](project.json)。

## 本批独立验收

已验证源码版本 [`fd8e55a22a`](https://github.com/juglanshutao-sudo/codex-random/tree/fd8e55a22a6533790159f4610dc84ce26b4edc0a/verse-wheel--b7f31--p10)。独立审查记录见 [P10-accept_verse](../_lab/batches/20261201-b7f31/reviews/P10-accept_verse.md)、[P10-root](../_lab/batches/20261201-b7f31/reviews/P10-root.md)。
