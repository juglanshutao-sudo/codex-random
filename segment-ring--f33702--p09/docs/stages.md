# 研制记录

## V0 · 数字样件

目标是区分成品外圆相切与内孔顶点约束，并算出斜锯缝和板端的实际消耗。在 `ringplan.py` 中实现几何和有限库存分配。执行 AAW 的 6 英寸外径、4 英寸内径、12 片、零余量算例，用 `python3 -B` 调用 Ring 与 allocate。英寸输出为宽 1.068148、长边 1.607695、短边 1.035276。250 和 270 mm 两板各预留两端 5 mm、锯缝 3.175 mm，结果分配 6+6 片，访问 5 个节点。此时尚无交付给工坊的排料单和打印件。

## V1 · 从设计到工作台

实现分层 CSV、方端批料与上下边坐标，生成可量的毫米 SVG 及实心足。执行 `python3 -B press.py examples/copper-beech.json examples/packet`，输出 3 层、36 片、5 批、12 个搜索节点。执行 `python3 -B -m unittest discover -s tests -v`，6 项通过。用 Inkscape 101.6 dpi 实际栅格化、打开腹层 PNG，量得 50 mm 标尺的两端中心相距 200 px。V1 的整圈 SVG 支持任意物理页幅，在家用打印机上如何直接拼接超大样板仍待改进。
