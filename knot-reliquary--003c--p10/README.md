# Knot Reliquary · 蛾藏

环形结饰版画生成器。选一枚种子，选择内外圈如何收口，印出一张围绕夜蛾的彩色结饰。翻到分股页，沿棕红色箭头出发，每遇到一次交点便记一次上穿或下穿，直到回到起点。作品面向版画读者和绘制连续纹样的创作者。A4 画页是主要交付物，文字使用英文，操作与算法说明使用中文。

![实物文件的 PDF 光栅预览](evidence/plate.png)

[五页示例画册 PDF](examples/orchid/folio.pdf) · [可编辑主版 SVG](examples/orchid/plate.svg) · [第一股分解图](examples/orchid/strand-01-01.svg) · [种子配方](examples/orchid/recipe.json) · [交点记录](examples/orchid/crossings.csv)

## 运行

从项目目录运行以下命令。生成 SVG 和数据仅需 Python 3.10+ 标准库。加 `--pdf` 需要命令行能找到 Inkscape 及 Poppler 的 `pdfunite`。开发验证使用 Python 3.12.14、Inkscape 1.4 和 Poppler 25.03.0。新目录在整套文件写完后发布，已存在的目标会给出错误。示例命令的目录名可自由更换。

```sh
python3 press.py make --seed orchid --out my-orchid --pdf
python3 press.py make --seed bronze --field brocade --border scallop --rings 4 --sectors 16 --out my-bronze
python3 press.py make --seed hand --tiles examples/twin-gate.tiles --border turned --out my-hand
python3 press.py replay examples/sable.json --out my-sable --pdf
```

1. 打开 `plate.svg` 或 `folio.pdf` 第一页查看整幅。打印纸张选 A4，100% 原尺寸。PDF 的字已经转成路径。直接编辑 SVG 可保留文本。
2. 打开一张 `strand-NN-PP.svg`。深色是当前股，浅色是其余股。起点箭头指出行进方向。编号在同一画册内固定，正号上穿，负号下穿。自交通常让同一个编号在这张表中出现两次。
3. 例如 orchid 第一股走到的前三次为 +1、−2、+12；第 11 号交点在这一股的第 11 次及最后一次出现在相反层。另查 `crossings.csv` 能找到每次通过的瓦片和方向。`structure.json` 还保留零交点闭环及其起始端口。
4. 保存 `recipe.json` 便能重开原作。它同时锁定瓦片、边框、版本和种子；replay 直接使用保存的排列。源码版本相同，SVG、JSON 和 CSV 逐字节复现。PDF 装订器可能写入新的文件标识。

## 编排与手工输入

| 选择 | 对结果的作用 |
| --- | --- |
| `--seed` | 1–32 个英文字母、数字、句点、连字符或下划线。每个独立瓦片位置通过 SHA-256 派生。 |
| `--field rosette` | 对置扇区共享瓦片，形成二重旋转重复。 |
| `--field brocade` | 每四个扇区重复一个母纹。当扇区数不能被四整除，接缝处会截短末次重复。 |
| `--field drift` | 每个位置分别采样。 |
| `--rings`、`--sectors` | 1–6 个同心层和 6–32 个偶数扇区。 |
| `--border scallop` | 内外层均按 1↔2、3↔4…折返。 |
| `--border counter` | 内层同 scallop，外层按 2↔3、4↔5…末扇区↔1 折返。 |
| `--border turned` | 内外层都按移一格的配对折返。 |
| `--tiles PATH` | 以文本的行数、列数、字母直接指定瓦片场，取代种子生成的排列。 |

文件第一行为最内圈，由上方开始顺时针排列。每瓦片四个端口，N 向外、E 顺时针、S 向内、W 逆时针。X 连接 N–S 及 E–W，中部是一个交点。L 连接 N–E 及 S–W，R 连接 N–W 及 E–S。边界无悬空端点。改变同一场的一侧折返可以改变闭环数目。手工排列时种子仅充当题签。色带按闭环顺序取六种颜色后循环，分股编号始终唯一。

![不同瓦片场和边界的两张主版局部](evidence/variants.png)

左为 [bronze · 四扇区母纹](examples/bronze.svg)，右为 [sable · 逐格生成](examples/sable.svg)。各自的 JSON 与主版同名。

## 构图与求解

