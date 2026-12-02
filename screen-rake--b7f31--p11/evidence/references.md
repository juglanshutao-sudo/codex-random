# 参照与立项依据

2026-12-01 UTC 阅读下列一手材料。资料页提供了他人的工作流，项目验收数据来自本目录的实际运行。

## 从画稿到绘图机

Blair Neal 自述自 2022 年起用 AxiDraw V3/A3 绘制作品。他在 iPad 上完成细密手绘，切层后在 Inkscape 中生成中心线，逐段或逐色输出；作品页还记录了纸幅、笔尖和单色层耗时。这直接支持将纸张、分层以及可检查的行程作为制作参数。这里的具体推断是灰阶作品也适合保留可重开的毫米制配方。[Blair Neal, Pen Plotter Work](https://ablairneal.com/project/pen-plotter-work)

在《A couple of pen and marker portraits from historical photographs》的作者答复中，aavigan 具体描述了从灰度照片分级遮罩、描摹、排线并以不同灰色笔绘制的过程。另一位使用者询问如何复制流程制作家人肖像。这里选择单色笔的面积覆盖作为替代灰笔分色的创作方法。这两则来源说明有人在做这项工作，未调查其普及程度。[原作与作者答复](https://www.reddit.com/r/PlotterArt/comments/1ntq9tb/a_couple_of_pen_and_marker_portraits_from/)

## 三个技术参照

| 实际读到的资料 | 可核对的能力 | 本项目的对应与差距 |
|---|---|---|
| Evil Mad Scientist，Inkscape Hatch Fill 说明，第 9–13、21–22 行 | 闭合形状与排线网格求交；可调方向、线距、内缩和相邻端点连接。说明还记录了角点奇偶判断可能产生杂线。 | 采用矩形参数裁切和半笔宽内缩，直接对光栅亮度分段。每条实体笔划沿单一方向；V1 保留提笔跨白区，不连接相邻排线的端点。 |
| DrawingBotV3 1.6.10，Path Finding Modules，Default Hatch Settings、Adaptive PFMs、Pen Calibration | Sawtooth 可随亮度改变振荡速度；Adaptive 有参考色阶与模糊渲染的校正步骤；笔尖测试用画出的间隙校准宽度。 | 以每角度面积分配控制直线密度，用外部引擎栅格化九阶灰楔。没有测得用纸的吸墨曲线，近角度干涉与局部颗粒可见。 |
| vpype，Fundamentals，Lines and layers、Layer processors、Units | 一层内有序折线便于换笔与路径排序，linemerge 和 linesort 分别影响提笔次数与空走；物理单位可显式传入。 | 交付真实路径与 Inkscape 图层，输出落笔、空行长度。V1 用交替方向扫线，示例仍有约 12 米空行，值得运行路线优化并与相同画面比较。 |

来源分别为 [Hatch Fill 固定修订 3577](https://wiki.evilmadscientist.com/index.php?title=Hatch_fill&oldid=3577)、[DrawingBotV3 PFM 文档](https://docs.drawingbotv3.com/en/latest/pfms.html#adaptive-pfms)、[vpype Fundamentals](https://vpype.readthedocs.io/en/stable/fundamentals.html#lines-and-layers)。本轮实际使用 Inkscape 渲染本项目输出，三个参照的对照基于其技术文档，未实测对方绘图机耗时。
