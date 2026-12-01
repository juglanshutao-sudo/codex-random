# 色池试织 · Pooling Swatch

量出循环段染纱中每段颜色的长度，输入试织时每针的平均耗线，找出能使相邻行色块对齐的起针数。可保存逐针 CSV、可打印的 SVG 核对图与能重算的项目文件。平织与圈织均从织物正面看图。

[查看一张实际导出的 37 针试织图](evidence/heather-chart.svg) · [查看样片的逐针结果](evidence/heather-cells.csv) · [参照、样本与需求依据](docs/research.md)

## 从一个真实色序开始

需要 Python 3.10 或以上版本，全部运算在本地完成，无需安装软件包。进入本目录后运行以下命令。

~~~bash
python3 pooling.py plan examples/purple-green.json
python3 pooling.py plan examples/heather.json --format json -o my-swatch.json
python3 pooling.py open my-swatch.json --format svg -o chart.svg
python3 pooling.py open my-swatch.json --format csv -o stitches.csv
python3 pooling.py plan examples/heather.json --width 35
~~~

首个示例使用一位编织者公布的紫色 34 针、绿色 34 针的实测平均值，以一个试样针耗线为单位。133–139 针中，圈织 136 针时 16 行的同列颜色全部对齐。另一个示例 Heather 使用自拟的厘米数与重复出现的颜色，演示边界跨针和松紧变化。选项 --width 可指定另一个候选宽度。重新打开 JSON 会按保存的设计重算并检查排名。将输出写入已有文件需加 --force。[紫绿样本来源](https://quiteayarnblog.com/2020/06/21/planned-pooling-party/)

## 量线与填表

复制一个示例，用自己的数值编辑 JSON。参数都显式给出。

| 字段 | 实际操作 |
| --- | --- |
| palette、runs | 用单个大写字母表示颜色，给名称和十六进制色值。按线的前进方向测量完整重复周期，记录每个连续色段。相同颜色可以在周期中出现多次。 |
| unit | 所有长度统一用厘米 cm、英寸 in，或校准试样的等效针数 st。使用每色平均针数时令试样耗线和针数均为 1。 |
| swatch | 按实际针法织一段，标记线段两端，拆下测量其长度 length，填入其中针数 stitches。这两值的比为每针耗线。 |
| first_offset | 第一行第一针开始时，从第一色段起点已经用掉的线长，包含实际起针造成的偏移。可改用废线起针，再从已知色段开始。 |
| between_rows | 每行结束至下一行第一针之间额外用掉的线长。没有单独测得额外用线时填 0。 |
| mode、first_from | 选择 flat 或 round。从正面看，第一针位于 left 或 right。平织往返，圈织沿固定方向越过同一条接缝。 |
| rows、widths | 试织 2–200 行，连续搜索 2–400 针之间的一个闭区间。工作量超 400 万针情景时缩窄区间。 |
| shift | 上一行的颜色期望在下一行移到哪一列。0 对齐，+1 表示向图的右侧移一列。圈织越过接缝，平织只比较重叠列。 |
| variation_pct | 例如 1.5，会重算每针用线统一减少 1.5%、由小样得到的原值和增加 1.5% 这三个情景。 |

## 读图核对

表内比率为有对应关系的相邻行针位中，中心颜色相同的比例。先按三个情景中最低的比例排名，再按原始小样的比例，仍相同则取较窄宽度。±百分比描绘的是三个固定情景，不能当作整个区间的误差保证。针数、试织行数和起点都会影响排名。

图底为第 1 行，CSV 的列从织物左侧数起，stitch_in_work_order 则指这行实际织到的第几针。每针用其耗线区间的中点决定主色，遇到恰好位于中点的分界取线前进方向的新色。斜线标记针内真实跨色，边界刚好位于两针之间时不标。黑点表示至少一个松紧情景改变了该针的中心颜色。先对照第 1 行检查起点，再用第 2 至 4 行观察偏移。

Heather 样本最低情景匹配率仅 27.03%，即使搜索出来的最优宽度也很难形成整齐的纵向色柱。方案使用平均耗线与固定染段周期。圈织螺旋在接缝处的实际高度差、随机染长波动及逐针主动调松紧需用实物观察。[工艺讲义与试织记录](docs/research.md)

## 用已织出的几针校准耗线

在织物正面认出几个针位的中心色，用 CSV 填入行号、从左数的列号和色码。将它们与当时实际使用的方案核对。

~~~bash
python3 pooling.py fit my-swatch.json examples/heather-observations.csv
python3 pooling.py fit my-swatch.json examples/heather-observations.csv --format json -o fit.json
~~~

随附十二个示例观察来自耗线固定为 1.72 cm/针的**模拟试样**。原计划按 1.71 cm/针预测，十二处中只符合六处。保持起点、颜色周期和转行耗线固定，十二处全部吻合的范围为每针 1.71987 至 1.72115 cm 左右。JSON 提供精确分数和上端点是否计入。多段区间表示这些观察容许多种松紧；空集时会指出按文件行序加入哪处观察后出现矛盾。可以先检查该针的行列、中心色与起始色段。

fit 在设定的耗线区间内按色界求交集，覆盖连续的中间值。它适用于整片维持相近耗线的试样。单针同时混色时应把握好中心色，难以判断的针位可换成附近清楚的一针。[观察文件](examples/heather-observations.csv) · [示例精确结果](evidence/heather-fit.json)

## 验证与版本

~~~bash
python3 -B evidence/v0.py
python3 -B -m unittest -v test_pooling
~~~

[版本与核验记录](docs/stages.md) · [立项约定](docs/brief.md) · [源码](pooling.py) · [测试](test_pooling.py)。代码、示意色值与 SVG 由本批次生成，外部文献用于验证工艺和复算公开数字，未引入第三方源码或图像。
