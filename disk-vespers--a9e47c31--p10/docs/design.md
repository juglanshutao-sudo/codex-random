# 绘制一套晚祷时辰窗版

主观看者是想把一帧生成艺术放大印出的读者。作品应该在一臂距离先读出一朵花，走近后能沿一片玻璃追到它的镜像。系列以教堂的时辰命名，艺术图版不复刻历史宗教图像。

| 方案 | 构图、材料与观看动作 | 决定 |
| --- | --- | --- |
| 手抄本边饰 | 古金页边的小窗围住中央文字，靠近阅读泥金细节 | 主要面积给了文字，弱化边界的层级 |
| 透光全幅 | 暗场上让窗花占满屏幕，裁掉窗框，放大接近玻璃 | 裁切让人难以从完整圆周看见双曲压缩 |
| 光桌施工图 | 内外接圆、虚线镜面与编号占主要平面，沿几何边复算 | 更适合教学，标记会盖住色片 |
| 窗花印刷图版 | 暖纸留白、直径占页宽约八成半、暗铅线、窄金边，标题与参数位于独立下栏 | 采用。单张可独立印出，三张可横排对读；以参数命令换镜室或切花 |

设计和方法资料于 2026-12-01 打开核对。三项对标直接体现在图版与验证中。

- Hitchman《Geometry with an Introduction to Cosmic Topology》5.1 的圆盘定义和图 5.1.1 给出与边界正交的反射圆。我们把镜面端点之一移至原点，再用直径反射。对共享边作两次反射，核对不动端点、对合性及边长。[Poincaré Disk Model](https://math.libretexts.org/Bookshelves/Geometry/Geometry_with_an_Introduction_to_Cosmic_Topology_%28Hitchman%29/05%3A_Hyperbolic_Geometry/5.01%3A_The_Poincare_Disk_Model)
- 法国国家古迹中心对圣礼拜堂西玫瑰窗的说明描述了火焰形石格、银黄色与绿色。借鉴其小范围亮色与深色骨架的关系，在每块镜室内自绘枝叶、端面与玻璃缝；三联图的颜料与题材为本作原创。[The Rose of the Apocalypse](https://www.sainte-chapelle.fr/en/discover/the-rose-of-the-apocalypse)
- W3C SVG 2 第 9 章的圆弧端点形式、大小弧与扫掠标志决定两镜点间的矢量边。核对弧长不过半圆，直径边用线，输出单位换算后由 librsvg 实际栅格化。[SVG Paths](https://www.w3.org/TR/SVG2/paths.html#PathDataEllipticalArcCommands)

采用 Codex Designer 的设计方法、wish-toolkit 的可复现生成建议与 daylight-editorial 范例中的衬线字和留白原则。没有安装生成艺术框架。标准库复数运算、原生 SVG、librsvg 栅格化；全部造型与色板写在本目录，没有外部图片、网页脚本或字体下载。SVG 采用系统字体，换系统后字形可不同。
