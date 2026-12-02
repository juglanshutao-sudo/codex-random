# 木芯余量 · Slot Season

在锯柜门浮板之前，用已开槽的框尺寸、板材含水率和锯尺刻度求出可用开料宽度。示例中 400 mm 净口的白冷杉柜门有六个合格刻度，建议切 **412 mm**。一块实测 410 mm 的试板在干季每侧少咬入 **0.134 mm**。这是设计工票，示例为自编演示数据，未经实门历年观测。

## 运行

在本目录运行。仅需 Python 3.9+ 标准库，离线可用。工票走标准输出。

```sh
python3 -B slot_season.py examples/cabinet.json
python3 -B slot_season.py examples/cabinet.json --format json
python3 -B slot_season.py examples/shallow.json
python3 -B slot_season.py examples/no-mark.json
python3 -B slot_season.py examples/inch.json
python3 -B verify.py
```

复制 [公制柜门输入](examples/cabinet.json)，将各尺寸改为现场读数。第一次运行可删去 `trial`。开料后在同一车间含水率下测实际板宽，把读数填回 `trial` 并重新运行。也可从标准输入读取，例如 `python3 -B slot_season.py - < examples/inch.json`。可直接查看[柜门工票](evidence/cabinet.txt)、[完整 JSON](evidence/cabinet.json)及[英寸示例](evidence/inch.txt)。

| 字段 | 含义 |
|---|---|
| `unit` | 整单统一用 `mm` 或 `in`。所有尺寸按同一单位填写。 |
| `panel.species` | 可选 `white_fir`、`white_oak`、`sugar_maple`、`black_cherry`、`black_walnut`、`eastern_white_pine`、`northern_red_oak`。 |
| `panel.grain` | 沿板宽的运动方向。理想平锯填 `tangential`，理想径切填 `radial`。 |
| `moisture.dry/shop/wet` | 板材含水率百分数。dry ≤ wet，各读数都在 6 至 14 之间，车间可在设计范围外。空气相对湿度需要先换算或实测板材。 |
| `frame.opening/left/right` | 两侧槽口之间的净宽、左槽自口至底深度、右槽深度。 |
| `fit.engagement/clearance` | 每边至少咬入宽度、每边至槽底最小余隙。 |
| `tolerance.opening/groove/cut` | 净口读数、单侧槽深、成品开料宽度各自的双向绝对误差。例如写 0.2 表示 ±0.2。开料误差是整板宽度误差。 |
| `increment` | 以零为起点的开料刻度。支持精确十进制或字符串分数，例如 `"1/64"`。每段最多 12 位，输入用普通十进制记数。 |
| `trial` | 可选，已量得的车间板宽，按读数精确处理；这一项不再叠加锯切公差，框公差照算。可离格。 |
| `name` | 可选的工票名称。 |

## 怎样读工票

状态 `feasible` 给出连续下/上界、向内对齐后第一和最后的刻度、格点数量，以及最接近连续区间中点的标称宽度，等距时取较小值。逐季输出的 `min hold` 与 `min gap` 分别是独立最坏读数，两者可对应不同的误差组合。`surplus` 是相对于用户最低要求的余量；负值表示失守。JSON 中精确数值按十进制字符串或分数字符串输出，计数为整数。工票的“≈”表示显示舍入，切割用 `NOMINAL CUT`。

`infeasible_continuous` 给出干季下界超过湿季上界的量和控制槽侧；`infeasible_grid` 给出物理区间上下的两个相邻失格刻度。两类都是有效判定，退出码 0。字段、纹向、系数或量纲输入有误时将原因写入 stderr 并返回 2。没有提供的树种需要独立查证。

设净宽为 A，净宽误差 a，侧槽深 G，槽误差 g，整板开料误差 t，每边咬合 e、余隙 c。USDA 式 13–3 给出对于车间开料宽 x、季节含水率 M 的系数 f = 1 + C(M − Mshop)，此时板宽约 x f。干季最小板宽对最大开口，要求 (x−t) fd ≥ A+a+2e；湿季最大板宽对最小开口和最浅槽，要求 (x+t) fw ≤ A−a+2(G−g−c)，左右各计算一次。取这些不等式的交集，再在精确有理数域做上取整及下取整。

## 能力边界与依据

假设板处于净口正中，框不随季节变形，木纹沿宽度接近所选方向。浮板须能自由伸缩，并有合适的居中方式。混合拼板、翘曲、框架移动、配件压缩曲线和单块木材差异均可能改变实际余量。程序仅估算横纹一个方向；数值精确性代表计算与刻度，并不代表对实木的测量精度。

模型来自 USDA Wood Handbook 表 13–5 和式 13–3；数据录入仅摘取七个树种的数值事实，源码、例单和文字均为本项目新写。David Searson 的工具确立木作测量流程，Tradefox 的槽内算法提供等湿状态的对照，Infinity Tools 说明了居中硬件与浮动的关系。逐项读到的内容、网址、日期及差距见[参照笔记](docs/sources.md)。

[立项与失败条件](docs/design.md) · [阶段记录](docs/stages.md) · [验证输出](evidence/v1-checks.txt)
