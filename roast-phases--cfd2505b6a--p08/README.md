# 两锅之间

把基准批放在 A、复烘批放在 B，以投豆、转黄、一爆、出豆四个实录时刻对齐豆温。在随附练习中，B 的褐变段多花 10 秒，传感器中断 30 秒；能比较的 87.5% 阶段里，B 平均高 1.54 °C。

![随附样例的阶段工作单](evidence/v1-sheet.png)

## 运行与交班

在本目录使用 Python 3.10 或更新版，只需标准库。使用自带练习可直接执行：

```sh
python -B roast.py examples/A.csv examples/B.csv --candidates examples/markings.json
python -B verify.py
```

第一条打印三个阶段的时差、覆盖和平均绝对温差，末行给出实际结果目录。直接打开其中的 `sheet.svg`，或看仓内 `sample-report/sheet.svg`。处理自己的批次时，先在 Artisan 中确认四个事件的标记，分别导出 Artisan CSV。两批应选含同一物理量、探头与可比烘焙条件的记录。示例中 `Time1` 为记录器自启动后的经过时间，投豆前可能已有采样；`Time2` 为另一时基。程序固定用原始 `Time1`。

```sh
python -B roast.py "基准批.csv" "复烘批.csv" --max-gap 15 --out "本班对照"
python -B roast.py examples/mapped/baseline.csv examples/mapped/repeat.csv --map examples/mapped/columns.json
```

指定 `--out` 时路径须为新目录。先看工作单三行的 **B−A 秒**，再看两条曲线是否在同一阶段分离。斜纹说明至少有一批在该处超出允许的插值条件，曲线各自按本批可测范围绘制。最后打开 `gaps.csv` 找到对应批次、原因和原时钟，回查采集记录。操作员自行根据平常采样周期和可接受的插值跨度设置 `--max-gap`，默认 15 秒仅为练习设定。对可能混淆的数据，以单独的杯测与机器操作记录核实因果。

| 输出 | 回查用途 |
|---|---|
| sheet.svg | 三阶段等宽叠图、A/B 两排原钟事件与阶段表，可打印、放大 |
| events.csv | 每个锚点的原始秒数与来源，包括元数据、行标记或外置侧表 |
| phases.csv | 两批实际时长、共同覆盖率和各自覆盖秒数、均差、平均绝对差、分别按两批时长换算的绝对差面积 |
| intervals.csv | 每个共同分割区间，p0/p1 为阶段内 0–1 进度，A/B 的 0/1 后缀为左右端点；保留原钟秒、摄氏值、B−A 与缺口原因 |
| gaps.csv | 合并连续且两批原因相同的缺口，给出双批次原时窗 |
| summary.json | 温度单位、所用列、锚点来源、样点数、缺测数与旧版原钟进位记录 |

## 如果转黄或一爆的记录晚了几秒

实录标记下，练习批 B 比 A 的褐变时长多 10 秒、同相位平均高 1.5417 °C。将 B 的转黄时刻从 05:00 提前到 04:40，褐变多 30 秒，均差变为 −0.5874 °C。反过来把转黄推迟到 05:20，褐变少 10 秒，均差为 +3.6143 °C。回到操作员的记录，先查转黄标记的依据，再据此判断是否需要调整火力。[完整示例读数](sample-report/sensitivity/readout.txt)

在 `--candidates` 指定的 JSON 中，一条记录就是一次完整的假设。写明原因与相对实录的秒数，可同时移动两锅的多个标记。正数推迟、负数提前；略去的标记沿用实录。只枚举给出的候选，若需考察提前五、十、十五秒，逐个列出；同时发生的调整放在同一条记录。以下只测试 B 的转黄提前 20 秒。

```json
[
  {"name":"转黄晚记","reason":"班组练习：假设看到转黄后二十秒才按键","B":{"DRYe":-20}}
]
```

各候选重跑原钟变换、采样支持相交及缺口排除，传感器样点和原事件文件保留。根目录六件报告继续列出实录标记的对照。额外的 `sensitivity/readout.txt` 给出时长与有符号均差的范围、产生极值的候选名与覆盖比例；`ranges.csv` 可供程序读入。用 `cases.csv` 找每个候选的时长和积分；用 `anchors.csv` 追溯候选秒数、偏移、说明和原文件行；用 `gaps.csv` 核对缺口的两个原钟区间。

方向按 B−A 的符号判定，绝对值在 10⁻⁹ 秒或 10⁻⁶ °C 以内归零以消除计算噪声。正负同时出现即标反转，零与单一方向并存标为与零差切换。无共同覆盖的温差留空，报告单列数量。候选范围只涵盖所列标记，没有统计置信度；工艺容差由操作者结合探头和批次决定。

