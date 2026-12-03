# 分规走几步 · 独立工房评审 V1

任务 20261202-cfd2505b6a-P12，评审者 review_workshop，2026-12-03。冻结提交 `948aaa652161e105d06aacdedd640a68cd6a6372`，项目目录树 `f362a716584899ee3fc7a5a997a2ee1d537f79a9`。已按 Git blob 哈希核对 21 个文件，在临时副本操作。环境为 Debian 13 x86_64、Python 3.12.14、ReportLab 4.4.9、PyMuPDF 1.26.6。

## 盲观

先看三页打印样图。同一配对号和 A/B 标志贯穿整组，针尾的废料反色、两条折线和双轴尺明晰。第三页把分规走步单列，可见两排方向相反。缩图时页头配对码、页脚尺和细十字较弱。裁样外侧的内外面位置对整页阅读有帮助。

## 重放与结果

- `python verify.py` 重跑 350 组尺寸、1084 个可行布局和每种格式的 130 个截面。PDF 最大互补误差 0.000022258 mm，实测校准线 50 和 10 mm。示例 5 个输出逐字节一致。用 `python dovetail.py examples/drawer.json --tails 4 --out 新目录` 得配对号 AD6CF1EA，3 张 A4 横页。示例第 5 尾的内针仅 5.286 mm，6 mm 凿刃不通过。
- 自制不对称样件以 `examples/drawer.json` 为底，依次改 width=137.5、tail_thickness=11.5、pin_thickness=19、edge_a=6.5、edge_b=10、chisel=4，保留原角度和比例。选 5 尾，产物编号 0837FAD4。独立代入侧移 19/6 mm、可用宽 121 mm，算得内针 (121−10×19/6)/14 mm，步距 (121+内针)/5=25.476190476190474 mm，与导出数表一致。B 向走尺起点折到 A 坐标为 127.5 mm。
- 对同一非空目录再次导出，退出 2 并提示已有内容，原 PDF 哈希保持。运行 `python dovetail.py examples/too-narrow.json` 退出 1，尾根 1.348 mm 小于凿宽 6 mm；单尾恰好容凿样件也在验证器通过。范围涵盖数字几何、图纸和输入输出保全，实体打印及木件试配待使用者实测。

## 参照

Cosman 从两边半针标起点，用同一分规步距反向走尺，末步越过对面起点的距离等于内针宽。自制不对称样例复现了这两排位置。[Woodcraft 工序](https://www.woodcraft.com/blogs/cabinetry-furniture-making/demystifying-hand-cut-dovetails)

Andy Rae 讨论端部半针宽度、纹向和边缘强度。项目可独立设置两边并核算刀具净空，材种与强度仍需另验。[Woodcraft 问答](https://www.woodcraft.com/blogs/magazine/dovetail-anatomy-101)

Pekovich 把实切尾板转划到针板、对齐并坚持同一定位边列为关键动作，针板页写有实切过线提示。两块纸样从打印页移到工件时也须保留足以辨别的基准。[Fine Woodworking](https://www.finewoodworking.com/2025/02/20/layout-kit-for-dovetails)

## 须修订的裁贴问题

按实线裁上述自制样。以实际 PDF 页左上为原点，尾板保留区 (79.75,81.25)–(217.25,130.75) mm，针板为 (79.75,85.00)–(217.25,127.00) mm。用 PyMuPDF 按这些位置剪裁后两者提取文本均为空。对照图形和 `sheets.py`，配对号、板名、A/B、内外面的所有印字都落在裁下的余纸上。两边半针相差 3.5 mm 时翻面确实会得到另一套划线；工序要求使用者在裁切前手抄四项信息。

请让两条裁下的样件自行保留配对号、针／尾身份、A 边和折贴朝向。可以做随件纸耳，或在不遮切线的区域排字，兼顾最小尺寸和窄废料。复验应实际按交付的裁线保留区域截取两页，核对身份、方向和哪段贴到外面，同时重测互补关系与横竖实尺。V1 的算法、纸张比例与拒绝流程通过，裁离整页后的识别待复验。
