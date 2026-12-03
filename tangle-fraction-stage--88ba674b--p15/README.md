# 四人两绳的分数舞台

四名学生分别握住两条绳的四个端点，第五名学生负责指挥。先让四人按口令换位、转位，然后只给第五人一个分数。他可以叫出一组全为正向的口令，使两条绳回到可以整理成水平的状态。

直接打印 [四人舞步图谱，A4 三页](examples/dance.pdf) 和 [第五人的指挥卡，A4 一页](examples/blind-half.pdf)。想让学生自己猜算术规则，可以打开 [留空分数的学生图谱](examples/student.html)。全部是离线材料。

## 开始一轮

场地俯视图如下。方位写在地上，字母标在人的胸前。A、D 握同一条绳，B、C 握另一条绳。两绳起始时水平放置。

~~~text
左上 NW · A ───────── D · NE 右上
左下 SW · B ───────── C · SE 右下
~~~

1. 四人依次听 **S、S、R、S**。每次 S 都由当时在右上的人举绳跨过右下的人，两人互换站位。每次 R 都由四人带两绳整体逆时针转 90°。旧的右上移到左上。图谱的粗连续线在上方，从断口经过的绳在下方。
2. 四人做完第四步后，合上图谱。第五人只看分数 **1/2**。把指挥卡交给第五人，或在新的终端执行 `python3 stage.py solve 1/2`。
3. 第五人喊出 **R、S、S**。依次读到 −2/1、−1/1、0/1 后喊停。四人把端点固定在当时的站位，轻轻整理绳圈。拿出教师核对页，观察五处交叉怎样与已经整理好的水平标准代表对应。
4. 换另一组学生持绳。打开学生图谱，先填每步分数，再与逐步演算对照。也可试单独一次 R，或比较 R 与 RS 的原始图。两者都是无穷，RS 多一次同绳自交。

未组织真人课堂测试。图示呈现每步之后保留交叉的平面投影，实物绳子的松紧和自然下垂由持绳者掌握。

## 离线命令

Python 3.10 或以上，核心演算、SVG、HTML 和 JSON 导出只使用标准库。在本目录执行。文件名可自行替换。

~~~sh
python3 stage.py replay "SWAP SWAP ROTATE SWAP"
python3 stage.py solve 1/2 --card half-card.html --model half.svg
python3 stage.py replay SSRSRSS --json dance.json --sheet dance.html --svg final.svg
python3 stage.py check dance.json
python3 stage.py compare SSRSRSS empty
python3 stage.py compare S R
python3 stage.py replay RR
python3 stage.py solve -3/2
python3 stage.py solve inf
python3 stage.py replay SSRS --hide-values --sheet student.html
~~~

| 命令 | 可以核对什么 |
| --- | --- |
| `replay` | 从水平零态逐步列出分数、四个站位所对应的持绳者、当步新增交叉的上下者。完整图谱含每一步的图和终场标准代表。SVG 保留原始交叉。 |
| `solve` | 唯一必需输入是整数、分数或无穷。指挥卡只有接下来的正向口令与分数。`--model` 另画这个分数的标准代表。 |
| `compare` | 比较两个舞步在固定方位端点意义下的有理缠结，同时列出各自原图的交叉数。人物、材质、颜色都是观察标记。 |
| `check` | 从保存的口令重新生成每条记录，逐项核对分数、站位和交叉者。可以直接重开 [示例记录](examples/dance.json)。 |

在浏览器打开生成的 HTML 后使用“打印”保存 PDF，纸型选 A4，关闭浏览器附加页眉页脚。HTML 内嵌绳图，不需服务或外部字体下载。预制 PDF 使用 Noto CJK 字体排印。独立 SVG 可以放大查看。[五处交叉的零态原图](examples/after-stop.svg) · [1/2 的标准代表](examples/half.svg)

口令串支持 S/R 简写、小写和带空格的完整英文，空串或 `empty` 为水平零态。`inf`、`∞` 或任意非零分子除以零均规约为 1/0。0/0 会报错。解缠及复演单次可用 1024 步，分步投影图谱限 32 步。较长记录可只导出 SVG 与 JSON，放大查看端点。输入错误的退出码为 2。等价比较的两种结论均为正常结果，退出码为 0。

