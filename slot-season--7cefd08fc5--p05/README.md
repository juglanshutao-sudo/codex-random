# 木芯余量 · Slot Season

在锯柜门浮板之前，用已开槽的框尺寸、板材含水率和锯尺刻度求出可用开料宽度。示例中 400 mm 净口的白冷杉柜门有六个合格刻度，建议切 **412 mm**。一块实测 410 mm 的试板在干季每侧少咬入 **0.134 mm**。这是设计工票，示例为自编演示数据，未经实门历年观测。

## V3 工票与复验

从本目录运行以下命令。第一步看装配日宽度，第二步看旧试板在调整定位后的可用范围，第三步复验全部公制、英寸及边界案例。

```sh
python3 -B slot_season.py examples/shop-wet.json
python3 -B slot_season.py examples/relocate-trial.json
python3 -B verify.py
```

- **装配日也必须能合框。** 500 mm 净口、两侧 8 mm 深槽的例子中，522 mm 试板在 6% 含水率时够用，在 14% 含水率的车间里每侧越过槽底 3 mm。工票标出车间上界 514 mm，判断整单无解。这里要求装配日也满足指定的每边咬合和槽底余隙。[装配工票](evidence/v3/shop-wet.txt)
- **装配偏移可测量。** 仍以 400 mm 柜门为例，对中工装允许 ±0.5 mm 漂移时，可切刻度从六个减为 411.5、412 mm。已知板心每次向一侧偏移时，填写有符号的目标偏移，正号向右，负号向左。[定位公差工票](evidence/v3/centering-jig.txt)
- **已切好的板也能求定位范围。** 右槽深度只有 10 mm 的例子中，试板 412 mm 居中会在湿季少留 0.3938 mm。若工装定位重复性为 ±0.1 mm，板心设在净口中心左侧 0.3938–0.7562 mm 可达标。取左移 0.5 mm，最大对称漂移是 0.2062 mm。应以可保持这一范围的定位件装配，并让板自由伸缩。[试板工票](evidence/v3/relocate-trial.txt) · [验证实录](evidence/v3/checks.txt)

## 其他运行方式

在本目录运行。仅需 Python 3.9+ 标准库，离线可用。工票走标准输出。

```sh
python3 -B slot_season.py examples/cabinet.json
python3 -B slot_season.py examples/cabinet.json --format json
python3 -B slot_season.py examples/shallow.json
python3 -B slot_season.py examples/no-mark.json
python3 -B slot_season.py examples/inch.json
python3 -B verify.py
```

复制 [公制柜门输入](examples/cabinet.json)，将各尺寸改为现场读数。第一次运行可删去 `trial`。开料后在同一车间含水率下测实际板宽，把读数填回 `trial` 并重新运行。也可从标准输入读取，例如 `python3 -B slot_season.py - < examples/inch.json`。可直接查看[柜门工票](evidence/v3/cabinet.txt)、[完整 JSON](evidence/v3/cabinet.json)及[英寸示例](evidence/v3/inch.txt)。

| 字段 | 含义 |
|---|---|
| `unit` | 整单统一用 `mm` 或 `in`。所有尺寸按同一单位填写。 |
| `panel.species` | 可选 `white_fir`、`white_oak`、`sugar_maple`、`black_cherry`、`black_walnut`、`eastern_white_pine`、`northern_red_oak`。 |
| `panel.grain` | 沿板宽的运动方向。理想平锯填 `tangential`，理想径切填 `radial`。 |
| `moisture.dry/shop/wet` | 板材含水率百分数。dry ≤ wet，各读数都在 6 至 14 之间，车间可在季节区间外，程序会单独检查车间装配。空气相对湿度需要先换算或实测板材。 |
| `frame.opening/left/right` | 两侧槽口之间的净宽、左槽自口至底深度、右槽深度。 |
| `fit.engagement/clearance` | 每边至少咬入宽度、每边至槽底最小余隙。 |
| `tolerance.opening/groove/cut` | 净口读数、单侧槽深、成品开料宽度各自的双向绝对误差。例如写 0.2 表示 ±0.2。开料误差是整板宽度误差。 |
| `increment` | 以零为起点的开料刻度。支持精确十进制或字符串分数，例如 `"1/64"`。每段最多 12 位，输入用普通十进制记数。 |
| `centering.offset/error` | 可选。例如 `{"offset":-0.5,"error":0.1}` 表示板心比净口中线偏左 0.5，所有工况允许 ±0.1 的误差。省略整个对象等同精确居中。 |
| `trial` | 可选，已量得的车间板宽，按读数精确处理；这一项不再叠加锯切公差，框公差照算。可离格。 |
| `name` | 可选的工票名称。 |

