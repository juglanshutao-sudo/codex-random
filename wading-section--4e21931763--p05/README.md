# 一条断面的流量

[本版交付状态与独立复验记录](RELEASE.md)

把水文观测员的距岸位置、垂线水深和点速归算成可交接的流量表。可从任一岸起测，使用米或英尺，记录直壁估算速度与局部反流。每一分区都能查回原始 CSV 行、相邻中点、垂线均速和断面贡献。

![Deer Creek 实测断面及逐垂线流量](evidence/plate.png)

## 重做一次野外手记

在当前目录用 Python 3.10 或更高版本运行，只需要标准库。下面的命令生成新的结果目录。

```sh
python -B section.py examples/deer-creek/section.json examples/deer-creek/observations.csv --out my-deer-creek
python -B section.py examples/deer-creek/section.json examples/deer-creek/observations.csv --units si --out my-deer-creek-si
python -B section.py examples/hand/section.json examples/hand/observations.csv --out my-hand-check
python -B -m unittest -v
python evidence/probe.py
```

Deer Creek 的 30 个站位给出净流量 **59.761145 ft³/s**，断面面积 **51.550 ft²**、水面宽 **63 ft**。运行后打开 `section.svg` 查看图版，`stations.csv` 核对每站的分区及原始行号，`summary.json` 查阅完整总量、单位与两份源文件的 SHA-256。已有输出目录受保护。图版上的 KEY 引线与同页站表对应。可直接查到每站位置、水深和带正负号的流量。[已生成图版](evidence/deer-creek/section.svg) · [逐站表](evidence/deer-creek/stations.csv) · [汇总](evidence/deer-creek/summary.json)

## 复核一次更正

把两版原始手记交给同一个命令。位置参数是本次要签审的版本，`--baseline` 后面给更正前的元数据与 CSV。输出沿用本次单位，或用 `--units` 显式指定。同一测量用相同的 site、measurement、date、测绳基准和站号，站号在两版中作为稳定标识。可以反向录入，需同步更改 start_bank。可选元数据字段 revision_label 用以注明版本或练习数据来源。

```sh
python -B section.py examples/hand/section.json examples/hand/corrected.csv --baseline examples/hand/section.json examples/hand/observations.csv --out hand-revision
python -B section.py examples/deer-creek/section.json examples/deer-creek/observations.csv --baseline examples/deer-creek/drill.json examples/deer-creek/transcription-drill.csv --out deer-revision
```

手算样本中 A 的位置由 6 改为 5 m，A 的边界同时移动，分区宽仍为 2.5 m。邻站 B 的面积从 6 变为 5 m²，减少 1 m³/s；右岸直壁 W 的代表宽从 1 增为 1.5 m，反流多出 0.1 m³/s。净流量从 **7.05 变为 5.95 m³/s**。打开 `revision.txt` 即可看到这三站和原始行号。完整的 `changes.csv` 包含每站前后位置、边界、水深、读数、均速、面积、流量以及受影响的邻站。JSON 记录两版输入摘要、净差和分项加总余差。[更正交接单](evidence/hand-revision/revision.txt) · [逐站差异](evidence/hand-revision/changes.csv) · [更正后图版](evidence/hand-revision/section.svg)

Deer Creek 演练使用图 2B 的原始转录作为修正版。为检验能否定位抵消的差异，练习基线故意改动两项：站 12 的速度和站 13 的位置。复原刊载观测后只有三站涉及改动，站 12 的流量减少 0.24726，站 14 增加 0.2409，净差仅 −0.00636 ft³/s。练习基线的来源标签也保存在交接单中。[演练交接单](evidence/transcription-drill.txt)

每站分为原始字段编辑（input）、邻站改变引起的重新分区（redistributed）、新增、删除或无变化。对保留的垂线，程序按宽、水深、均速依次替换，列出三个能加回总差的量。若两项同时修改，交互项归到后替换的因子；这一拆分约定只解释两版算法结果。新增站贡献整个新流量，删除站扣除原流量。共用编号的左右岸物理次序必须一致；更名会表现为删除旧编号与新增新编号。双版本换算后比较数值采用 `1e-15` 相对容差以识别等值输入，算术差继续原样保留。没有变化的场次也能生成完整对账副本。

## 录入

复制任一示例的两个输入文件。元数据中的 `site`、`measurement`、`date` 标识本次记录，`units` 取 `si` 或 `us`，分别表示 m、m/s 或 ft、ft/s。`start_bank` 是第一行的 `left` 或 `right`，左右岸按面向下游定义。`velocity_positive` 填 `downstream`。填入已校准的断面法向分量，下游为正、上游为负。更改走测顺序时保持速度符号。

CSV 每个垂线一行。必需表头见样本，`station` 保持唯一，`position` 为同一测绳基准下的绝对位置。整表可递增或递减。有效断面由两条岸端记录和至少一条内部观测组成。测深由水面向下，点位小数表示从水面算起的相对深度。

| method | 必填速度列 | 适用位置与运算 |
|---|---|---|
| dry | 全空 | 零深岸端，水深填 0，该区面积和流量均为零 |
| wall | vmean | 非零深直壁岸端，给出已测或明确估算的均速，在 note 记依据 |
| 0.6 | v06 | 内部站，以 0.6 水深处法向速度代表垂线 |
| 0.2/0.8 | v02、v08 | 内部站，以两点速度的算术平均值代表垂线 |