## 分数怎样指挥绳子

始终存储整数对 (p,q)，除以最大公因数，有限值取 q 为正，零统一为 (0,1)，无穷为 (1,0)。S 将它变为 (p+q,q)，R 变为 (−q,p)。连续两次 R 的分数回到起点，但持绳者移动了半圈。该差异可在 `replay RR` 的站位栏看到。

为解缠，遇到无穷时喊一次 R。遇到负分数时重复喊 S，直到非负。遇到正数 p/q 时喊 R，再喊足够次数的 S，使分数达到 r/p，其中 r 是大于等于零、小于 p 的整数。只要还需继续，下一轮的正分子便严格减小，因此有限步后到零。这个过程只读起始分数。它未承诺步数最少。

投影构造另存每次操作的几何。S 在右侧加一个通道，加入同一点交会的两条对角线路径，把下穿路线的中心截开。R 旋转既有线段、交叉坐标和站位，同时保留原来的上下次序。即使某次变换对分数无影响，交叉仍被记下。

标准代表从 |p/q| 的常规有限简单连分数重建。倒读系数，每层之间转一次，再按层的奇偶和起始符号添加正或负扭转。负扭转仅用于绘制这种标准图，图中的下方持绳者上跨。两图分别从初态标记绳色和人名。数学分类固定四个边界位置，忽略临时人员标记。范围限由上述口令生成的有理缠结。

## 依据与差异

- James Tanton 的讲义第 2–3 页说明了右侧上下交换、全体逆时针旋转以及按分数正负发令。本讲义在同一约定下给出可打印的演出记录，并单独处理零与无穷的往返。[Understanding Rational Tangles](https://reuf.aimath.org/assets/session-materials/JTantonRationalTangles.pdf#page=2)
- Kauffman 与 Lambropoulou 通过标准交替图和整染色给出有理缠结分类证明。这里用相同分数判定固定边界位置下的等价，另用整数染色核查实际记录的穿越方向。[On the classification of rational tangles](https://arxiv.org/abs/math/0311499)
- reSolve 的八年级教学序列让学生实验两种动作并推断所代表的运算。留空图谱让持绳者先记录猜想，教师可以单独打印答案。[Rational Tangles](https://resolve.edu.au/v84-sequences/rational-tangles)

历史参照 Knotfolio 从 Artin 辫字回退原始舞步。这里的指挥者仅凭分数即可解固定四端点的有理缠结。代码、绳图、示例舞步、中文图卡和合成测试数据均为本项目自制。三项外部参照仅作方法来源，未转载其插图、讲义或课包。预制 PDF 的字体子集来自系统的开源 Noto CJK，遵循 SIL Open Font License 1.1。

## 阶段与验收

| 阶段 | 目标与实作 | 运行结果与边界 |
| --- | --- | --- |
| V0 | 先验证两个算术动作、解缠策略和射影符号。用独立的整矩阵乘积检查全部长 0 至 8 的二元词。 | 511 份逐一一致，511 份续上各自的正向解缠词均回零。`SSRS` 检出 S 反向及 R 倒数漏负号两种故障。保留[原始输出](evidence/v0.txt)。此阶段仅做演算。 |
| V1 | 将分数与端点身份分开，逐步保留上下交叉，加入规范投影、盲发卡、等价比较、保存复演与学生版图谱。 | 七项测试覆盖 511 份投影整数染色、已知算例、正负和无穷、不同投影、篡改记录及容量错误。实际打开 SVG，查看两份 PDF 的所有页面。保留[命令输出](evidence/demo.txt)与[校验记录](evidence/v1.txt)。 |

~~~sh
python3 probe.py
python3 -m unittest -v test_stage
python3 stage.py check examples/dance.json
~~~

独立复核重点是交换方向、整体旋转后人的位置、同绳自交，以及把最后的五处交叉与水平代表清楚区分。此处记录作者验证，独立评审和实物教学反馈另行记录。
