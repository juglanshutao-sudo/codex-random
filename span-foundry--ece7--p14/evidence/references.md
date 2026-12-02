# 实际工作流与参照

2026-12-02 UTC 阅读下列三个 API 文档的本地 HTML 快照。比较依据是列出的具体段落。未把文档阅读计为安装、运行或性能对比。

| 参照与阅读位置 | 观察到的工作流和能力 | 在本项目中的验收点与现存差距 |
| --- | --- | --- |
| [Cairo Regions](https://www.cairographics.org/manual/cairo-Regions.html)，Description、get_rectangle、subtract、xor_rectangle | 栅格表面的变化区域或裁剪区由整数对齐矩形表示，可以枚举区域组成并做差和异或。 | 支持同类集合运算，可从输出带还原矩形，并给出精确的两项量测。Cairo 还提供原地修改、查询和原生图形生命周期接口。本工具通过 Python 对象和文件交换。 |
| [Qt 6 QRegion](https://doc.qt.io/qt-6/qregion.html)，Detailed Description、const_iterator、setRects | 文档给出 paintEvent 裁剪和 QWidget::repaint 情境。矩形迭代器输出互不重叠的覆盖。setRects 的入口要求 Y-X 顺序、同顶同高、不可横向相接。 | 输出符合这些排列约束，可逐项转成 QRect(x0,y0,x1-x0,y1-y0)。还用重载测试检测未合并的相邻带。原生 Qt 集成与椭圆/多边形入口未实现。 |
| [Skia SkRegion](https://api.skia.org/classSkRegion.html)，Iterator、Spanerator、Op | 可按 y 再按 x 遍历矩形，还能取与水平线相交的段；定义了两方向差、并、交、异或和替换。 | 可直接逐带遍历，调用方交换参数即可做反向差。当前没有面向某一行的专门查询器，也没有 Skia 二进制序列化兼容层。 |

Cairo 和 Qt 文档直接证明绘图程序存在损坏区合并、裁剪和局部重绘的流程。我们推断离线排查时会需要可检查、可重放的几何记录。原创窗口表达式与实际 Pillow 两帧像素比较展示了该工具能在这个流程中测出什么。未开展用户访谈，也未测量 GUI 程序的帧率变化。

Cairo、Qt、Skia 文档各归原权利人。Qt 页脚标明文档为 GNU FDL 1.3。未在 Cairo 或 Skia 这两份页面确认文档全文的再分发授权，因此项目只链接、概述和记录读到的能力。以下 SHA-256 识别本次阅读快照。

| 文档 | SHA-256 |
| --- | --- |
| Cairo | `566a9b6f933c23934108026ceda74258e661a34c4659c5b12850a1a166e6ca44` |
| Qt | `49e8dd8703f4681219198111188807292991b0c2ae64cbe327fe1f5abb863ca7` |
| Skia | `f23792ec7e296633ae78f2bbb1e413e626a861945d7da69dd7023ef00637ba30` |
