# 浴场熄灯以后 · After the Lido

19:42，跳板上的人掠过落日。20:06，一双手从泳道中穿过。20:31，只剩绳上的浮圈在摆。这是一册原创的四相位动态版画。手指推动模拟栅片，也可以把三张纸底版与一张透明栅片做成实物。

[打开阅览台](index.html) · [下载四页印制 PDF](print/after-the-lido.pdf) · [手机运行截图](evidence/mobile-mask.png) · [校准条叠合样张](evidence/registration-proof.png)

![浏览器中的第一幕](evidence/desktop.png)

## 一分钟体验

下载本目录后，用浏览器打开 `index.html`，或在本目录启动 `python -m http.server 8000` 并访问 `http://localhost:8000/`。本次 Chromium 实际运行已验证本地 HTTP 入口。浏览作品无需安装 Python 库，也不请求外部字体、图像或服务。

1. 在第一幕拖动画面，或聚焦画面后按方向键。A→D 可看到跳水者离开跳板、经过最高点、翻转、接近水面。左右按钮可以循环，Home 与 End 选择首末相。
2. 在画面下把「原画校样」换成「实物栅片」。同一相位现在只露出一组真实列。试「交织底版」观察栅片下的油墨，再切回原画。
3. 从目录选「独自返游」或「浮圈守夜」。每幕在当前页面中各自保留位置，回到第一幕仍停在刚才那一相。
4. 选择「印制图版」，下载单份 PDF。页 01–03 印在明亮白纸上，页 04 印在打印机兼容的透明胶片上。两层均选 A4 纵向、实际大小 100%，文字顺读。印前先检查两个标尺。

PDF 的每张画面为 180 × 97.5 mm，四相合计 3 mm 节距。A 位叠合四个十字，随后水平右移 0.75、1.50、2.25 mm 读取 B、C、D。栅片两侧均有余量。四角标字应一起点亮，偏移的读法见页面「怎样判断栅片已经对准？」。随附校准图来自实际 PDF 的数字叠合。当前无实体打印机与透明胶片，墨层遮光、走纸缩放、翘曲和观看距离仍需用成品打样。

## 四种读法

| 观看方式 | 实际看到的内容 |
| --- | --- |
| 原画校样 | 同一份原创矢量乐谱渲染出的四张完整原画，用于看清姿态和轮廓。初始打开这一读法。 |
| 实物栅片 | 直接对交织 PNG 移动 4 像素开孔、12 像素黑条的遮罩。每相精确露出四分之一的列。 |
| 栅列重建 | 比较四帧找出所有同色位置，保留这部分静景。其余区域把实际可见列采样、放宽并插值，再原样覆盖开孔内的列。细小运动边缘会丢失横向细节。 |
| 交织底版 | 显示 PDF 中嵌入的完整交织位图。此时栅片已取走，位置控件停用。 |

屏上拖距放大以便触屏操控。毫米读数对应纸上位移。每幕按位置直接翻相，没有定时自动播放。原画、三个动作的路径、文字与应用代码均见本目录源文件。未引入第三方插画或参考页面中的内容资产。

## 重建与验证

随仓库的网页、PNG 与 PDF 可直接使用。重新制作需要 Python 3.12、Inkscape 1.4 命令行和下列锁定版本。光栅/PDF 核对与浏览器检查另需 PyMuPDF、Playwright 和可在 PATH 中找到的 Chromium。验证环境为 Linux、Chromium 156.0.8078.79。浏览器使用系统中覆盖中文的 Noto CJK 字体，其他平台使用系统后备。

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-check.txt
python tools/probe.py
python tools/build.py
python tools/verify_print.py
python tools/browser_check.py
python tools/print_proof.py
```

仅重建时安装 `requirements.txt` 即可。浏览器检查会在本机启动临时 HTTP 服务器，覆盖 `evidence/` 中当前版本截图；可用 `LIDO_SCREENSHOTS` 指定其他目录。生成器固定几何、色值与水纹种子。PNG 与 PDF 的字节级复现依赖锁定库及相同 Inkscape 渲染器。

- [原创矢量绘制与四相动作](tools/artwork.py) 与 [图版、胶片和 PDF 生成器](tools/build.py)
- [实际浏览器交互记录](evidence/browser-check.txt) 与 [印刷文件检查记录](evidence/print-check.txt)
- [三轮设计与独立意见闭环、四个候选方向及参考作品](DESIGN.md)
- [运行截图](evidence/mobile.png)、[第二幕](evidence/lane.png)、[第三幕](evidence/buoy.png)、[实物叠合预览](evidence/shutter.png)及 [纸版与胶片 PDF 栅格化](evidence/print-pair.png)

项目负责人为 `/root/p09`。目录为 `lido-shutter--6e2fc8--p09`。授权边界沿用所在仓库；参考作品版权归原作者，链接仅用于对照。Pillow、ReportLab、Inkscape、PyMuPDF 与 Playwright 是构建或核验工具，本目录未重新分发其可执行程序或字体。
