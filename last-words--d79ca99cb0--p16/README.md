# Last Words

一首诗有两条读法。顺着诗行读，是作者写的新诗；从上到下取每行的末词，则能重建借用的引句。在写作桌上，左边可以改，右边的酒红色词来自原句。点击末词可以查看原句行号和词序。

在此目录运行 `python -m http.server 8016 --bind 127.0.0.1`，用现代浏览器打开 <http://127.0.0.1:8016>。页面完全在本地运行。下载目录里的 JSON 可以带到另一台设备继续写作。

1. 点 **New draft**，填标题、引句和出处。英语默认按空白切词。中文选 **I place | between units**，试填 `灯影|落在`，空一行，再填 `河|心。`。分隔符在作品中会消失；显式模式也容许一个单位含多个英文词。
2. 在每行左侧输入正文，按 Enter 跳到下一行。点击末词或聚焦正文，旁边的 **Line** 面板显示它对应的引句行号和词序。手机上的面板位于正文和引句下方，点末词直接定位。
3. 勾选 **Start a stanza here** 分节。**Swap openings** 把当前正文与相邻正文对调，保留对应位置的末词和分节。**Final punctuation** 可将新诗句末的“。”换成“！”，原句里的“。”仍在。**Space before end word** 单独控制正文与末词之间的空格。
4. **Reading proof** 同屏显示两首诗。**Download both readings** 导出 UTF-8 文本，**Print / PDF** 调用浏览器打印。**Save file** 保存可编辑 JSON，**Open file** 重开。当前来源的浏览器存储每次编辑时更新；禁用存储、切换浏览器或改端口时，请用 JSON 文件恢复。页面侦测到另一个标签已写入后，会提示另存文件。
5. **Edit source** 允许改引句。旧正文按行号保留；缩短引句会删去新版本的多余行。**Restore previous draft** 可以换回上一个完整版本。新建、改引句和打开文件均保留最近一次替换前的版本。

## 作品

- [After the last ferry · PDF](examples/after-the-last-ferry.pdf) · [可编辑母稿](examples/after-the-last-ferry.lastwords.json)
- [雨中过桥 · PDF](examples/crossing.pdf) · [母稿](examples/crossing.lastwords.json) · [双读文本](examples/crossing.txt)

两首新诗和两段引句都是为本项目原创的示例。没有收录参考作品的诗句或图像。可自由使用和修改这些示例诗稿（CC0 1.0）。工具使用系统字体，无字体或图片下载。

## 结构、约定与验收

`core.js` 在 JavaScript 字符串上记录引句的行号、词序和起止位置。逐一验证锁定的原文单位，使用原间隔重排为第二读法。段落、句末标点和间隔是表层诗稿的独立字段。Windows 换行规范化为 LF。分词保留组合字符，显式边界切开 Unicode 字素簇、纯标点词、空分隔单位或超过 160 个单位时，给出具体错误。建议使用支持 Intl.Segmenter 的现代浏览器。界面文字为英语，此处提供中文操作说明。

`node checks/spike.cjs` 重跑 V0。安装 Python Playwright、Chromium 和 pdftotext 后运行 `python checks/browser.py /tmp/last-words-check`；脚本启动仅监听回环地址的临时静态服务器，生成测试作品与截图。

[来源、真实写作任务与四个方向](DESIGN.md) · [轮次与实测记录](ROUNDS.md)

编辑引句时，“Matching end words in order” 会在新旧引句中找出尽可能长、次序一致的相同末词段列，优先采用前面的可配对词。保留的末词带着原开头、间隔及分节一起移动。对话框预览新增数和无法保留的原诗行。可切换 “Existing line numbers” 按原行位换词；“Restore previous draft” 可完整找回上一次的稿件。重复相同末词的主观对应由诗人判断。

## 重复的末词如何择行

《The porch light》的初稿以 `rain on rain` 为引句。改成 `rain on tin` 时，两处旧的 rain 都能给第一行提供句首。打开[初稿](examples/eaves-before.lastwords.json)，点 **Edit source**，改好引句，再选 **Place individual openings → Arrange openings…**。点新序列的第一行，在 **Take the opening from** 里选旧第三行，就能让“我带着雨的气味回家”成为开头。再把旧第一行放到新第三行，预览会显示它如何读到新的 tin。还可以继续在正文中改写这一行。

每个旧句首最多使用一次。选择已被占用的旧句首，会交换两个新位置的分配。选择 **Leave this opening unwritten** 会释放原来的句首。词相同时原行自定标点随之迁移；跨词重配时使用新词本身的标点与间隔。**Keep placements** 保留这次试排，外层 **Apply changes** 才改动诗稿。再次更改引句或分词方式会从自动匹配重新开始。

[修订后母稿](examples/eaves-after.lastwords.json) · [修订后印本](examples/eaves-after.pdf) · [两种读法](examples/eaves-after.txt)。这首诗和引句同样为项目原创，采用 CC0 1.0。

## 独立验收与本批展示

[已审源码、发现与复验](REVIEW.md) · [批次交付记录](../_lab/batches/20261202-d79ca99cb0/DELIVERY.md) · [作品展览](../_lab/batches/20261202-d79ca99cb0/index.html)
