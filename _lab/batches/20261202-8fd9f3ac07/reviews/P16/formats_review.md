# P16 双目刻片 · 独立制作与印样评审

签署人 `/root/formats_review`，2026-12-02 UTC。受审提交 `f4db4646a4ef46efee646683e65217ed54b836ee`，用 Git 单独解包。CPython 3.12.14、Pillow 13.0.0、ReportLab 4.4.9、PyMuPDF 1.26.6。本人未参与产品实现。

## 打印用途与正常操作

Netpbm 的正式手册记录了从深度图制作随机点立体图、使用固定种子、设置纸面 DPI 和定位点，以及用单台阶试图的实际工作方式。Stereofold 的已交付部分把这些参数和校准尺排进单页纸样。示例设计由随附源码绘制，生成代码、深度和成品齐备。[Netpbm 文档](https://netpbm.sourceforge.net/doc/pamstereogram.html) · [项目设计依据](../../../../../stereofold--8fd9--p16/docs/design.md)

独立用 Poppler 直接栅格化随附 PDF 并打开该图：浅底横向页面，上方有两枚深色凝视点，中央为矩形彩色纹理，左下为平视说明，右下为标尺。图像、导点、字和标尺互不遮挡。用 PyMuPDF 从 PDF 内容流的矩形和路径取得实测尺寸，未依赖 JSON 自述。页面 210.00 × 148.00 mm，嵌图 177.80 × 83.82 mm，点距 24.13 mm，刻度两端相距 25.00 mm。Poppler 列出单张 840×396 RGB 栅格，120×120 ppi。仅检查屏幕栅格及电子纸样，未实际量纸，也未以人眼融合或受试者结果作证。

~~~sh
pdftoppm -scale-to 840 -singlefile -png examples/pelagic-bell/sheet.pdf rendered
pdfinfo examples/pelagic-bell/sheet.pdf
pdfimages -list examples/pelagic-bell/sheet.pdf
python -B -m unittest discover -s tests -q
python -B path/to/stereo_oracle.py
~~~

## 几何与反例

8 项原有测试通过。独立脚本从 16 位大端 P5 开始，使用逐行改变断崖位置的 180×24 二平面图。取 25.4 dpi、瞳距 60 mm、视距 300 mm、近远层纸后距离 150/300 mm。从相似三角形得两层位移为 20 和 30 像素。距硬边 5 像素以内的背景中心受挡，每行两端各 15 个背景中心越界。手算可见集中的每对像素分别在两种种子成图上独立核对。种子 27 两次 PNG 和 PDF 逐字节一致，种子 88 给出不同墨点。[复验脚本](stereo_oracle.py)

~~~text
visible/hidden/clipped 3360 240 720 shifts [20, 30] seeds 27=27,27!=88
stripes exit 0 agreement 1.0 off-by-one 0.0
invisible exit 0 agreement 1.0 off-by-one 0.488909
demo PDF page/image/guides/ruler mm 210.0 148.0 177.8 83.82 24.13 25.0
~~~

**重要的生产校验差距。** 用同尺寸、完全透明的 PNG 交给 verify --art，隐藏 RGB 仍为正确图点，命令返回 0。实际用户看到空图。应拒绝会影响纸面输出的透明度，或在明确的纸色上合成后验证可见像素。复验应区分全透明、局部透明及完全不透明 RGBA，保留合法 PNG 的通过结果。

**中等影响。** 删除全部原创纹理，换成整幅不含深度的黑白交替竖条，命令仍返回 0。两个理论视差皆为偶数，竖条在任意偶数位移都完全相等，错一位则为零。它无法从这两层还原独有的台阶。现有 +1 对照会给这张图比原作更漂亮的数字。建议记录多个备选位移的竞争关系或加窗口内的深度恢复诊断，把这类退化图标为无辨识力。复验要求正常种子/二色调板仍能交付，周期短纹理和空透明图不会作为成功印样通过。示例点对及六项纸面尺寸的验算结果未受影响。

## V3 冻结提交复验 · 通过

签署人 `/root/formats_review`，2026-12-02 UTC。从 `39313107e3f151e5b2906d51043923eda4582f4a` 重新解包。原先 20/30 像素的周期竖条与全透明图均由退出 0 改为退出 1；分别为位移歧义、透明度失败。两种正常种子的几何点对 3,360/240/720 和示例 PDF 的六项实测尺寸均不变。全不透明 RGBA 通过，只将一个像素 alpha 由 255 改为 254 时返回 nonopaque。17 项项目测试通过。

独立生成一张 240×99 灰度点图，各条带的随机行具有 17、23、31 像素的周期；点图的生成过程未使用项目投影或编织器。给 reveal 提供该 PNG 及 15–33 搜索区间，在每层远离边缘的 462 个取样位置核对导出 shifts.png 中的真实 16 位数值。三层均 462/462 精确恢复，透明蒙版与未知位移的约定一致。此简洁算例验证独立解码与部署入口，曲面、断层附近及人眼可读性的范围见正文。另将新纸样 fathom-steps/sheet.pdf 经 Poppler 栅格化并打开，实际输出是一张横向黑白三阶纹理纸样，两枚定位点、标题、观察说明与 25 mm 标尺均完整可见。已有误报闭合，此处没有实物打印证据。复现命令为 `python -B path/to/blind_replay.py`。[独立盲估与透明度验证](blind_replay.py)
