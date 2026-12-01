# Turtle Stack

在一个字形的同一条轮廓里改变矩阵，哪一个控制点会跟着移动？写一段小型绘图程序，输出可以直接打开的 SVG，然后停在一条指令上，查看局部坐标、设备坐标和每次变换的源码行。

![解释器生成的六瓣印花，经 Inkscape 渲染](evidence/iris.png)

## 第一个断点

使用 Python 3.10+ 标准库。以下命令从本目录运行。

```sh
python turtle_stack.py run examples/order.tstk --format steps
python turtle_stack.py explain examples/order.trace.json --step 7 --point 10 10
python turtle_stack.py replay examples/order.trace.json --step 7 -o partial.svg
python turtle_stack.py run examples/iris.tstk -o flower.svg
python verify.py
```

第 7 步是源码第 8 行的 `L 10 10`。先前第 3 行设置平移 `(20,20)`，第 7 行追加缩放 `(2,1)`，这个端点落在 `(40,30)`。执行第 8 步的 `pop` 后，相同的探针落在 `(30,30)`。早先的线段保留设备坐标。用浏览器或矢量编辑器打开 partial.svg，即可看到该时刻的路径。

## 保存、重开与查询

| 操作 | 命令 |
| --- | --- |
| 保存含源码的轨迹 | `python turtle_stack.py run examples/iris.tstk --format trace -o flower.json` |
| 重开并导出每段的设备坐标 | `python turtle_stack.py replay flower.json --format paths` |
| 枚举展开后的执行步、源码行与调用栈 | `python turtle_stack.py replay flower.json --format steps` |
| 解释指定执行步与任意局部点 | `python turtle_stack.py explain flower.json --step 20 --point 0 -17` |
| 输出到文件 | 各命令使用 `-o 文件名`，默认使用标准输出。输入 `-` 表示标准输入。 |

轨迹包含源文件文本、其 UTF-8 SHA-256、每步操作数、当前矩阵、活动矩阵来源步骤、显式栈深度、由外到内的调用行和新产生的设备路径段。重开时重新解析、执行并逐项比对。坐标记录遭改写会返回错误。这个检查验证内部一致性，不能证明文件作者身份。SVG 和 JSON 先计算完成，再以同目录临时文件替换目标。语法和运行错误返回状态码 2，诊断给出行号和适用的调用链。

## 从 SVG 坐标反查与测量

```sh
python turtle_stack.py explain examples/inverse.trace.json --step 7 --device-point -5 9
python turtle_stack.py explain examples/inverse.trace.json --step 14 --device-point -5 11
python turtle_stack.py run examples/arch.tstk --format bounds
python turtle_stack.py replay examples/iris.trace.json --format bounds --step 40
```

镜像样例的第 7 步把设备点 `(-5,9)` 还原为局部点 `(1,4)`。第 14 步横轴已折叠，设备点 `(-5,11)` 的原像是 `(0,4) + t(1,0)`；把设备 y 改为 10 就无解。第 17 步恢复了父矩阵，设备点 `(-5,9)` 此时对应 `(-2,12)`。输出同时带有矩阵和来源行，可区分同一位置在不同执行时刻的含义。

`device_probe.rank` 指线性部分的秩。`preimage` 取 `point`、`line`、`plane` 或 `empty`。原像直线由 `anchor + t × direction` 表示，整个平面意味着矩阵把所有局部点压到同一设备点。探针用有理数对**轨迹中实际储存的二进制浮点系数和输入点**求秩与像空间成员关系。传入近似坐标时不会自动吸附至一条近邻直线。结果坐标在 ±10¹² 内以 JSON 数值返回，超界采用精确有理数字符串；`local_in_range` 标出唯一解能否作为源程序坐标。

`bounds` 给出每条路径及其并集的 `geometry_box`（曲线几何）和 `control_box`（包含控制点），顺序都是 `[xmin,ymin,xmax,ymax]`。拱形样例两个控制点在设备 y=15，曲线最高点实际为 y=30。该点所属指令在源码第 6 行，执行步 5，参数 t=0.5。每个方向的极值均保留对应步号，可接着用 `explain` 查矩阵。实现对二、三次曲线求导数的区间内零点，利用 de Casteljau 求值；同值取最先遇到的候选。统计对象是设备空间中已绘出的几何中心线，包含零长线段，忽略孤立移动、描边扩张、画布裁切和填充可见性。没有已绘线段的前缀返回 `null`。

## 语言

每行一条指令，`//` 后为注释。名字由 ASCII 字母或下划线开头，后续可含数字、短横线；最多 64 字符。数值支持小数和十进制指数。SVG 的 x 轴向右、y 轴向下，画布和描边均按设备单位计量。

