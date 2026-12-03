# 方格航线

改变方格的边粘合，追踪一条直线首次回到原位的时刻。沿水平向右航行时，同一个局部起点放在方格 1 需走 2 个时间单位，放在方格 3 只需走 1 个。换成斜向，能在三张方格间走出另一条闭路。

![三格斜航，首段从方格 1 的内部驶出右边](evidence/desktop.png)

## 先穿哪条边？

直接用浏览器打开[六例离线对照](static/order-study.html)。探查同一张三格曲面、同一起始格和同一方向上，为什么仅仅互换 x、y 就会改变等待时间。选起点，再切换速度；下方图、逐段日志与证书都跟随所选行。可把任一例的证书下载后在自由设定界面继续探索。

| 从方格 2 出发 | 穿边顺序 | 同位方格序列 | 速度 (1,1) | 速度 (2,2) |
|---|---|---|---|---|
| (1/2,1/3) | R → U | 2 → 1 → 2 | 首返 2 | 首返 1 |
| (1/2,1/2) | 两边同时到达 | 首触 NE，顶点类 V1 | 首触 1/2 | 首触 1/4 |
| (1/3,1/2) | U → R | 2 → 2 | 首返 1 | 首返 1/2 |

前后两条边的作用次序决定基回合末的方格。对照曲面取 h=[1,3,2]、v=[2,3,1]。从方格 2 先 R 再 U，穿边经过 2→3→1；先 U 再 R，经过 2→3→2。第二种顺序一回合就返回。换成双倍速度只缩短每个回合的参数时间，箭头所经方格可逐段检查。两个闭返回合置换互为共轭，循环长度的总分布相同；固定标签 2 所属的循环可以不同。[六份完整证书](evidence/order-study.json) · [桌面图](evidence/study-desktop.png) · [小屏图](evidence/study-mobile.png)

## 动手航行

要求 Python 3.10 或更高版本，运行时仅用标准库。进入本项目目录，执行：

```sh
python3 voyage.py --serve 7416
```

打开 <http://127.0.0.1:7416/>。用「下一段」逐次穿边，或选择日志里的一行。右侧可改两行置换、起始方格、两个分数与整数速度。点击「发射航线」更新图和证书。端口被占用时可自行更改。Ctrl+C 关闭服务。

1. 选「水平长环」。基环面坐标在时刻 1 已重复。此时位于方格 2，须再走一圈才能回到方格 1。
2. 选「水平短环」。方格 3 的右边接回自身，首返时间为 1。
3. 选「三格斜航」。从方格 1 的 (1/2, 1/3) 出发，时刻 1/2 穿右边，2/3 穿上边。一回合的边词为 R U，同一局部位置的方格依次为 1 → 2 → 3 → 1。日志列出 7 段，首次返回时刻为 3。
4. 将 y 改成 1/2 再发射。时刻 1/2 同时到达两边，记录方格 1 的东北角 NE。展开「粘合与拓扑证书」，可看到构成这个顶点的 12 个角、锥角 6π、该分量的亏格 2。
5. 「下载证书」保存完整输入、拓扑与逐段记录。「打开 JSON」可重新载入下载的证书，或打开 [三格斜航输入](examples/three-square.json)。导入后根据其中的输入重新计算。

也可在终端运行：

```sh
python3 voyage.py examples/horizontal.json
python3 voyage.py examples/short-loop.json
python3 voyage.py examples/vertex.json
python3 voyage.py - < examples/three-square.json
```

已生成的[斜航完整证书](evidence/diagonal-flight.json)与[顶点证书](evidence/vertex-flight.json)可用文本编辑器打开。命令行接受七字段的原始输入对象，网页还识别带有 `input` 字段的证书。

## 输入与约定

```json
{"h":[2,1,3],"v":[3,2,1],"sheet":1,"x":"1/2","y":"1/3","dx":1,"dy":1}
```

方格从 1 编号。`h[i-1]` 表示从 i 格穿右边的目的格，`v[i-1]` 表示上边的目的格；左、下边使用相应逆置换。穿边保持沿边坐标。R U 表示先右、再上。x 向右增加，y 向上增加。分数必须以字符串提供，分子、分母限九位以内的十进制数字，起点严格在开方格内。`h,v` 须是同一编号集的置换，支持 1–24 格，速度是 −32 至 32 范围内的非零整数向量。CLI 对无效输入返回状态 2；服务返回 HTTP 400。支持非连通曲面。

时间是沿给定速度经过的参数时间。把方向从 (1,0) 改成 (2,0) 将所有时刻减半。首次触及**任一方格顶点**即停，含锥角恰为 2π 的标记普通点。角等价类属于给定粘合，日志标出的进入前角属于最后一张方格。本程序使用有理算术；图上的像素位置用浮点数绘制。输入排除边界起点、无理速度和曲边多边形。

## 计算与可证伪实验

