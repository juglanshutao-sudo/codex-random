# 三尺列线图 · Line of Three

把直尺搭在两个已知值上，读取它与中尺的交点。这套离线排印工具为数学教师和图表作者生成有物理尺寸的列线图、练习卡和逐段读数误差表。每份 PDF 的第一页是图版，第二页可填写答案。

| 印样 | 已知量与读数 | 纸幅 | 小试 |
|---|---|---|---|
| [Ink on paper · 油墨湿膜](demo/ink/edition.pdf) | 印刷面积 × 湿膜厚度 → 湿膜体积。1 m² × 1 µm = 1 mL | 210 × 297 mm | 连左尺 4 和右尺 5，中尺读 20 mL |
| [The focus bench · 对焦台](demo/focus/edition.pdf) | 正实物距、像距 → 薄透镜焦距 | 216 × 279 mm | 连 48 和 24，中尺读 16 cm |
| [The trim table · 裁纸台](demo/trim/edition.pdf) | 主片宽 + 折片宽 + 固定 2 cm → 总裁宽 | 180 × 250 mm | 连 14 和 6，中尺读 22 cm |

![印刷面积与湿膜厚度图版](demo/ink/preview-1.png)

打印时选 PDF 的实际尺寸或 100%，先量页脚标定条两端刻线中心，应为 100 mm。短刻线将相邻两条数字标注之间的**数值差**等分。例如，两标注间有三条短线，间隔值为数值差的四分之一。题卡上的小图给出落尺方式。每款还有可编辑的 SVG 文件。

## 从一张纸试起

项目根目录中运行以下命令。生成 SVG、查询和数值测试使用 Python 3.9+ 标准库。导出 PDF/PNG 另需 Inkscape、Poppler 的 pdfunite 和 pdftoppm，字型使用 DejaVu Serif、Sans 与 Sans Mono。示例 PDF 的字形已经转为路径。

```bash
python press.py build examples/ink.json /tmp/ink-proof
python press.py read /tmp/ink-proof/plate.svg 4 5
python render.py /tmp/ink-proof
python -m unittest discover -s tests -v
python verify.py /tmp/probes.csv
```

对新规格使用独立输出目录。每次修改规格后先运行 build，再运行 render 刷新 PDF 和两张图片。可直接查看 [油墨图版校样](demo/ink/proof.md)。在 4 m² 和 5 µm 的落点，两外轴分别按 ±0.35、±0.55 mm 放置，中心读数 20 mL，纸上可覆盖 19.729–20.275 mL。在 24 m² 和 12 µm 处，真值 288 mL 已超出中心尺的 200 mL 上限。

| 产物 | 用途 |
|---|---|
| plate.svg、practice.svg | 物理尺寸图版与附答案的校准题卡 |
| proof.md、report.json | 连续难读区间、校准题读数和每个交点的四个误差极端 |
| segments.csv | 每两条真实刻线之间的净轴向距离、最大可见偏移、是否超过目标、是否可能越界和最近刻线取整误差 |
| layouts.csv | 各候选中轴横向位置、共同纵向比例和最大变换项误差，含居中版基线 |

## 编写一张新图

复制 [油墨规格](examples/ink.json)。纸上从左至右排 A、C、B，计算条件为 F(A) + G(B) + H(C) = 0。三个变量可以用不同的变换。每项包含 name、unit、kind、gain、offset、domain。formula 是作者填写的印刷题面，运算依据在 axes。

| kind | 函数 | 定义域 |
|---|---|---|
| identity | x | gain = 1，offset = 0 |
| affine | gain × x + offset | 有界严格递增的端点对，gain 可以为负 |
| log | gain × ln(x) + offset | x > 0 |
| reciprocal | gain / x + offset | 全正或全负，端点与区间内部避开零 |

paper_mm 为 [宽, 高]，宽 170–420 mm，高 235–500 mm。min_tick_mm 限定相邻刻线中心的距离（0.7–6 mm）。contact_mm 是两外尺的轴向接触公差 [A, B]（每项 0–3 mm）。target_abs 是输出值单位下的正误差目标，checks 包含 1–8 组输入轴内的落点。端部也可作为检验点。程序校验有限实数、已知字段、定义域和数值分辨率。各域端点、增益和截距绝对值上限 10⁷，增益绝对值至少 10⁻⁸。极窄数值域、接近奇点的端点或不足 6 mm 的单轴尺身会报错。

面积和厚度的乘法由三个 log 项实现。薄透镜例用三个 reciprocal 项，真实切裁例展示了带截距的 affine 项。测试还组合了递减对数、负分支倒数和不同增益的中心尺。

## 几何与误差

设 t 为从左轴到中轴的水平位置占比，k 为每变换单位占据的毫米数。使用向上的纸面坐标，先从 F、G 中分别减去各自最小值。对左轴乘 k/(1−t)，右轴乘 k/t，再将中轴上的 −H−min F−min G 乘 k。两外尺的平移 u、v 在中轴形成 (1−t)u + tv。这样连线在中轴取得的坐标恰对应 F + G = −H。

