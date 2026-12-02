# Thin Witness · 笔画细化见证

给扫描字形、线稿做骨架化时，环内的白孔、相接的斜笔画和贴在纸边的细尖都可能影响后续测量。Thin Witness 读入一张黑白 PBM，生成骨架和可重放的删除记录。对某个拐角有疑问时，可以回到指定子迭代，查看保留与删除的像素。

![自制双孔字形的输入、第一轮删除与最终骨架](evidence/typeproof.png)

## 使用

需要 Python 3.9 或更高版本。主程序、记录核验与单元测试仅使用标准库。从本项目目录运行，下例的输出目录应为新路径。

```sh
python3 thinwitness.py examples/typeproof.pbm my-proof
python3 replay.py examples/typeproof.pbm my-proof --frame 1 0
python3 replay.py examples/typeproof.pbm evidence/result
python3 -B -m unittest -v
```

第一条命令在新目录内同时生成 `skeleton.pbm` 和 `witness.json`。第二条先验完整记录，再绘出指定帧。图中 `x` 是该阶段删去的黑点，`#` 是其余黑点，`.` 是原有背景。轮次从 1 起，子阶段为 0 或 1。第三条可直接核对随项目提供的成品。[演示输出](evidence/demo.txt) · [原始位图](examples/typeproof.pbm) · [骨架 PBM](evidence/result/skeleton.pbm) · [完整见证](evidence/result/witness.json)

原创 21×11 夹具有两个封闭字腔、横桥、斜笔、触边尖端和独立标记。首轮两阶段分别删除 35、18 个黑点，第二轮删除 2、0 个，第三轮两阶段均为 0 时终止。黑点数从 93 降至 38，连通分量和白孔始终各有 2 个。端点从 2 个增至 3 个。端点按八邻域内恰有一个黑邻点计算，属于形态观测量。

## 规则和见证

Guo–Hall 双阶段细化依据一个点的八邻域，统计从背景进入相邻前景对的次数和相邻像素对占用数，再应用该阶段的方向条件。程序为两个阶段各生成 256 项查表。每个阶段先从同一张快照选择所有候选，再同时删除；下一阶段读到上个阶段的结果。图外为白，前景八连通，背景四连通。所有接触边缘的白区都通向外部，内部白区逐个计作孔洞。每个有删除的阶段重新计数，出现分量或孔洞数变化即停止交付。

JSON 中 `before`、`after` 和各步的 `after` 保存黑像素、前景分量、孔洞与端点数。`steps[].runs` 是逐行的三元组 `[y, x_start, x_stop]`，坐标从左上角 (0,0) 起，右端点不包含在区间中。每个文件按原字节计算 `source_file_sha256`。将输入像素按最简 P4 表示再计算 `input_p4_sha256`，便于对照不同注释或编码下的同一张位图。`output_p4_sha256` 对应交付的规范 P4 骨架。重放器从源文件重新计算逐阶段候选，逐字段核对记录、终止轮次和落盘骨架。它依赖同一套删除规则，算法的外部交叉验证见下节。

接受单图 P1、P4，黑为 1。P4 逐行高位优先，忽略行末填充位，输出统一填零。原始栅格以精确字节长度核对，支持最终单字节分隔符和按该长度识别的 CRLF。P1 支持紧邻的像素数字和注释，完整栅格之后以空白开头的尾注遵循 Netpbm 普通格式约定。每个输入最多 1,048,576 像素和 32 MiB。应先完成二值化。代码逐阶段扫描全图，耗时取决于像素数与笔画厚度。输出以确定终止的第一轮为准。几何中心线、旋转等变性和物理线宽属于其他测量问题。

## 实测与参照

| 参照及查看方式 | 对本工具的具体检验 |
| --- | --- |
| [Netpbm PBM 规范](https://netpbm.sourceforge.net/doc/pbm.html)，阅读 P4 布局和 Plain PBM 小节 | 按格式核对黑白极性、位序、非整字节宽度、尾部填充；测试原始栅格的首字节为换行、空格或井号。 |
| [scikit-image 骨架示例](https://scikit-image.org/docs/stable/auto_examples/edges/plot_skeleton.html) 与 [thin API](https://scikit-image.org/docs/stable/api/skimage.morphology.html#skimage.morphology.thin)，阅读方法对照与数字样例，实际运行 0.25.2 的 thin | 在相同前景极性下比较每个输出像素，单列方向优先级对几何结果的影响。 |
| [ImageJ Process / Binary 指南](https://imagej.net/ij/docs/guide/146-29.html)，阅读 Fill Holes、Skeletonize 和调试动画说明 | 指南展示了逐轮排查二值骨架的实际工作流，并将四连通背景用于孔洞。这里采用可重放的坐标区间，可从终端复核每次删除。ImageJ 对照基于文档。 |

程序先执行西侧方向条件。用原始方向直接运行 scikit-image 0.25.2 的 `thin`，原创样例有 **48 个**输出像素不同；全部 512 个 3×3 图案有 409 个逐点相同。将参考输入旋转 180°、运行细化再旋回，样例、512 个小图以及固定种子的 64 个 23×31 随机输入全都逐点相同。样例加小图与随机集共 2,340 个子阶段，经 SciPy 独立标记，每步分量数和孔洞数均吻合。Pillow 独立解码项目输出。比较覆盖这些样本和约定的邻域规则。更换算法、阈值或边界条件会影响几何位置。[运行记录](evidence/comparison.txt) · [独立审查](docs/review.md)

外部对照脚本可在安装 NumPy、SciPy、Pillow、scikit-image 0.25.2 后运行。记录列出了具体版本。图版可用 Matplotlib 和 NumPy 重绘。

```sh
python3 evidence/compare.py
python3 evidence/figure.py
```

## 交付与验收

这是批次 `20261201-a27f6d49` 的 C 类普通工具 P15，负责人 `/root/p15`，目录 `thin-witness--a27f--p15`。重点是同时删除时的几何歧义、触边拓扑和可核验的删点归因。V0 的孤立 2×2 反例决定了算法选择。验收检查包括骨架为输入子集、达到幂等、既定图案的分量与孔洞、每轮记录可重放，以及伪造记录被识别。单元测试另覆盖孤点、全白、窄线、实心块、斜接与尖端。项目包含 [阶段记录](docs/stages.md)、[运行证据](evidence/)、[独立复验](docs/review.md) 和 [机器可读入口](project.json)。
