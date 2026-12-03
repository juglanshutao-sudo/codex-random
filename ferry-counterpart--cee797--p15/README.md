# 渡口两岸

一轮日头隔着山尖，一只乌篷船驶过埠岸。并排看《晨潮》和《暮汐》，先找撑桨人的手，再沿桨尖看船下断开的水纹。晨板里的赭金船到了暮板变为靛青，同一张纸上的浪峰仍留在原来的位置。

[打开成品双联画](edition/diptych.pdf)　·　[下载 A4 印制与装配包](edition/print-kit.pdf)

![双联画成品](evidence/blind-diptych.png)

## 动手拼一对

准备三张大小相同的 A4 纸印两张纹纸和母样、两张底板、背签用纸，以及美工刀、切割垫、直尺、低黏胶带和纸胶。每幅图心为 **152 × 178 毫米**。工单六页均为纵向 A4。若只想欣赏作品，独立成品 PDF 为 376 × 244 毫米横幅。

1. 单面、实际大小 100% 打印六页，关闭打印机的自动缩放。量一下每页脚部的 50 毫米尺。A 是赭金，B 是靛青。
2. 将第 1、2 页纹面朝上，第 3 页刀模在最上。自上而下顺序为母样、A、B。可将四角十字各自预穿小孔，对光重合后固定白边。图心朝向全程一致。
3. 将两张装配底板摊在两旁。先切日轮 02，趁着零件还成对，把上层 A 放在暮板，下层 B 放在晨板。再切篷窗 07、渡船 06。每切出一对，立即照底板字母分走，保存纸张方向。桨与人物是套准的纸上墨迹。
4. 切三条横贯图面的线，最后沿外框收边。把余下的风天 01、远岭 03、埠岸 04、潮面 05 归位。按第 6 页背签清点十四片，试拼后点胶压平；待干裁边，在各板背后贴上对应题签。

[赭金纹纸](edition/paper-A.png) · [靛青纹纸](edition/paper-B.png) · [无编号矢量刀路](edition/knife.svg) · [双板分配表](edition/allocation.csv)

单独使用矢量刀路时，把画板设为 152 × 178 毫米，保留原点及纵横比。SVG 中三条横贯边界与外框闭合出条带，日轮、船、窗各有一条闭合环。两张纹纸各含 1520 × 1780 个像素，100% 的 PDF 版已固定好物理尺寸。

## 复现与复核

在本目录运行 `./run.sh`，会重新生成两张纹纸、两份发行 PDF、母样、背签、分配表、预览和测试报告。只验已有发行物可运行 `python src/verify.py`。复现环境为 Python 3.12、NumPy 2.3.5、Pillow 13.0、SciPy 1.17、ReportLab 4.4.9、PyMuPDF 1.26.6，使用 Debian 的 Noto CJK Serif / Sans，简体字形位于 TTC 第 2 号索引。纸纹采用固定种子 2747、7113。

核验程序独立读取印制包里的纹纸、第三页刀线和调配 CSV。它把刀线作为墙做连通分区，以片内标记点取出七片，用各自原始坐标重装，再直接与成品 PDF 内的两幅无题图心逐像素比较。程序也核对了两张装配底板和刀模的全部分界、PDF 页框、定位、50 毫米尺、分配守恒、刀缝膨胀后各片连接情况及成品摘要。

- 两板各比较 2,705,600 个像素。独立栅格化在每板的刀线边缘产生 3,490 个归属差异。排除边缘后，余下 2,644,437 个像素全部一致。图面以 0.1 毫米为一个像素。
- 从实际母样量得日轮至远岭 3.610 毫米，远岭至埠岸 4.520 毫米，船体至篷窗 5.489 毫米，埠岸至潮面 9.743 毫米。这些是指定相邻刀线的最短距离，尖端会自然收尖。
- 晨、暮两板的船身与水面平均相对亮度比（各加 0.05）分别为 3.951 和 3.243。模拟 0.6 毫米与 2.4 毫米全宽切缝后，七块主件均连通；5 毫米的反例断开远岭。实际纸纤维、打印色差、刀刃跑偏及粘合结果仍需线下试切核对。

[核验原数](evidence/v1-verification.json) · [独立重装结果](evidence/reassembled.png) · [全套印张小样](evidence/kit-contact.png) · [版本记录](iterations.md)

## 创作依据与使用

轮廓、屋舍、人物、云带、浪痕、刻痕纹纸与排版均为本项目原创。两张底纹分别生成，构图通过交换材料形成；每块纸始终保持原纹理坐标。双联画与制版包可供读者打印和个人拼制。字体来自 Noto CJK（SIL Open Font License），未附字体文件。历史参照只用于理解工艺，未复制馆藏图像、纹纸或轮廓。

- 凡尔赛宫教育资料第 3 页说明从明暗两材同步切出同一纹样，再作交替铺拼。[La marqueterie Boulle](https://www.chateauversailles.fr/sites/default/files/presse/documents/ressource-pedagogique_commentaire-commode_boulle.pdf)
- 华莱士收藏的家具研究以清册说明材料次序与两种镶嵌变体。这里用 A、B 分配表固定每一块的去向。[Boulle and the Ménagerie](https://www.wallacecollection.org/explore/explore-in-depth/boulles-furniture/the-cabinetmaker/boulle-and-the-m%C3%A9nagerie/)
- 大都会艺术博物馆图录 PDF 第 80 页，从柜体以暗纹亮底为主的镶嵌推测存在相应搭档。本作同时发行两个配对板。[European Furniture in the Metropolitan Museum of Art](https://resources.metmuseum.org/resources/metpublications/pdf/European_Furniture_in_The_Metropolitan_Museum_of_Art_Highlights_of_the_Collection.pdf#page=80)