试过的纸面方向包括方形交叉锦样、纵向连续边饰、无界满版纹和圆形标本版。圆形版的内外两端都需要真实的配对，读者能在一页内看见所有折返。主版把着色绳带围绕手工参数化绘制的夜蛾，保留暗底和分层的细描边。分股图切换为浅底，便于标记；数字和箭头使用矢量。决定性的难点是从同一模型得到可循线的画面、正确的上下穿和相符的读谱。

1. 追踪两套互为逆的配对。每步穿过当前瓦片，再移到邻格或者边界相邻端口。标记经过的两个端口，继续至起点。
2. 记录每一股的交点访问顺序。若第 j 次经过交点，层位由“本股相位 XOR j 的奇偶性”给出，j 从零计。每个交点恰有两次到访，层位必须相反。依此在股与股的约束图上传播相位并检查自交、环形尾首与矛盾。
3. 将局部转弯映射到有轻微扭角的极坐标网格，以三次 Bézier 段逼近中心线。按已解出的上穿方向局部重画带间留白和描线，使同一股可以在不同交点交替压在上方。
4. 分股页复用相同中心线，记录起始端口。超过 90 次访问自动续页。每页最多 15 个词一行，保留实际读序。完整数据和画页共享一个八位配方指纹。

## 核验与边界

```sh
PYTHONDONTWRITEBYTECODE=1 python3 check.py
PYTHONDONTWRITEBYTECODE=1 python3 verify_export.py
pdfinfo examples/orchid/folio.pdf
pdfimages -list examples/orchid/folio.pdf
```

[拓扑结果](evidence/topology.txt) · [导出结果](evidence/export.txt) · [分股页实渲](evidence/strand.png) · [阶段与待验项](evidence/stages.md)

核心检查覆盖 2,403 个瓦片场与折返组合；全部端口恰走一次，交点各有上下两次，闭环首尾交替。真实命令行测试覆盖重开、拒绝非法输入、保护已有目录、零交点、跨页，以及导出的 CSV 与遍历记录一致。示例 orchid 有 240 个端口、四股、22 个交点、44 次到访、五张 A4 页。Poppler 检查 PDF 全五页均无位图对象。已打开真实 PDF 渲染和两张异种子主版预览自查。真纸、打样机色准与分色印刷未测试。

此版面限制在环形格及相邻边界折返。所得交点序列用于逐股核对，缺少有向交点的手性与拓扑等价判定。独立评审状态由批次记录维护。

## 三个参照

以下资料于 2026-12-02 实际阅读。没有把参照的软件运行或论文全文复现列为本项目成绩。

| 参照与阅读位置 | 在作品里落到何处 | 差距 |
| --- | --- | --- |
| Matthew Kaplan、Elaine Cohen，《Computer Generated Celtic Design》，2003，算法 1、图 1、§3.1–3.3。[作者论文 PDF](https://www.matt-kaplan.com/npr/knots/Knot_elec.pdf) | 分开构造线股、增加带宽、决定每个交点的覆盖次序，并给出全股可查的结果。 | 原作支持任意平面图、自由曲线和曲面造型，本作专注环形格纸上版式。 |
| Christopher Carlson，《Multi-Scale Truchet Patterns》，2018，第 1–2 页，Smith tile 与边缘端点。[Bridges 论文](https://archive.bridgesmathart.org/2018/bridges2018-39.pdf) | L/R 局部配对从边中点进入和离开，增设 X 与双边界，让连续纹样成为可交叉闭环。 | 采用单一分辨率瓦片，缺少跨尺寸的邻接与饰翼。 |
| Regina，《Knots and Links》，Text Codes 的 classical/oriented Gauss codes 段落。[Regina 手册](https://regina-normal.github.io/docs/links.html) | 用每次经过的编号和上穿、下穿记录读序；多股和零交点各自保留。 | 本册记录是绘图核对格式，尚无 Regina 的手性、图签名和结分类能力。 |

图形、蛾翼、所有示例瓦片、代码及导出作品均为本项目原创。参照仅用于理解方法，原论文、图版和程序未再分发。SVG 使用系统字体回退；示例 PDF 的字形经 Inkscape 转曲，来源为系统的 Nimbus Roman 与 DejaVu Sans Mono。没有嵌入字体文件或外部图片。项目源码与原创版画的使用须遵循仓库授权。

目录 `knot-reliquary--003c--p10`。项目负责人 P10。用于制作的工具为 Python 标准库、Inkscape 和 Poppler。双版预览使用 Pillow 裁切并排，源码与 CLI 无需 Pillow。