给定速度 (dx,dy)，令 d = gcd(|dx|,|dy|)，(a,b) = (dx/d,dy/d)。本原整数向量的坐标同时回到原值（模 1），最早正时间是 1/d：若两项位移均为整数，Bézout 恒等式给出 dt 也是整数。沿展开平面上的一个本原回合计算所有格线交点，按精确分数时刻排序；同刻触及两条线便得到顶点。由于每回合的基环面轨迹相同，检查第一回合即能发现任何顶点事件。

无顶点时，同一条边词作用于所有方格，得到一个置换。起始格所在循环长 k，则首返恰为 k/d。证书的 `orbit` 仅列一次循环中的各格，末尾回到首项。每条 `segments` 记录在某一格内从哪个坐标、时刻走到哪个坐标、时刻，以及下一格。到达起点或顶点单列一个终止事件。

顶点通过四角并查集计算。每个含 n 格的连通分量有 n 面、2n 边，故 χ=V−n，g=1−χ/2。从每格的 SW 角依次过 L、D、R、U，绕同一顶点一圈；这一置换的每个循环对应一个顶点，循环长 k 对应锥角 2πk。返回普通固定点也计一个循环。代码逐分量交叉检查循环数与角等价类数。

| 试验 | 实际结果与适用范围 |
|---|---|
| 两种首返算法 | 5 种曲面 × 各起始格 × 3 个内部有理点 × 10 种正负、轴向和非本原速度，共 450 次。390 次闭返、60 次先触顶点。每次的全部事件、时间、所在格、终点坐标与独立局部积分一致。 |
| 只看基环面坐标的基线 | 在 390 次闭返中，117 次给出正确时刻，273 次提前；60 次顶点事件单列，不适用闭返基线。这是指定网格的计数，没有给曲面或方向定义随机分布。 |
| 只看方格号的反例 | 单格环面，(1/2,1/3) 向右。1/2 时穿边后已经位于同号方格，局部坐标却为 (0,1/3)；真正首返是 1。 |
| 顶点与交换子 | 另在 n≤3 的所有置换对、每一起始格、5 个速度下比较，并逐顶点核对 SW 方格集合和交换子循环。在普通点与三重分歧点分别检验四个来向。 |

[原始 450 行实验表](evidence/experiment.csv)含输入置换、坐标、速度、两算法的时间、事件数及基线结果。[主算法](src/voyages.py)用整格展开相交，[独立算法](tests/walker.py)在局部坐标下比较下一次碰横边与纵边的时长，并在每段内部直接寻找真正起点。局部算法不调用生产实现。

```sh
python3 -B tests/test_solver.py
python3 -B tests/v0.py > /tmp/square-voyages-v0.json
cmp evidence/v0.json /tmp/square-voyages-v0.json
python3 -B tests/experiment.py > /tmp/square-voyages-experiment.csv
cmp evidence/experiment.csv /tmp/square-voyages-experiment.csv
```

可选浏览器复验需 Python Playwright 和 Chromium。在另一个终端保持服务运行，执行 `python3 -B tests/browser.py http://127.0.0.1:7416 /tmp/square-voyages-shots`。脚本真实操作预设、逐段、键盘、拓扑展开、错误提交、下载和重开，并产生桌面和小屏截图。[小屏实测图](evidence/mobile.png)

## 对照资料

