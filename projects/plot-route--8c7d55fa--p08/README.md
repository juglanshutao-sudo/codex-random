# 落笔路书

给程序生成线稿的绘图仪作者使用。把每支笔的折线、笔宽和笔向锁交给命令行工具，即可取得按新顺序排列的 SVG，以及每次抬笔从哪里移到哪里的毫米账单。输入稿与成品分别保留，可随时回放、核对。

这张 148 × 100 毫米的双笔原创海岸明信片含 15 笔，第一支笔排等深线，第二支笔画测量标记。虚线表示空移。允许排线换向，锁定太阳、航向标和刻度等笔画。在相同的起点和停车点下，空走从 **1719.900 毫米降到 341.543 毫米**（约 80.1%）。两种走法各绘制 1328.965 毫米墨线。

![两张明信片的实线墨迹相同，排序之后橙色虚线大幅缩短](evidence/postcard-proof.png)

[可绘制的 SVG](examples/postcard-output/plot.svg) · [原始笔画](examples/postcard.json) · [距离账单](examples/postcard-output/route.json)

## 用自己的图稿

在本目录使用 Python 3.10 或更高版本。排程、核验、回放使用标准库。输出目录的父目录须已存在，输出目录本身由工具新建。下面的第一条命令可直接使用随附成品。

```sh
python3 -B plotroute.py audit examples/postcard.json examples/postcard-output
python3 -B plotroute.py plan examples/postcard.json my-print
python3 -B plotroute.py replay examples/postcard.json my-print --step 15 --points
```

