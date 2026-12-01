# 孔隙目录 · Cavity Catalog

给灰度图指定阈值，找出哪些像素团和孔仍存在。命令行同时提供完整的 H0、H1 持续区间，以及指定阈值的像素区域大小、边界框和见证坐标。

```sh
python3 catalog.py examples/courtyard.pgm --threshold 15 --threshold 180
```

Python 3.12。ASCII PGM P2 路径仅用标准库。读取 8 位或 16 位灰度 PNG 时安装 Pillow 13.0.0。解码保留原始强度，不转换 RGB 或合成透明通道。两种格式均限制 100 万像素和 16 MB 文件。PNG 按文件头中的原生位深和色型选择，不接受解码器自动扩展后的低位深。

阈值 (t) 保留强度小于等于 (t) 的闭像素方块。共享顶点的方块相连，因此前景采用八邻接。补集采用四邻接并连到图外，孔是没有连到图外的背景团。强度相同的事件同时生效。报告只保留正长度区间和必要的无限 H0 区间。

- 区间为半开 `[birth, death)`，`death=null` 表示无限长度。
- 像素坐标 `[x,y]` 从左上角零开始。边界框为 `[xmin,ymin,xmax,ymax]`，含两端。
- `birth_pixel` 和 `death_pixel` 是决定该事件强度的一组见证坐标。同强度时采用稳定栅格顺序，旋转或平移后的见证位置可以改变。持续区间多重集不受同强度排序影响。
- `sections` 的区域来自在该阈值做独立洪泛。JSON 格式 2 为每个区域输出 `bar`，它是相应 `bars.H0` 或 `bars.H1` 列表的零基索引。H0 用仍存续团的出生像素匹配，H1 用仍存续孔的最终填充像素匹配。区域见证点是该阈值下的首个栅格像素，与左右端事件见证各自独立。

阈值 15 时已有两个前景团，左庭院成孔。阈值 60 时分隔线闭合，前景合并为一团，右庭院成为第二个孔。右孔在 180 时被填满，左孔持续到 210。命令产生的 [完整 JSON](evidence/courtyard.json) 可逐字节复现。

## 实现与复验

正向按强度加入像素，以并查集追踪前景团的出生和合并。反向从高强度向低强度加入背景像素，图外团优先保留。一个有界背景团首次加入较老的团时，反向时间的合并对应正向孔的出生。空间为像素数的线性量级，排序占 (O(n\log n))。阈值查询每个阈值重新洪泛，提供位置，适合检查少量阈值。

```sh
python3 -B -m unittest -v
python3 -m pip install -r requirements-verify.txt
python3 -B compare_gudhi.py | cmp - evidence/gudhi-comparison.json
python3 -B catalog.py examples/courtyard.pgm --threshold 9 --threshold 15 --threshold 60 --threshold 180 --threshold 210 | cmp - evidence/courtyard.json
```

七项测试覆盖闭环和破环、八邻接、不同出生强度、16 位 PNG、低位深 PNG 拒绝、非法 PGM，以及活动区间与单阈值区域的一一关联。实际运行 GUDHI 3.12.0 的独立立方持久同调，固定种子 256 图、8 种形状（含单行单列）与 4 种强度级数下，1,375 个 H0 区间、1,091 个 H1 区间全部匹配。7,626 个阈值维度检查中，活动区间索引与洪泛区域一一对应。该试验不验证每个同强度位置见证都唯一。

## 对照参照

- GUDHI 的 `CubicalComplex(top_dimensional_cells=...)` 源码定义了像素作为顶维胞腔的 API，并提供与顶胞腔相关的持久配对接口。本项目实际运行 GUDHI 对照区间多重集。 [源码](https://raw.githubusercontent.com/GUDHI/gudhi-devel/master/src/python/gudhi/cubical_complex.py)
- Ripser.py 的图像 lower-star notebook 用八邻域稀疏矩阵演示 H0 极小点与鞍点，并以反转强度跟踪高点。已阅读示例解释和图构建方式。 [示例](https://github.com/scikit-tda/ripser.py/blob/master/docs/notebooks/Lower%20Star%20Image%20Filtrations.ipynb)
- Persim 的瓶颈距离实现处理图对角线匹配和最大范数距离。已读函数说明与代价矩阵实现，本项目的整数基准直接对比多重集。 [源码](https://github.com/scikit-tda/persim/blob/master/persim/bottleneck.py)
