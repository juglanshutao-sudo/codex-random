# 船台留声 · Slipway Verses

一本可以按页码递给下一位读者的中文翻条诗册。船台关停前的最后一个夜班，四张原诗分别记下扳手的浅印、停住的秤针、拿饭盒敲出的婚鼓和准备寄出的照片。每首依次写时间、地点、劳动、声音、遗留物、告别。读者独立翻动六行，留下一个六位选本页码。

![网页中的空船台版画和六行翻条](evidence/v3/desktop.jpg)

## 开始翻读

在本目录运行以下命令，打开 <http://127.0.0.1:8000/>。网页、木刻和纸本都在目录内，阅读时无需联网或安装前端包。

```sh
python -m http.server 8000 --bind 127.0.0.1
```

点一行右端的箭头，只有这一行和对应的一位页码会变。键盘用 Tab 移到箭头，再用左右键、空格或回车。触屏可直接轻点。第四叶继续向后就回到第一叶。底部四个书名一次翻到整张母诗。尝试在“按页码重读”输入 `122211`，再让最后一行向后翻两次。

“复制页码”把六个数字交给另一位读者；也可以发送网址中的 `#122213`，对方在自己的诗册输入这六位即可重读。“印藏书票”打开系统打印。选择另存 PDF 或使用 105 × 148 毫米纸，即可留存当前六句、页码与藏者签名栏。[单页藏书票示例](samples/bookplate-122213.pdf) · [三首对读和十二份交错、抽读笔记](READINGS.md)

## 做一本可以剪开的纸册

1. 下载[四张 A4 书叶](samples/cut-leaves.pdf)。竖向、单面、100% 或“实际大小”打印。每张底行的标尺长 50 毫米，先拿直尺量一遍。
2. 第一叶《盐钟》在最上，接着是《点数》《放船》，第四叶《背面》在最下。四边对齐，在左缘两个十字处装订。横向虚线起于纸张右边缘，止于左侧圆点，书脊宽 24 毫米。
3. 沿五道虚线，从右往左剪到圆点。可逐张剪后对齐装订。横线间距均为 49.5 毫米。逐条轻折、向左揭起前面的叶，右侧露出的六个叶号从上往下就是页码。
4. 重读 `122213` 时，第一条留在第一叶、第二至四条掀到第二叶、第五条留在第一叶、第六条掀到第三叶。对照[此页的藏书票](samples/bookplate-122213.pdf)，最后一行应为“来呀，把月亮当作下一只船来迎。”

打印机如有不可印边距，虚线会在纸边前消失一小段，从同一高度的右纸边起剪即可。图纸尺寸、各叶成像和书条互传做过数字核验，本批没有实际打印、用剪刀裁纸或测量装订耐久性。

## 复现和核验

运行成品只需静态文件。重建使用 Node.js、Python、Pillow、PyMuPDF、fontTools、Playwright、Chromium、Poppler 及 Noto Serif CJK SC 字体集合。具体版本见 [环境与运行记录](evidence/environment.txt)。Linux 上以 `CHROMIUM` 指定其他 Chromium 可执行文件。重建默认读取 Debian 的 Noto Serif CJK 字体路径，可向 build.py、raster.py 传入另一安装位置的同一字体。

```sh
python tools/spike.py
python tools/build.py
python tools/woodcut.py
python tools/readings.py
node tests/exhaustive.js
python tests/paper.py
python tests/raster.py samples/cut-leaves.pdf /tmp/slipway-raster
python tests/browser.py /tmp/slipway-browser
```

- 4096 个不同地址对应 4096 首不同正文。每个地址测试每一行前翻和后翻，共 49152 次；同时检验反向、循环和其余五行不变。[原始结果](evidence/v3/exhaustive.json)
- 读取 PDF 的 24 个正文框、24 个页号、各页 MediaBox、五处裁线和校尺。Poppler 和 MuPDF 在 144 dpi 独立绘制正文，逐行比对从原宋体另行生成的字形遮罩。以前一版失败文件作为负例。[尺寸](evidence/v3/paper.txt) · [字形比对](evidence/v3/raster.txt) · [负例](evidence/v2/negative.txt)
- 实操 Chromium 桌面、390 像素触屏、320 像素布局、错误输入、刷新、系统剪贴板，实际生成所选 A6 PDF，再把票上提取的页码交给另一浏览器会话复读。[桌面与触屏记录](evidence/v3/browser.txt) · [手机画面](evidence/v3/touch.jpg)

[四种设计方向](DESIGN.md) · [文献和材料](SOURCES.md) · [阶段与独立评审](REVIEW.md) · [原稿](corpus.json)