- **surface-dynamics 的 Square-tiled Surfaces 示例。** 文档以 `Origami("(1,2)", "(1,3)")` 展示右、上置换，读取 `r()`、`u()` 即得给定对换。本作将同一例子展开为三项的像列，保留显式固定点，逐格比较水平首返。原工具还支持特定层中的曲面枚举。 [示例原文](https://flatsurf.github.io/surface-dynamics/examples/square_tiled_surfaces.html)
- **sage-flatsurf 的 Straight Line Trajectories。** 文档以 `segment(i)` 查询多边形内的单段，并用 `flow`、`is_closed` 与 `is_saddle_connection` 区分整体行为。这里保留单段起终点和所在格，提供可重开的首触证书。内部起点到普通顶点的首触属于本项目自定的标记边界规则。 [轨迹 API 与例子](https://flatsurf.github.io/sage-flatsurf/geometry/straight_line_trajectory.html)
- **Anton Zorich《Flat Surfaces》印刷页 97–98。** 作者用环绕角点的置换交换子，把循环长度与锥点阶数加一对应，并特别指出连通性条件。本文从 SW 角开始绕行，按此标记约定列出每个顶点的完整角等价类，再逐连通分量应用 Euler 公式。 [讲义，见 p. 98](https://math.uchicago.edu/~masur/zorich_leshouches.pdf#page=98)
- **Python Fraction 文档。** 文档的 `Fraction(1.1)` 例显示先经过浮点数会改变精确值。程序接受形如 `"1/3"` 的字符串以比较穿边时刻；仅在绘图阶段转为浮点。 [标准库文档](https://docs.python.org/3/library/fractions.html)

图形、界面、代码及数值实验均为本项目生成，参考资料未随项目复制。历史上邻近的 hemisphere-topology 验证一般面网格的可定向性与亏格，mirror-folio 在边界反射；这里的直线沿边平移到另一张方格，逐格证实原状态首返。

## 轮次

- **V0**．建立独立精确步进器，验证六个端到端算例并保存逐事件结果。[六个原始日志](evidence/v0.json)
- **V1**．建立单回合穿边、方格置换、角等价类与逐分量拓扑双算；加入三格航线浏览器、证书重开、实验表与边界测试。实验覆盖上述确定性样本；界面接受的最大输入另有压力算例。两张实际截图由作者打开检查，首次小屏观察发现事件栏右侧需要横滑，调整了末列换行、轴字号和逐段按钮高度后重截。首轮独立发现见 [评审记录](reviews/)。[立项和设计方向](DESIGN.md)

- **V2**．复现首轮方法评审的故障注入，V1 会输出 450 条顶层时间为零、局部起点和目的格错误的记录。新校验器从输入重新积分，逐段核对 t₀、t₁、原格、出发与到达坐标、向量位移、事件、贴合后的目的格，并核对顶层时间、类型和终点。原故障在第一个数据行生成前被拒绝；14 种单字段破坏分别检验。450 行真实结果与 V1 逐字节一致。图中补上目的格入口，结果栏直接给出最终格和位置。390×844 视口选择日志第二行时，修改前作者复现图底 −219px，修改后为 +472px，图与段号均可见。[证书复核](tests/certificate.py) · [故障注入](tests/test_certificate.py) · [浏览器原始记录](evidence/v2-browser.txt)
- **V3**．原页面允许手工改七个字段，新增控制变量的 3×2 实验，把边词、同位格序列和倍速时刻并列。选一行即可检查先后两次穿边的精确时刻、回合末格、完整日志、角点和拓扑。六例由生产求解器生成，逐份与局部步进器及手算的两组置换核对。借鉴 surface-dynamics 的置换、sage-flatsurf 的逐段查询及 Zorich 的顶点循环，在同一证书中检查这三层的对应。三个起点使用同一曲面，不能由这一组例子估计一般曲面的周期分布。

- **V4**．方法终验发现篡改基周期为 0 时，V3 仍生成 450 行，390 次闭返全部被记为基线提前。校验器现在从原始七字段独立重建整份证书。以 gcd 复算本原方向与基周期，从局部步进日志的第一个基周期读出穿边词。各方格分别发射，读取第一个基周期末所处方格，组成单回合置换；再从起始格逐个读取整数基周期末的方格，得到完整轨道。遇到顶点时检验词的已走前缀和空的单回合置换、轨道。
  
  拓扑的复核从每个尚未访问的角顺着接缝绕行一周，独立列出全部角标签、角度和西南角交换子循环。由方格与顶点的关联图求连通分量，通过环绕次数求分歧阶数、Euler 特征和亏格。严格比较每个字段和 JSON 类型。实验把原始输入另存一份供核对。
  
  原终验中的全局基周期故障在第一行数据输出前被拒绝。另有 19 组变异覆盖非本原速度、闭返边词与置换、顶点前缀和空轨道、角点/分量的拓扑字段、类型及多余字段。每组均在第一份受影响的证书处停止。正确样本的 450 行 CSV 逐字节相同，117 次基线正确、273 次基线提前、60 次顶点。[V4 验证器](tests/certificate.py) · [20 组故障注入记录](evidence/v4-field-audit.txt)

### 分轮复验

以下命令从项目目录执行。第一组验证 V2 的数据生成，第二组验证 V3 的六个算例、原始证书及自包含展品。

```sh
python3 -B tests/test_certificate.py
python3 -B tests/experiment.py > /tmp/square-voyages-v2.csv
cmp /tmp/square-voyages-v2.csv evidence/experiment.csv

python3 -B tests/test_study.py
python3 -B study.py > /tmp/square-voyages-six.json
cmp /tmp/square-voyages-six.json evidence/order-study.json
python3 -B study.py --html > /tmp/square-voyages-order.html
cmp /tmp/square-voyages-order.html static/order-study.html

python3 -B tests/audit_v4.py > /tmp/square-voyages-fields.txt
cmp /tmp/square-voyages-fields.txt evidence/v4-field-audit.txt
```

启动自由设定服务后，小屏回看可用 `python3 -B reviews/systems_browser.py http://127.0.0.1:7416` 独立重走。V3 交互可用 `python3 -B tests/study_browser.py http://127.0.0.1:7416 /tmp/square-voyages-study-shots` 复跑。桌面端从常规入口点击进入对照，移动端断网后将独立 HTML 文件内容载入 Chromium，六种状态、逐段回看、实际下载、横向溢出和外部请求数均已核对。当前托管 Chromium 限制直接导航到 file://，离线文件按字节载入的路径与本地双击打开有此差异。[浏览器验证输出](evidence/v3-browser.txt)