本次深化参照 Artisan RoastGuard 原文中对转黄、初爆和发展时长的定义。哪个时点算作初响或转黄仍取决于现场记录，示例偏移幅度属于人为设定，未据此推断设备误差。观察于 2026-12-03。[Artisan RoastGuard 手册](https://docs.artisan.tools/web-platform/quality-control/roastguard/)

## 文件兼容与补记

支持 UTF-8（含 BOM）、制表符、分号或逗号分隔。已实测 Artisan 自带测试档的两行表头。第一行含 `Unit:C/F` 和 `CHARGE/DRYe/FCs/DROP` 等元数据，第二行含 `Time1 / Time2 / ET / BT / Event`。采用 BT 列，可通过映射选择其他测温列；遇同名列使用第一次出现的位置。原生导出中的 -1、空值和 NA 等按缺测处理。时钟需严格递增；旧档 `mm:60` 进位会保留行号与字面值。锚点与样点无须重合，采样范围外得到缺口。

普通 CSV 用 `--map` 指定每批 `time / temperature / unit`；示例在 `examples/mapped/`。数值时刻按秒，时钟串接受 mm:ss 与 hh:mm:ss，可含小数秒。可加 `name` 作图例，`event` 指行内标记列，`missing` 列出设备的缺测码，`delimiter` 可指定分隔符。事件侧表以映射文件所在目录为基准，默认表头 `event,time`。用 `event_name/event_time` 改列名，`event_labels` 可把本地标记映射到四个标准事件。多个来源给同一事件提供不同时刻会报错；先回原档确认，缺事件时根据另行记下的实时时刻补录侧表。程序保留顺序并检查投豆 < 转黄 < 一爆 < 出豆。范围限于上述平面表，.alog、Excel、其他厂商的私有文件需先导出。

## 两项计算选择

1. 单锚点平移会保留时长，却可能把一锅的一爆与另一锅的褐变混在一起。各段各自按两端事件归一，表格同步列出原时长。仅把这一线性进度作为设备记录的比较坐标；两位操作员判断转黄的差异也会改变比较结果。
2. 共同观测的区间才参与积分。合并两条曲线所有样点的归一时刻，对相邻结点找出各批夹持采样。端点空读数、超长间隔、超出范围各自标记。对有效线性段解析积分 B−A 及其绝对值，跨零处切成两个三角形。分母为有效相位长度；覆盖为 0 时均差和面积留空。绝对差换算成 °C·s 需乘对应批次的原阶段时长，两批有各自的面积。

## 需求、参照与边界

观察日期为 2026-12-02。实际需求线索来自复烘讨论，有操作者明确询问，复烘时应重点比阶段时长还是曲线。此工具让两者可分别读数，采用 BT 分析，RoR 及风味判断仍需另行分析。[操作者讨论](https://www.home-barista.com/roasting/coffee-roasting-best-practices-scott-rao-t65601-80.html)

| 实际参照 | 能力与本项目的取舍 |
|---|---|
| Artisan Background | 官方提供以投豆等某一事件对齐背景的流程。本工具保留四个实录锚点的原钟，供离线分段回查。[说明](https://docs.artisan.tools/desktop/roasting/background/) |
| Artisan Roast Comparator | 可切换对齐事件和曲线并动态查看多批。本工具收窄为两批同一传感量，定量导出时间变形后的共同覆盖及温差积分。[介绍](https://artisan.tools/blog/2020-05-26-roast-comparator/) |
| Cropster Roast Compare | 报告并列曲线、阶段统计、处理注记和杯测结果。本工具保留事件来源与双时钟；感官、风量、火力信息由操作员另行保管。[报告说明](https://help.cropster.com/3290522) |

设计假设是操作员能认出两批对应的阶段事件，且需要给同事一份可打印、可查原始秒数的结果。练习曲线为自制合成数据。另用固定版本四份 Artisan 上游测试夹具核对文件兼容性，结果只涉及格式和数值行为，未进行现场烘焙、设备校准或感官验证。[上游固定目录](https://github.com/artisan-roaster-scope/artisan/tree/773747b6d789c5fc26482d9b0d1859598aa09f30/src/test/sanity/data/artisan)

## 复现

`evidence/v0.py` 为独立可执行原型，`verify.py` 执行离线边界检查。需要复核上游夹具时下载到临时目录。检查器先比对四份 SHA-256，再执行两组完整批次与缺事件负例。随包仅发布自制数据。

```sh
python -B evidence/v0.py
p08_data=$(mktemp -d)
for i in 1 2 3 4; do
  curl -fsSL "https://raw.githubusercontent.com/artisan-roaster-scope/artisan/773747b6d789c5fc26482d9b0d1859598aa09f30/src/test/sanity/data/artisan/profile${i}.csv" -o "$p08_data/profile${i}.csv"
done
python -B verify.py "$p08_data"
```

源码、自制样例及其报告按 MIT 许可。见 LICENSE 与 STAGES.md。
