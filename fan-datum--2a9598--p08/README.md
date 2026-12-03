# 扇品尺 · Fan Datum

> V3 交付记录 · [独立复验与冻结源码](../_lab/batches/20261202-2a9598eba2c8/acceptance/P08.md) · [批次展页](../_lab/batches/20261202-2a9598eba2c8/index.html)

输入首末两根弦的有效弦长、弦枕和琴桥端弦距，以及希望横直的中性品，生成一张足尺指板平面图。图上各品延伸至板边，逐弦表可用钢尺从弦枕复核槽中心。默认样图为 6 弦、24 品，第 8 品垂直中心线，高音弦 635.0 mm，低音弦 673.1 mm。

[下载样例 A4 拼页](demo/six-string/a4-tiles.pdf) · [连续足尺 SVG](demo/six-string/template.svg) · [逐弦量测 CSV](demo/six-string/measurements.csv) · [复用样例参数](demo/six-string/spec.json) · [纸样量测清单](demo/six-string/bench-check.csv)

![默认工程输出的 A4 页面缩览，低音弦在左，中性品以棕色标 N。缩览仅供浏览。](demo/proof.png)

## 生成自己的图纸

需要 Python 3.10+ 和 ReportLab。以下命令从本目录运行；输出路径选一个新目录。可直接使用随附的 PDF 打印样例。

```sh
python -m pip install -r requirements.txt
python fan_datum.py build --treble 648 --bass 686 --strings 7 --frets 24 --neutral 9 --nut-spread 42 --bridge-spread 63 --out my-seven
python fan_datum.py measure --spec my-seven/spec.json --string 7 --fret 12
python fan_datum.py build --spec my-seven/spec.json --neutral 7 --out my-seven-n7
```

第一条制图命令保存参数、品位表、空白量测清单、连续 SVG 和 A4 PDF。量测命令返回所选弦品的二维坐标、沿弦累计距离、相邻品距和余长。第三条读回同一工程并比较另一中性品；旧目录中的纸样可与新版并列校对。通过 `python fan_datum.py build --help` 查看选项。

| 参数 | 默认 | 工作台上的取值方式 |
|---|---:|---|
| `--treble`、`--bass` | 635、673.1 mm | S1 为高音侧，最后一根弦为低音侧。分别沿弦量从弦枕前缘到理论琴桥接触点的直线距离。 |
| `--nut-spread`、`--bridge-spread` | 35、54 mm | 两根外弦中心之间沿指板横轴的投影距离。若已知横向相邻弦距，乘以「弦数减一」。两端间距可相同。 |
| `--neutral` | 8 | 所选品与指板中心线垂直；可取 0（弦枕）至最后一品。 |
| `--strings`、`--frets` | 6、24 | 弦数 2–16，品数 1–36。在两端分别等横距布弦。 |
| `--nut-margin` | 3 mm | 弦枕处从外弦中心到板边的横向余量，每侧各留一份。往琴桥方向按弦跨的比例变化。 |
| `--end-extra` | 6 mm | 沿中心线从最后一品到板尾的余量。板尾线、各品及两侧均为直线。 |

弦长支持 100–1500 mm。弦枕弦跨 8–100 mm、琴桥弦跨 8–120 mm、弦枕单侧余量 0.5–10 mm、板尾余量 0–20 mm。为留出标注，延伸到理论琴桥的最大板宽为 142 mm。折叠、自交或板尾越过琴桥的几何会被拒绝。

## 打印、拼接与复核

1. 在 PDF 阅读器中选择 **A4 纵向、实际大小 / 100%、单面**。各页页首的工程码和版式后缀均应一致，样例为 `916759EA-P3`。这套样图共三张。
2. 每张纸上，以钢尺量水平 X 和竖直 Y 标尺 0 刻线中心到 100 刻线中心。每小格 5 mm，中点标 50。两条应均为 100 mm。举例而言，100 mm 校准尺若印成 99.5 mm，约 650 mm 的弦长就会缩短约 3.25 mm。先校正打印设置，再使用纸样。
3. 按页号从弦枕到琴桥铺开。相邻页重叠 20 mm。修去后一页顶部多余白边，逆光叠合两侧同号红色十字（例如两张的 J1），两端对齐后从背面贴合。量左边缘从上一页 J1A 横线中心到下一页 J1B 横线中心的直线距离，再量右边缘同名两线，各应为 50 mm。对每道接缝重复；贴合后沿各外弦复核弦枕至第 12 品、末段品位与理论琴桥。
4. 图面低音侧在左、高音侧在右。细灰线为弦，点划线为中心线，品线取槽中心，`N` 表示中性品。`SADDLE*` 虚线表示未补偿的理论琴桥。板边止于最后一品后的板尾线。

**图纸未经实体制琴试制。** 本工具给出十二平均律、平面投影的理论布品。弦高、指板弧度、锯缝宽深、弦枕与琴桥实物补偿由制作者结合材料和硬件另行确定。

## 记录并核对实体读数