## 怎样读工票

状态 `feasible` 给出连续下/上界、向内对齐后第一和最后的刻度、格点数量，以及最接近连续区间中点的标称宽度，等距时取较小值。装配日与干湿两端输出的 `min hold` 与 `min gap` 分别是独立最坏读数，两者可对应不同的误差组合。`surplus` 是相对于用户最低要求的余量；负值表示失守。JSON 中精确数值按十进制字符串或分数字符串输出，计数为整数。工票的“≈”表示显示舍入，切割用 `NOMINAL CUT`。

`infeasible_continuous` 给出下界超过上界的量和控制状态及槽侧；`infeasible_grid` 给出物理区间上下的两个相邻失格刻度。两类都是有效判定，退出码 0。字段、纹向、系数或量纲输入有误时将原因写入 stderr 并返回 2。没有提供的树种需要独立查证。

设净宽为 A，净宽误差 a，侧槽深 G，槽误差 g，整板开料误差 t，每边咬合 e、余隙 c。USDA 式 13–3 给出对于车间开料宽 x、季节含水率 M 的系数 f = 1 + C(M − Mshop)，此时板宽约 x f。对 dry、shop、wet 分别取 f，车间 f 恒为 1。先令每侧的有符号偏入量 B 在右侧取目标偏移、左侧取其相反数，定位漂移上界为 b。最短板配最宽框时，要求 (x−t) f ≥ A+a+2(e−B+b)；最长板配最小框和最浅槽时，要求 (x+t) f ≤ A−a+2(G−g−c−B−b)。六组状态/槽侧的下界取最大、上界取最小，再对齐量具刻度。

单块板的 `placement` 将这些条件倒过来求板心位置。`actual_offset_min/max` 是板心实际可处区间，`target_min/max` 在两端再各扣一次定位误差，表示工装可设的目标范围。若下界大于上界则该范围为空。`nearest_feasible_target` 是区间上离原目标最近的点，空区间返回 null。`max_error_at_target` 是原目标至较近边界的距离，原目标本身失格时返回 null。试切读数不再叠加名义切割误差，其余边界仍然有效。


## 能力边界与依据

假设定位件把板心保持在输入的范围内，框不随季节变形，木纹沿宽度接近所选方向。浮板须能自由伸缩，并有合适的居中方式。混合拼板、翘曲、框架移动、配件压缩曲线和单块木材差异均可能改变实际余量。程序仅估算横纹一个方向；数值精确性代表计算与刻度，并不代表对实木的测量精度。

模型来自 USDA Wood Handbook 表 13–5 和式 13–3；数据录入仅摘取七个树种的数值事实，源码、例单和文字均为本项目新写。David Searson 的工具确立木作测量流程，Tradefox 的槽内算法提供等湿状态的对照，Infinity Tools 说明了居中硬件与浮动的关系。逐项读到的内容、网址、日期及差距见[参照笔记](docs/sources.md)。

[立项与失败条件](docs/design.md) · [阶段记录](docs/stages.md) · [V3 验证输出](evidence/v3/checks.txt)

[独立评审和终验记录](REVIEW.md)