对 t = 0.25, 0.26, …, 0.75 枚举，要求每两个相邻轴水平距离至少 33 mm。给定 t，外尺满幅、输出尺与全体可达和的联合跨度共同约束 k。程序取可容纳三尺的最大 k，再按 ((1−t)δA + tδB)/k 最小选版。它在有限的候选位置与给定设计空间内工作。纸宽、纸高、尺段及两端公差都可能影响优选结果。[几何实现](model.py)

独立读数器重新打开 SVG，从绘出的每条刻线读取 x、y，从长刻线旁的文本读取数字，按相邻标注间短线的数量恢复其值。在变换坐标中定位两外点，使用直线交点公式取得中点 y，再在中尺相邻标注之间二分反解。制图比例、内部原点与隐藏的 data-value 属性均不参加这个过程。[独立读数器](reread.py)

中心点越界时 read 为 null。只要四个极限围成的区间仍部分落在尺内，on_scale_interval 可以有值。edge 表示中心在尺内且部分偏移越过端部。segments.csv 对每段的端点与端部截断转折点计算最大偏移，本项目三类基础变换的逆斜率绝对值在单一分支上单调。nearest_tick_rounding_abs 给出按纸面距离舍入到最近刻线时的单独误差。

油墨图中轴位于 36% 处，单位变换项误差为 0.01364，居中方案为 0.01857。在 72–200 mL 这一组连续刻段内，每段至少有部分位置超出 ±1 mL 目标。190–200 mL 一段的最大尺内偏移约 2.709 mL。报告采用标称纸面尺寸和声明的沿轴误差，实际打印缩放、纸张变形、尺边厚度、目视插值和人手抖动需要实物校准。湿膜用量演示采用均匀膜厚；损耗、渗透、干燥及工艺配方应另行计量。

## 证据与阶段

- [V0 预设假设及判据](evidence/v0/hypothesis.md) 和 [实际探针输出](evidence/v0/observed.txt)。不等距对数尺中，按真实横坐标读 12；误用算术中点会读到 14.1311。
- [V1 校验记录](evidence/v1/verification.md)、[900 组原始落点](evidence/v1/probes.csv) 和 [10 项测试输出](evidence/v1/tests.txt)。三款纸幅的 PDF 均已渲染、开图检查，并测量导出标定线。
- [需求证据和三份公开参照](references.md)。[V1 印样与源码冻结清单](evidence/v1/SHA256SUMS) 对应评审基线 64072b47f409a002e7ac73d4ffcfe9712067b2b7。

## 修订校样

V2 修复大偏移窄值域的题卡和文字读数，新增静态 SVG 可见性核对。[修复记录与大数印样](evidence/v2/changes.md)。read 的输入应为本项目的静态版式，支持改动刻线坐标与可见数字。关闭的尺层、透明笔画、CSS、蒙版和变换等编辑会明确报错。

## 从读数目标反推落尺公差

印刷用量图要在 80–150 mL 范围内读到 ±1 mL，两端沿轴放置直尺时可以偏多少？V3 的 budget 命令直接读取已导出的图版，为选定的连续输出范围生成一页控制卡。第一张图展示同时可用的 A/B 公差组合，下方的横向 100 mm 与纵向 20 mm 线段供实印核尺。[可打印公差控制卡](demo/ink/budget/budget.pdf) · [原始结果](demo/ink/budget/budget.json)

```sh
python press.py budget demo/ink/plate.svg 80 150 1 /tmp/press-budget
python render.py --budget /tmp/press-budget
python evidence/v3/check.py
```

在该范围内，给中尺留 **0.2049 mm** 双向轴向余量即可保证目标。两外尺的合成公差为 0.64δA + 0.36δB。原定 ±0.35 和 ±0.55 mm 合计 0.422 mm，超出预算。若 B 仍取 ±0.55 mm，控制卡给出 A 可用 ±0.01079 mm；若要保留 A 的 ±0.35 mm，仅这一端对中轴的贡献已超过预算。按原定公差在 150 mL 附近落尺，独立解析计算得最大偏移约 2.060 mL。

命令覆盖任意本项目变换，要求所选中心范围的每个值都能由两个外尺读到。对包含终端的范围，双侧且始终落在纸上的公差上限为零。接触模型只计两外尺沿轴偏差、假定中心连续插读。保守斜率下界可能留有余量。粗刻度取整另见 segments.csv，实体纸张的实际精度依赖打印和读尺操作。

[反算原理与逐项复核](evidence/v3/verification.md) · [V2 源码快照](evidence/v2/source.tar.gz) · [V3 冻结清单](evidence/v3/SHA256SUMS)

## 编辑 SVG 后再读尺

V4 会查找每个可见数码实际邻接的长刻线。同一尺内可以重新分组或调整 XML 顺序，也可以连同数码一起移动刻线。移动中尺会改变实际交会值。两条标数互换导致纸面刻度失序时，read 与 budget 都会给出原因并退出。两份可编辑 SVG、实渲 PDF 和对应的命令结果见[编辑图版复核](evidence/v4/verification.md)。
