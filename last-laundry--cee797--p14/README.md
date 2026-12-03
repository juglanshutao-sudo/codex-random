# 最后一筐床单

今晚过后，这间洗衣房就关了。最后一筐床单要在天亮前发还。

**[读八页印刷本](edition/last-laundry.pdf)** · **[打开网页读本](edition/reader.html)** · **[取纯文本朗读本](edition/reading.txt)**

印在四张 A5 纸上，选择原始尺寸、纵向、双面长边翻转。第 1 张为题页与诗目。后三张可单独传阅，正面各有一首完整的诗，翻过去才见两个人怎样把同一句话说给对方。使用手机时，网页末尾的「翻看背页」可以直接点开。

## 两人排练

先各读一遍正诗，再任选甲或乙。三张谱每张只排一首，两人可各印一份，全诗中途无需翻页。每行边上都有行号与声部，角色随诗更换，两人也轮流承担叙述。手机打开同一份谱后可分别选甲、乙，跟着侧线念自己的行，对方的上一句仍可用作接话的提示。

[打开双人排练本](edition/rehearsal.html) · [打印三页双人谱](edition/rehearsal.pdf)

## 文本与形式

《围裙袋》《鱼尾》《铁眼》都从八个独立的原句生长为四节十六行。句序为 ABCD / BEDF / EGFH / GCHA。全行连同标点原样复现。三首共用「这头你拿着。」。背页各印两组相邻的原行和一则双声朗读提示。

<details>
<summary>读后三首 · 换手的地方</summary>

《围裙袋》从师傅把徒弟的手引到布边，写到徒弟系上围裙。《鱼尾》中，女儿先把布角铺到母亲膝上，母亲沿着鱼尾把布推回去，认出了女儿用左手打的结。《铁眼》中，同一声招呼先落在整绳的一头，后落在带木夹的半截绳上。

</details>

诗文、人物和场景、句路、晾衣图是本项目原创。形式参考三份公开文学教学资料，原文及范诗均未收入诗册。诗文采用中文自由韵。

- 美国诗人学会说明相邻四行节如何交接偶数行，并讨论复句随语境转义。[Pantoum](https://poets.org/glossary/pantoum)
- 纽约市立大学 City Tech 课程列出十六行八原句及 GCHA 收束方式。[How to Write a Pantoum](https://openlab.citytech.cuny.edu/sears-eng-1141-course-readings-and-materials/2021/02/22/poetic-form-pantoum/)
- 哈佛诗歌网站并列介绍 pantoum 的相邻节承接和 villanelle 的叠句，可据此区分两种句式。[Key to Poetic Forms](https://poetry.harvard.edu/key-to-poetic-forms)

三页实取状态保存在 [来源核对](evidence/source-check.json)。PDF 嵌入 Noto Serif CJK SC、Noto Sans CJK SC 的所用字形。字体遵循 [SIL Open Font License 1.1](edition/font-license.txt)。网页使用阅读设备的中文字体。阅读已生成的 PDF 无需安装字体。

## 重排与复验

在项目目录执行以下命令。第一行重建诗册、网页、纯文本与双人谱，第二行从两份 PDF 回读诗句，检查字形、页序、分声部及反例。

```sh
python build.py
python verify.py
```

构建环境使用 Python 3.12、fontTools、PyMuPDF、Pillow 和 Poppler（pdftotext、pdffonts、pdftoppm）。Noto CJK 的 Serif 和 Sans Regular TTC 默认为 Debian 的 /usr/share/fonts/opentype/noto 目录，可用 NOTO_CJK_DIR 更换安装位置。原诗与背页原稿在 [poems.json](poems.json)。

网页可直接打开，也可在项目根运行 `python -m http.server 8000`，访问 `http://localhost:8000/edition/reader.html`。有 Pandoc、Playwright 与 /usr/bin/chromium 时，`python reader_check.py` 会用临时本机 HTTP 端口重新检查三个视口，从首页进入正诗，核对键盘翻页、四行分节、分谱的甲乙标记和打印入口。

[八页印张缩览](evidence/print-contact.jpg) · [未加评语的图像](evidence/blind/) · [排印实测值](evidence/edition-check.json) · [分谱实测值](evidence/rehearsal-check.json) · [独审意见修订对照](evidence/v2/editorial-check.json) · [视口实测值](evidence/reader-check.json) · [编辑与版本记录](iterations.md)