| 指令 | 含义 |
| --- | --- |
| `canvas w h` | 主流程第一条指令且只出现一次，宽高为正 |
| `translate dx dy`、`scale sx sy`、`rotate degrees` | 追加局部变换。正角从 +x 转向 +y |
| `matrix a b c d e f` | 追加任意二维仿射矩阵，可表达斜切、镜像和投影到直线 |
| `push`、`pop` | 保存或恢复矩阵及其来源。在同一调用层内配平 |
| `def name` ⋯ `done`、`use name` | 顶层定义可复用片段，允许前向引用。调用继承矩阵，返回后恢复。可嵌套调用，禁止递归 |
| `path name fill stroke width`、`end` | 开始或结束轮廓组。颜色支持 `#rrggbb` 与 `none`，线宽非负，填充采用 evenodd。重用名字可生成多个图层 |
| `M x y`、`L x y` | 绝对局部坐标的移动、连线。每条路径先移动 |
| `Q cx cy x y`、`C x1 y1 x2 y2 x y` | 二次、三次 Bézier，控制点和终点按该指令当时的矩阵换算 |
| `Z` | 闭合至本子路径最近一个 `M` 的设备坐标，可继续移动或连线 |

局部点的设备位置为 `(a*x+c*y+e, b*x+d*y+f)`。用列向量，追加变换时执行 `CTM = CTM × new`。坐标只在写入路径时换算一次。栈与片段返回只恢复矩阵，路径构造状态由调用者和片段共享，因此可把一段曲线拆成多个片段。每次调用产生独立的 `use` 与 `return` 执行步，轨迹的 `depth` 仅统计显式 push。`explain` 的 `transforms` 由最早至最新列出仍生效的变换。

源文件上限 256 KiB，执行上限 12,000 步，显式栈与片段调用各限 64 层。数值及设备坐标绝对值上限为 10¹²。支持奇异矩阵；乘法和一般旋转采用 Python 浮点数，直角旋转用精确系数。轨迹逐值校验要求重算浮点结果一致。此语言面向独立二维轮廓，目前没有字体文件读写、字号提示、渐变、弧段与相对指令。

## 用途与参照

2026-12-01 查阅了以下公开工作流程。fontTools 文档给出了将字体中的字形画入 RecordingPen、读取动作并送入另一个 pen 的操作，FreeType 教程展示复制字形后施加不同矩阵再按变换后边界裁切的流程。两者直接支持“观察同一轮廓的不同变换”这一教学情境。用来源链缩短手算检查时间是本项目设计目标，尚未测量学员用时。

| 实际查阅或运行 | 采用的具体能力 | 差距 |
| --- | --- | --- |
| [fontTools TransformPen](https://fonttools.readthedocs.io/en/latest/pens/transformPen.html) 与 [RecordingPen](https://fonttools.readthedocs.io/en/latest/pens/recordingPen.html)，另实际运行 4.61.1 的 Transform | 逐控制点仿射映射、录制与重播。附带数值对照 | fontTools 可读真实字体并分解复合字形；这里输入为教学语言 |
| [Cairo Transformations](https://www.cairographics.org/manual/cairo-Transformations.html)，读 translate、rotate、user_to_device 和 distance 函数契约 | 追加局部变换、对点双向探测，奇异时给出原像集合 | Cairo 另有向量空间查询与完整绘图后端 |
| [FreeType Tutorial II §2b–c、§5b](https://freetype.org/freetype2/docs/tutorial/step2.html)，读变换副本与边界计算示例 | 同一片段多次实例化，对照控制盒与含曲线内部极值的几何盒 | FreeType 提供字体的度量、定点精度与像素对齐 |
| [W3C SVG 2 §9.3](https://www.w3.org/TR/SVG2/paths.html#PathData)，读路径、子路径和 Bézier 定义 | 导出 M/L/Q/C/Z，原样保留曲线和孔洞；Inkscape 1.4 实际打开并栅格化样例 | SVG 还支持更多命令、样式和绘制语义 |

## 交付与验证

实现、六瓣印花和坐标样例均为本项目原创。项目采用 MIT 许可证。运行时只需 Python；可选的 V0 对照需 fontTools，重新渲染展示图需 Inkscape。工具并未随项目分发。

- [输入样例](examples/iris.tstk)、[可编辑 SVG](examples/iris.svg)、[完整轨迹](examples/iris.trace.json)。
- [迭代与验收](evidence/stages.md)、[V3 端到端与回归原始输出](evidence/v3.txt)、[逆探针样例](evidence/v2.txt)、[255 条独立实现数值对照](evidence/bounds-oracle.csv)、[矩阵原型对照](evidence/v0.txt)、[本机编译计时](evidence/performance-v1.txt)。
- 确定性复验使用 `python verify.py`，比较两个真实输入的编译和重播、固定导出、手推坐标、层级恢复和错误处理。附带的矩阵原型可用 `python -m evidence.v0_probe` 重跑。安装 fontTools 4.61.1 后运行 `python -m evidence.bounds_oracle` 可输出完整逐轮廓对照 CSV。

## 本批独立验收

已验证源码版本 [`03d16920f1`](https://github.com/juglanshutao-sudo/codex-random/tree/03d16920f161fa5c38bfda3fa941b634b4f0b5ef/turtle-stack--b7f31--p12)。独立审查记录见 [P12-p08](../_lab/batches/20261201-b7f31/reviews/P12-p08.md)、[P12-root](../_lab/batches/20261201-b7f31/reviews/P12-root.md)。
