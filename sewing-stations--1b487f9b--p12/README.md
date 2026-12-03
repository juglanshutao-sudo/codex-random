# 一针一站

为重复刺孔的手工装帧者制作一张可夹进各书帖的实寸样板。在图上移动单孔针站或支承布带，两边针孔同时跟随。每个布带站都可使用不同带宽与单侧净隙。

## 使用

直接用现代浏览器打开 [index.html](index.html)，也可在本目录执行 `python -m http.server 3212`，访问 http://localhost:3212 。无需服务器计算或外部字体。打开“三条布带”或“五孔长针”起始方案；选择书脊长、余量和对齐端，点工作台针站或下方站号，再用拖动或数字输入改位置。改变全长时保留原来距书头的毫米位置，可继续修改。

- 选择“布带双孔”时，针位等于中心 ±（带宽 ÷ 2 + 单侧净隙）。头尾两个余量按书体的书头、书尾定义。对齐端只改变测量方向与纸样方向，实际书体针孔相同。
- 选择“保存方案”下载 JSON。打开 JSON 可换设备续改。同浏览器也会尝试保存最近修改，显式保存的文件更方便带到工作坊。
- 选择“导出实寸 PDF”。横向打印对应纸型，选实际大小、100%。先量两个端刻之间的 100 mm，把实测值输入校准栏检查缩放；约定 100 mm 的线若只量得 98.5 mm，纸面缩至 98.5%，重设打印选项并重新量测。
- 用实线裁下长条，沿贯穿各针孔的中心虚线纵折，将 HEAD（书头）或 TAIL（书尾）标记与各帖的同一端齐平。十字中心是转印位置，淡色块标记布带。
- 横向 A4 单张书脊上限 265 mm，Letter 为 247.4 mm，两端各留 16 mm。超限会报具体差额，V1 只输出完整单张。两站孔位或布带占位相交、越过预留边界时，先移动或改宽再导出。单位为毫米。

## 可直接使用的样板

[三条不同宽度支承带的打印样板](evidence/three-bands.pdf) · [可编辑方案](evidence/three-bands.json) · [UAL 五孔样板](evidence/five.pdf)。三条带宽为 12、16、12 mm；成对孔位为 47/61、96/114、149/163 mm。头尾两个单孔分别距书头 14、192 mm。观察 [桌面操作面](evidence/desktop.png)、[窄屏针站图](evidence/mobile.png)、[跨站冲突](evidence/conflict.png) 与 [PDF 独立渲染](evidence/print-proof.png)。

## 根据实务取舍

批内艺术工艺研究员查阅下列三项。来源中的纸样工序、按实测带宽放孔以及统一对齐端，分别成为可保存的参数、独立布带站与头尾互换。示例布局和界面为本项目原创。

- 伦敦艺术大学的长针教程用同一纸样重复穿刺。以其 210 mm、两端各 20 mm 的五站为验算实例。教程另有穿线顺序和封面制作，本工具负责纸样。 [UAL Long Stitch，步骤 2–3](https://lccprintmaking.myblog.arts.ac.uk/files/2020/06/Long-Stitch-Tutorial-A4.pdf#page=3)
- Wake Forest 图书馆的工作坊先量支承带再逐帖刺孔。工具允许逐站输入不同带宽，但带料的扭转、实际厚薄与线迹松紧仍须在台面判断。 [Bookbinding Fundamentals Workshop](https://zsr.wfu.edu/inside/2022/bookbinding-fundamentals-workshop/)
- Karen Hanmer 的标记工序留出布带余量，并强调以同一端对齐。本作打印独立方向标记和成对十字，实际选用多大净隙仍取决于材料与装订者。 [Marking up，页 19–20](https://static1.squarespace.com/static/617715b7bea4fb247202bb92/t/699367fd667c9173bb8030aa/1771268113531/Mark-Sew-Line_CPB_Hanmer_2026.pdf#page=10)

## 验收与边界

1. `python tests/v0.py` 复算五孔与非等距布带实例。
2. 有 Python Playwright、Chromium 与 PyMuPDF 的机器可执行 `python tests/browser.py /tmp/sewing-proof`，随后 `python tests/measure.py /tmp/sewing-proof`。仅运行产品时无需这些组件。
3. 浏览器脚本实际导出 PDF/JSON、改位置、换端、重开、输入冲突和错误文件，留桌面/小屏/操作后截图；独立脚本用 MuPDF 读取 PDF MediaBox、描绘路径和端刻，允许的误差为 0.02 mm。
4. 查看 [阶段记录](evidence/iterations.md)、[浏览器结果](evidence/browser-v1.txt)、[PDF 测量](evidence/measure-v1.txt)。成品的坐标可数字复核。具体打印机的缩放和走纸误差、实物装帧效果仍待现场试印打样。

计算内核见 model.js，独立 PDF 排版见 print.js，运行界面由 index.html、style.css 和 app.js 组成。

## V2 修订

“上次自定义方案”可恢复最近编辑的纸型、方向和针站。窄屏默认显示整条书脊，可用“放大看刻度”查看细节。复验命令为 `python tests/review_cases.py /tmp/sewing-peer-case`，另见 [评审反例回归](evidence/v2/regression.txt) 和 [390 像素全览](evidence/v2/mobile.png)。