将其余速度列留空。缺项、多余读数、站距折返、重复站号和非有限值会返回状态码 2，错误包含站号及 CSV 物理行号。CSV 记录跨行时行号指记录末行。新目录在完整归算后发布。此工具面向单一连通的明渠断面。桥墩、岛屿及分汊需由观测员先划分为独立有界的通水段。仪器校准、角度订正、冰下折减与流量不确定度评定留给外业记录。

## 如何读账

宽度从本垂线前后相邻中点算起，每侧岸端仅取相邻站距的一半。出口表的 `lower`、`upper` 为按测绳数值排列的两个界点，`width` 为代表宽，`area = width × depth`，`flow = area × velocity`。净流量为各区有符号流量和，断面均速为净流量除以总过水面积。内部使用未提前舍入的浮点值，CSV 保留 12 位有效数字。所有速度列和尺寸随 `--units` 一起转换，1 ft = 0.3048 m。

`REVERSE` 指上游向分量，`WALL_BASIS` 提示复核端速依据。`gross_pct` 的分母为各区流量绝对值之和。单向流与常用净流量分母一致。有反流时表达各区对总通过量的贡献，避免正负抵消造成极端百分比。大于 5% 记 `OVER_5`，大于 10% 记 `OVER_10`。净流量绝对值小于总通过量 5% 时另作 `CANCELLATION` 提示，这一比值是本程序的审查提示。全断面静水时百分比空白，汇总记 `STILL`。这些标记帮助定位重查位置；现场情况与原始记录共同决定测量质量。

## 原图对读与需求证据

USGS 华盛顿水科学中心的野外记录质量计划描述了水文人员在离站前计算流量、用 SWAMI 保留原始观测、由同事复核新手的测流记录，并记录更正理由的工作流。本项目针对已有点速的复核人，把重算过程缩短为一次导入后打开逐站表。可观察的改善是测绳位置从 6 改为 5 后，两侧代表宽自动从 1、3 改为 1.5、2.5 m，漏录双点法的 0.8 读数能直接定位。未进行人员计时或现场访谈。资料核对日期为 2026-12-02。[USGS OFR 2016–1020，Field Notes](https://pubs.usgs.gov/of/2016/1020/ofr20161020.pdf#page=28)

| 对照材料 | 已阅并采用 | 仍有差距 |
|---|---|---|
| [USGS TM 3–A8，图 1、2B 和实测布线](https://pubs.usgs.gov/tm/tm3-a8/tm3a8.pdf#page=21) | 岸端半距、实际测站的宽深速与逐区贡献、5% 理想和 10% 上限 | 只处理明渠单一断面，输入为已换算的法向速度 |
| [USBR Water Measurement Manual，第 10 章 §15](https://www.usbr.gov/tsc/techreferences/mands/wmm/chap10_15.html) | 按前后中点划分不等距垂线，每区面积乘本垂线均速 | 不评价测段选址和相邻流速梯度 |
| [SonTek FlowTracker Technical Manual，§5](https://www.uvm.edu/bwrl/lab_docs/manuals/Flow_Tracker_Manual.pdf#page=44) | 参照 Open Water Calculations 的逐站宽、深、均速、面积和流量审核顺序 | 尚无仪器整机的 SNR、探头边界与测量不确定度诊断 |

图 2B（印刷第 5 页、PDF 第 21 页）是 Indiana 州 Delphi 附近 Deer Creek，站号 03329700，第 625 次测量，2009-08-18。从放大原图逐行转录 St 0–29 的 Loc、Depth、Method、Vel 到 [observations.csv](examples/deer-creek/observations.csv)，再独立读 Flow 列形成 [published.csv](examples/deer-creek/published.csv)。两份可读的 PDF 镜像 SHA-256 相同，为 `34845795e73c4ae87aed51a93340134eaceb61d293ef3a4d320d43d92b9fc077`。核对样本包括 St 1 的 4.00 ft、0.400 ft、0.2966 ft/s、印刷流量 0.3558 ft³/s，以及 St 28 的 58.00 ft、0.500 ft、0.9639 ft/s。原表页首总流量为 59.7613 ft³/s，逐行印出的 Flow 总计 59.7614 ft³/s；复算与页首相差 −0.000155 ft³/s。出版图只给有限位数，本项目保留差异；未取得原始 WAD 或隐藏精度。[USGS 出版记录](https://doi.org/10.3133/tm3A8) · [PDF 镜像一](https://files.knowyourh2o.com/pdfs/tm3a8.pdf#page=21) · [PDF 镜像二](https://mwcc.siglerh2o.org/media/library/content/discharge-msrmnts-at-gaging-stations.pdf#page=21)

示例保留美国联邦出版物的数值事实。未打包原 PDF、仪器软件、第三方插图或字体。图版、归算程序、手算测试样本均为本项目原创。图版采用本地字体。实测环境为 Linux x86_64、CPython 3.12.14，图版使用 Inkscape 离线渲染。[轮次与验证](evidence/rounds.md)