将生成的 `bench-check.csv` 另存为 `readings.csv`，保留列名、工程码、测点编号和目标值，只填写 `measured_mm`。每页各量 X、Y 轴 100 mm，每道接缝左右各量 A 至 B 两条见证线的 50 mm。沿两根外弦量弦枕至第 12 品、第 24 品和琴桥。品数不足时使用末品，重复测点只列一次。三页样例有 16 个测点。

```sh
python fan_datum.py check-print --spec my-seven/spec.json --readings readings.csv --tolerance-mm 0.20
```

这里的 0.20 mm 是演示所选的单个测段绝对容差；按制作者自己的加工精度调整。报告给出工程码、遗漏测点及超差方向。举例而言，若 P2-Y 量到 99.50 mm，偏差为 −0.50 mm；若 J2-L 量到 50.42 mm，偏差为 +0.42 mm。先检查第 2 页两个方向的打印设置、重印，再校正第二道接缝，重测受影响的纸尺、接缝和弦段，更新同一份读数后重新运行。程序根据本次工程复算目标，不回写图纸或补偿音准。

| 进程退出码 | 报告含义 |
|---:|---|
| 0 | 全部测点有读数，均在自定容差内 |
| 1 | 至少一个读数超差，报告也列出未量的测点 |
| 2 | 无效参数、混用版本、修改目标值、删去或重复测点等输入问题 |
| 3 | 已填读数满足容差，仍有测点空缺 |

演示工程的实体读数栏全部留空。[数字读数与人为偏差演示](evidence/v3-simulated-readings.json)

## 量测表怎样读

`fret=0` 是弦枕。每列距离以 mm 表示；`from_nut_mm` 从弦枕前缘沿该弦量到品槽中心，`from_previous_mm` 可做局部交叉检查，`remaining_mm` 量到理论琴桥。`scale_mm` 是该根弦的实际总长。二维坐标原点位于中性品与中心线交点，x 正向指向高音侧，y 正向指向琴桥。重新导入 SVG 时保留根元素的毫米画幅。

样图的高音弦从第 12 品到琴桥为 317.500 mm，到第 24 品的余长为 158.750 mm。低音弦对应为 336.550 和 168.275 mm。量全部品位时每次从同一弦枕基准出发，可避免逐格累计划线误差。

## 几何依据

第 k 品占全弦的比例为 q(k) = 1 − 2^(−k/12)。设横向弦跨变化的一半为 d，每根外弦的纵向投影高为 H = √(L² − d²)。外弦起点的 y 为 −q(中性品) × H，终点为 [1 − q(中性品)] × H，所以中性品在两侧均穿过 y = 0。给定同一 q，内弦的交点是两个外弦交点按其横向弦序得到的线性插值，各品因此能开直槽。

两端间距相同且两根外弦等长时得到矩形、所有弦长相同。有锥度但两根外弦等长时所有品都横直，中间各弦因走向较直而可能略短。CSV 保留每根弦的实际欧氏长度。输入相反的高低音弦长同样可计算。

## 工作流的三个参照

| 公开参照 | 具体观察 | 本工具采用的做法与适用范围 |
|---|---|---|
| [FretFind2D](https://www.ekips.org/tools/guitar/fretfind2d/) | 将弦、品、板边建为平面线段，支持多弦长与垂直位置比例，还支持其他音律。 | 保留直线品丝和足尺几何，按整数中性品指定位置，限定十二平均律。 |
| [StewMac Fret Position Calculator](https://www.stewmac.com/fretcalculator/) | 工具建议从弦枕面量到各槽中心，逐品间距用作复核。所选乐器还可计算补偿琴桥位置。 | 为每根弦同时输出累计尺和相邻品距。琴桥只画理论点，明确留出实际补偿的工作。 |
| [Strandberg 的多弦长设计](https://strandbergguitars.com/en-GB/magazine/multi-scale-guitars) | 厂家的八弦实例使用不同的高低音弦长，以配合两侧不同张力需求。 | 允许分别设两端弦长，生成制图与量测件。音色、弦张力和手感需在实琴上评价。 |

这些公开制琴工具和在售乐器说明了实际使用场景；本项目没有进行使用者访谈。资料核对日期为 2026-12-02 UTC。

## 复算与证据

```sh
python -m pip install -r requirements-audit.txt
python -B check_core.py
python -B -m unittest -v
python -B audit_artifacts.py demo/six-string
python -B audit_bench.py demo/six-string
python -B page_usage.py demo/six-string/a4-tiles.pdf
```

导出审计独立读取 SVG 线段，求每根弦与每条品线的交点，再和 CSV 及十二平均律解析余长比对。它读取 PDF 页内矢量与裁切框，按接缝标记拼接，检查图元在各页的可见部分能连续覆盖整张图，并量取两方向纸尺。数字误差是文件坐标误差，实体打印精度依赖设备和纸材。

[阶段记录及评审处理](evidence/stages.md) · [V3 文件几何回读](evidence/v3-export-audit.json) · [V3 纸面测点坐标回读](evidence/v3-bench-audit.json) · [反扇形 279 个交点](evidence/v3-reversed.json) · [13 项测试输出](evidence/v3-tests.txt)
