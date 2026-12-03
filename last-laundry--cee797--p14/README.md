# 最后一筐床单

停业前夜，一间洗衣房还欠客人一筐床单。二十一时，徒弟系上师傅的围裙。零时十分，一对白发母女弯下腰去认一条鱼。清晨，晾衣绳被剪成两截。

**[读八页印刷本](edition/last-laundry.pdf)** · **[打开网页读本](edition/reader.html)** · **[取纯文本朗读本](edition/reading.txt)**

印在四张 A5 纸上，选择原始尺寸、纵向、双面长边翻转。第 1 张为题页与诗目。后三张可单独传阅，正面各有一首完整的诗，翻过去才见两个人怎样把同一句话说给对方。使用手机时，网页末尾的「翻看背页」可以直接点开。两人朗读可将每首第三行和第十四行分给两位读者，其余行照原次序读。

## 文本与形式

《围裙袋》《鱼尾》《铁眼》都从八个独立的原句生长为四节十六行。句序为 ABCD / BEDF / EGFH / GCHA。全行连同标点原样复现。三首共用「这头你拿着。」。在第二首中，女儿先把布角铺到母亲膝上，请她辨认。等母亲沿着鱼尾把布推回去，这句话便到了母亲口中，她认出了女儿用左手打的结。其余两首的背页也各印两组彼此相邻的原行和一则双声朗读提示。

诗文、人物和场景、句路、晾衣图是本项目原创。形式参考三份公开文学教学资料，原文及范诗均未收入诗册。诗文采用中文自由韵。

- 美国诗人学会说明相邻四行节如何交接偶数行，并讨论复句随语境转义。[Pantoum](https://poets.org/glossary/pantoum)
- 纽约市立大学 City Tech 课程列出十六行八原句及 GCHA 收束方式。[How to Write a Pantoum](https://openlab.citytech.cuny.edu/sears-eng-1141-course-readings-and-materials/2021/02/22/poetic-form-pantoum/)
- 哈佛诗歌网站并列介绍 pantoum 的相邻节承接和 villanelle 的叠句，可据此区分两种句式。[Key to Poetic Forms](https://poetry.harvard.edu/key-to-poetic-forms)

三页实取状态保存在 [来源核对](evidence/source-check.json)。PDF 嵌入 Noto Serif CJK SC、Noto Sans CJK SC 的所用字形。字体遵循 [SIL Open Font License 1.1](edition/font-license.txt)。网页使用阅读设备的中文字体。阅读已生成的 PDF 无需安装字体。

## 重排与复验

在项目目录执行以下命令。第一行重建三份读本，第二行从 PDF 回读诗句并检查字形、页序及反例。

```sh
python build.py
python verify.py
```

构建环境使用 Python 3.12、fontTools、PyMuPDF、Pillow 和 Poppler（pdftotext、pdffonts、pdftoppm）。Noto CJK 的 Serif 和 Sans Regular TTC 默认为 Debian 的 /usr/share/fonts/opentype/noto 目录，可用 NOTO_CJK_DIR 更换安装位置。原诗与背页原稿在 [poems.json](poems.json)。

网页可直接打开，也可在项目根运行 `python -m http.server 8000`，访问 `http://localhost:8000/edition/reader.html`。有 Playwright 与 /usr/bin/chromium 时，`python reader_check.py` 会用临时本机 HTTP 端口重新检查三个视口、键盘翻页、四行分节和隐去背页的初始状态。

[八页印张缩览](evidence/print-contact.jpg) · [未加评语的图像](evidence/blind/) · [排印实测值](evidence/edition-check.json) · [视口实测值](evidence/reader-check.json) · [编辑与版本记录](iterations.md)
