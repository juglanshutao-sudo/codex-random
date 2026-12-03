# 失物索引

在本目录运行以下命令，再打开 <http://127.0.0.1:41112/>。已生成的静态网页仅需浏览器与任意静态服务器。

```sh
python3 -m http.server 41112 --bind 127.0.0.1
```

**第一次读**　从卷首选择“空下来的座位”，读 01《半张蓝票》，按正文下方的“沿甲路续读”经过 04、07，到 10《脱线的行李签》。末行可以换路重读。若中途从 04 追索“存根右边的一角”，会回到 01，浏览器后退可回到刚才的口供。总目也能按物件直接入卷。

**纸上读**　打开 [A5 纸本清点簿](paper.pdf)，按原尺寸打印六页或在 A4 上每张排两页。第 1 页含三条路线和查号表，每件下方有“互见”和沿本路的后续页码。纸上乙路从 p2 的 02 起，翻 p4 的 05、p5 的 08、p6 的 10，即可独立读完。电子 PDF 的编号也可点击。

芦湾站送出末班车，值班员要给留在桌上的东西找回物主。最后一小时里的售票员、裁缝、站长和女儿，各自记得一根木条意味着什么。甲路追问一个空位，乙路追认一道刻痕，丙路追查一件公物。全书十件物证，三路各有三件独有证物，合入同一末行；“互见”允许任意改道。人物、车站与事件均为虚构。

|代码与成品|内容|
|---|---|
|[story.json](story.json)|原创正文、口供、顺序、互见标题与目标，是屏幕及纸本共用的稿本|
|[tools/build.py](tools/build.py)|生成卷首、十个静态阅读页与打印母版 [paper.html](paper.html)|
|[style.css](style.css)、[paper.css](paper.css)|屏幕排版和 A5 双条目版式|
|[tools/draw_plate.py](tools/draw_plate.py)|按固定随机种子绘出票、杯、钥匙的原创印相插图|
|[tools/verify.py](tools/verify.py)|Chromium 真实键盘、触屏、链接回退、实际打印和 PDF 逐页反查|
|[设计记录](DESIGN.md)|立项、四种方向、三个参考作品、范围与差距|
|[V0 原始记录](evidence/v0/run.json)、[V1 原始记录](evidence/v1/run.json)|可复查的导航轨迹、PDF 链接目标与页内坐标|

## 复现

普通阅读无需安装第三方包。重新生成网页仅需 Python 3；若要重新作画，脚本使用 Pillow、NumPy、DejaVu Sans Mono 和 Noto Serif CJK。重新验证、截图、导出 PDF 需 Python Playwright、PyMuPDF、Chromium、Poppler 的 pdffonts 及 Noto CJK 字体。可用 CHROMIUM 环境变量指定浏览器可执行文件。

```sh
python3 tools/build.py
python3 tools/verify.py
```

插图重画可单独运行 `python3 tools/draw_plate.py`，图稿位于 [art/plate.webp](art/plate.webp)。网页版优先使用终端安装的 Noto CJK 或系统中文字体；成品 PDF 已嵌入 CJK 字体子集，字体来源及许可见 [字体说明](FONT-NOTICE.txt)。所有故事、排版和插图代码均为本项目原创。插图为程序绘制的虚构物件图版。参考作品只用于研究结构，没有复制其正文或图像。

## V1 实测 · 2026-12-03

从 V0 的两个假条目扩为十件正式物证，正文 1,954 字符（含标点）。运行 `python3 tools/verify.py` 退出 0。Chromium 从首页分别读完三路共十二次访问，逐一打开二十一条互见并后退，另以键盘进入甲路、以模拟触屏进入丙路并改道。对 320 至 1360 像素间的六个宽度检查卷首及阅读页。成品有六页 A5，验证逐段比对中文正文，逐注解核对目标、页内上下两条目的不同纵坐标、外链网址及 CJK 字库子集。字体原始输出见 [fonts.txt](evidence/v1/fonts.txt)。

已打开[桌面卷首](evidence/v1/desktop-home.png)、[桌面正文](evidence/v1/desktop-read.png)、[手机卷首](evidence/v1/mobile-home.png)、[手机正文](evidence/v1/mobile-read.png)、[纸本总目](evidence/v1/paper-1.png)与[纸本内页](evidence/v1/paper-5.png)逐张查看。首次读图发现钥匙旁的编号压住物边，移动了编号并重跑。纸样通过 PDF 渲染复核；实体出纸和读者是否因不同入口改变判断，尚待实物试读与独立评审。项目原创部分未另行指定开放许可。