1. 将原始折线写成 UTF-8 JSON。最小双层示例可从[换笔反例](examples/cross-layer.json)开始编辑。页面左上角是坐标原点，横轴向右，纵轴向下，所有长度以毫米计。
2. 在 `layers` 中按换笔顺序列出各层，每层带 `id`、`color`（六位十六进制色值）、`width_mm` 和非空的 `strokes`。每笔有唯一 `id`，`points` 含至少两个有序坐标。笔 ID 全稿唯一。ID 以英文字母开头，其后可用英文字母、数字、下划线和连字符，共 1–64 位。
3. 对有书写笔顺的笔画设置 `"locked": true`。方向锁保留点序，仍可在本层调度该笔。同层若还要求严格的先后，分为连续的多个同色层。可翻转笔使用 JSON 布尔值 `false`。重复采样点、闭合笔迹、零长笔均保留。闭合曲线的接缝保持在原点序首尾处。
4. `start_mm` 为开始位置，可选的 `finish_mm` 为停车位置。省略或填 `null` 表示画完即停。所有点和起终位置须位于 `page_mm` 内。页面宽高上限均为 10000 mm，每稿至多 2000 笔、50 万点、32 MiB。
5. 运行 `plan` 生成新目录，`audit` 重新打开检查。打印 `plot.svg`。该 SVG 每笔一个 polyline，保留毫米页面与编号的 Inkscape 笔层。AxiDraw 可使用严格文件顺序模式，例如先预览 `axicli my-print/plot.svg --preview --reordering 4`。这是驱动文档提供的接入方式，本项目实际验证覆盖导出文件，未连接硬件。[AxiDraw CLI](https://www.axidraw.com/doc/cli_api/#reordering)

账单的 `steps` 逐笔记录原始 ID、锁向、实际方向、移笔起点、落笔点、收笔点、点数和两种长度。层间的空移记入即将开始的层。最后一笔至停车点单独记在 `parking`。基线始终使用源层序、源笔序和源点序。空程以平面直线距离计，未计延时、加速度及人工换笔时的额外归位。

若有 Pillow 10.1 或更高版本，可以把新稿的两种路线导出为独立 PNG。已附对照图使用 Pillow 13.0.0 生成。

```sh
python3 -B plotroute.py proof examples/postcard.json my-print my-comparison.png
```

## 选择排程方式

| 模式 | 实际搜索范围 |
| --- | --- |
| `auto`（默认） | 每层最多 12 笔且各层的 n² × 2ⁿ 合计不超过 200 万时，计算精确解。超出预算使用快速模式。|
| `exact` | 子集动态规划同时枚举层内顺序及允许的方向。保留每层所有末笔与末端方向，再与下一层的首笔相接。最后加上指定的停车距离。超预算时报错，以便批处理明确要求最优的任务。|
| `quick` | 比较输入顺序、逐层最近端点顺序，两者都全局求解已定顺序下的方向。再尝试层内有限距离的单笔移位，逐轮重算方向并只接受缩短的路线。结果有原顺序作为上界。|

例：`python3 -B plotroute.py plan examples/cross-layer.json cross-out --mode exact`。对这个三笔作业，单独优化第一层并立即提交终点时需走 14.055385 mm。保留换层处的末端选择得到 12.123106 mm。登记前的[四条路线穷举](study/feasibility.py)可独立复算。

## 检验和复现

```sh
python3 -B -m unittest -v
python3 -B study/feasibility.py
python3 -B benchmark.py
python3 -B plotroute.py plan examples/invalid-lock.json bad-output
```

最后一条故意把方向锁写成字符串，应返回状态码 2，指出 `left: locked must be true or false`，不会产生输出目录。改回 JSON 布尔值即可重试。已有输出请另取新目录名。账单中的 SHA-256 针对原始文件字节，改动输入内容或排版都需要重新排程。

核验先比对源文件摘要，再检查每笔覆盖一次、层序与锁向、重算的步长与账单、SVG 各层的墨色与笔宽、原始采样点及实际出笔次序。精确账单另做一次全局最优距离复算。小图快速路线也可用 `audit --optimality` 检查离最优还差多少。源码中的 [独立穷举测试](test_routes.py) 直接用输入 JSON 枚举排列和方向，40 个固定种子覆盖有无停车点、混合锁向和多层。另一路[SVG 读回测试](test_bundle.py)直接从 XML 属性重建出笔路线，覆盖误改账单、改动 SVG、零空走以及输入错误等情形。

- **V0 难点**　[原始穷举记录](study/feasibility.txt)揭示局部最短选错换笔位置的问题。
- **V1 端到端**　[实际 SVG](examples/postcard-output/plot.svg)、[核验结果](evidence/postcard-audit.txt)和[带停车的末笔回放](evidence/replay.txt)来自同一份原创输入。可用 `python3 -B examples/make_postcard.py` 重新生成原稿。
- **V2 审查入口**　建议用新目录生成路线，改动一个锁向笔的点或打乱跨层顺序，再核验。项目状态及独立审查材料入口见 [project.json](project.json)。
- **V3 快速排程**　在最近端点与源顺序两条候选的基础上引入移位搜索。20 个双层固定种子中，17 个空程进一步缩短，平均少走 30.223414 mm。9 个达到精确最优，最大剩余差距 67.846212 mm。另一个 1000 笔示例的空程从 75870.538 降到 5127.234 mm，此例最优值未计算。数据集由基准脚本确定性生成。[原始输出](evidence/benchmark.txt) · [测试输出](evidence/tests.txt)

## 需求、作品与许可

vpype 和 AxiDraw 文档记载了程序线稿顺序混乱、保向排线花费较长空移的问题。本工具针对同层混合笔向锁、换层端点及可追溯矢量输出。当前支持原生毫米折线 JSON，曲线图稿需在上游采样。尚未测定不同笔型、硬件机型和换色方式下的实际用时。三项参照的阅读位置、借鉴及差距见[需求与参照记录](study/RESEARCH.md)。

项目使用 Python 标准库、unittest、XML 读回及可选 Pillow 栅格化验证成果。代码、示例图、示例坐标与基准数据均由本项目编写，按 [MIT 许可](LICENSE)提供。外部文档链接保留其原权利人的许可。

[独立评审、问题处理与复验](reviews/README.md)
