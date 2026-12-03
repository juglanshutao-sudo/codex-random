# 冰川只借六个词

一首给单人阅读、也可分角色朗读的交互诗。冰川在退，灶间、羊圈、渡口和学堂都在等水。你有三次机会，决定六个词中哪些随河流走，哪些继续留在冰里。

## 开始读

进入本目录运行 `python -m http.server 8014 --bind 127.0.0.1`，用现代浏览器打开 [本地诗页](http://127.0.0.1:8014/)。页面只使用本地静态文件。也可直接打开 `index.html`，部分浏览器对本地文件的进度保存有限制。

1. 第一节在行末试选「碗」，读完六行后在节末点“确认递词”。也可直接使用节末的两个词。到第二节，河流在寡婆的灶间说话。第三节递「铃」，第五节递「姓」。
2. 到尾声选“逐行对照”，第一笔会改成「槽」。勾选“只读变化的行”，看羊倌得水、寡婆收起碗。三个选择均可改，可按词筛选。
3. 回到尾声，“从头演读”每次给一行和一个角色。两人朗读可打开“双人分角谱”，各持一份；候读时看对方的收词，遇到“接”字开口，最后三行同读。Tab / Enter 可操作按钮。下载为 UTF-8 文本；打印版按节保留角色。浏览器会记住最近一次读到的节和选择。阅读中改动较早的决定会从该处重新经过后续选择。

这条示例的完整文字见 [水路 000](evidence/v3/readings/000.txt)，只改第一笔见 [水路 100](evidence/v3/readings/100.txt)。[八条水路](evidence/v3/readings/)各 39 行。编号从左到右分别指取水、认路、纪念，0 为每对中前词，1 为后词。

## 形式与参照

|参照|落到作品里的判断|尚可深化的差距|
|---|---|---|
|[Academy of American Poets · Sestina](https://poets.org/glossary/sestina)|依次轮转六个行尾，三行尾声采用 E/C/A 行尾，B/D/F 分别嵌入行内。读者可以在不同人的朗读声里辨认同一词。|形式可以逐行验证，跨节的回声能否听出来要靠真实阅读。|
|[Flexing the Form](https://poets.org/text/flexing-form-contemporary-innovation-sestina)|文章讨论第四节改变叙事利害的作品。将跨河安排在第四节，让一条路开通时另一些人仍留在岸上。|六字的具体度高，反复出现的器物需要在后节继续变义。|
|[inkle · Writing with ink](https://github.com/inkle/ink/blob/master/Documentation/WritingWithInk.md)|参考选择汇流以及用旧决定改变后续句子的写法，在固定六节中沿用三个决定。对照时相同诗行只印一次。|条件结构无法自行保证留在冰里的词仍有足够的故事。|

读者价值取自六节诗的回声与分支小说的延迟后果。三项资料于 2026-12-03 核读；独立评审者已从两条路线辨认出取水、过河、纪念的差别；尚未组织面向普通读者的读书会。正文、尾声、木刻风山谷图及其生成程序均为本项目原创。界面方向及四项对照见 [设计笔记](DESIGN.md)。本批 Codex Designer 的设计方法、Wish 工具说明及 Playwright 验证方法用于布局选择与实测。运行不依赖 ink、外部字体或生成服务。插画已随书附上，修改原稿时才需要 Python Pillow。

## 验证

在本目录执行：

```sh
node evidence/v0/probe.cjs
node tests/poems.cjs
python tests/browser.py
```

Node 测试覆盖八条路的 39 行、六节词序、三组尾声中词/终词、12 对单笔改写的逐节影响及非法输入。加 `--readings` 可重写八份文本样本。浏览器测试需要 Python Playwright、系统 Chromium 和 Poppler 的 pdftotext，可设置 `CHROMIUM` 指定位置；它自行开启临时回环端口。加 `--evidence 输出目录` 可保存截图与结果。

[章节与运行记录](STAGES.md) · [浏览器原始结果](evidence/v3/browser.json) · [格律原始结果](evidence/v3/poems.txt) · [桌面](evidence/v3/desktop.png) · [手机](evidence/v3/mobile.png) · [逐行对照](evidence/v3/comparison.png)

[示例排演谱 PDF](evidence/v3/dual-score-000.pdf) 共四页，前两页给冰川，后两页给河流。两份谱共享行号。第 8 行，河流听上一个“灯”字后，接读灶间的“碗”。

### 冻结版本

最终源码在项目根目录。V1 的四份页面源文件及测试副本保存在 `evidence/v1/source/`，V2 的改动文件保存在 `evidence/v2/source/`，插画及 V1/V2 的八份文本共用。可在项目复制件中先覆盖 V1 副本，再按需叠加 V2 副本，最后对相应阶段运行 `sha256sum -c evidence/v1/SHA256SUMS` 或 `sha256sum -c evidence/v2/SHA256SUMS`。最终版直接运行 `sha256sum -c evidence/v3/SHA256SUMS`。

## 发布与独立复验

[独立审查与修正记录](reviews/independent.md) · [可直接查看的成果](evidence/v3/dual-score-000.pdf) · [三项参照及选题依据](../_lab/batches/20261202-2ead8e54c8/briefs/P14.json)

PDF 使用系统 Noto CJK 字形子集，字体采用 SIL Open Font License 1.1，允许嵌入文档。[Noto CJK](https://github.com/notofonts/noto-cjk)

本项目的最终源码、数据和实测记录与提交 `c132e2481504` 对应。各阶段清单保留当时版本的指纹，发布后的归档文件可用[整包校验](../_lab/batches/20261202-2ead8e54c8/verification/)核对。
