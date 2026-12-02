# 前后桩号簿 · Station Equations

在一条已知长度的路线上，查找图纸桩号所在的**全部实距**，或从一处实距反查前后桩号，并为班组导出可追溯的 CSV 工单。Python 3.9+，仅用标准库，离线运行。英文列名和 BK/AH 与施工图上的标注对应。

## 先核对公开例题

```sh
python3 station.py examples/missouri.json inspect
python3 station.py examples/missouri.json forward 60.3
python3 station.py examples/missouri.json inverse 185+40
python3 station.py examples/missouri.json distance 185+40 185+50 --section S02 --end-section S01
python3 station.py examples/missouri.json batch examples/work-order.csv > field-sheet.csv
```

密苏里州公路部门公开的方程是 **185+60.3 BK = 185+24.7 AH**。示例自行设定起点、长度和其余两个方程。在起点后 60.3 ft，上一段的终点和下一段的起点共用一个实地位置。185+40 分别出现在起点后 40 和 75.6 ft。上面的距离命令从第二处量回第一段的 185+50，得有向距离 −25.6 ft、长度 25.6 ft。[MoDOT 工程指南 §238.4.12](https://epg.modot.org/index.php/238.4_Construction_Surveying#238.4.12_Station_equation)

[查看完整示例工单](evidence/field-sheet.csv) · [对照输出的分段表](evidence/sections.json) · [项目范围与来源](docs/charter.md)

## 编写路线

复制 [英尺示例](examples/missouri.json) 或 [米制反向示例](examples/metric.json)。整个文件描述一条中心线。所有实距均从路线起点量起，单位取 `ft` 或 `m`。路线长度、桩号和实距必须是 JSON 字符串，最多 6 位小数，计算使用整数微单位。

|字段|含义|
|---|---|
|`name`, `unit`, `interval`|路线名、单位、每整桩单位数（100 或 1000）|
|`length`, `start`, `direction`|路线长度、起点桩号、初段递增 `inc` 或递减 `dec`|
|`equations`|按严格递增的实距给出方程，可为空|
|`raw`, `back`, `ahead`, `direction`|方程距起点的实际距离、上一段到达的桩号 BK、下一段起步的桩号 AH、下一段的方向|

桩号可写成 185+40.25 或 18540.25。负号作用于整个桩号，例如每整桩 100 单位时 −1+02 表示 −102。文件及命令使用 ASCII 的 `-`。向命令行传入以减号开头的带加号桩号时，把选项放在两个横线前，例如 `python3 station.py examples/metric.json inverse -- -0+001`。每个方程必须处于路线内部；把起点或终点信息写在路线参数。程序会检查上段能否抵达声明的 BK。

## 使用工单

以 [示例 CSV](examples/work-order.csv) 的表头为模板，保留六列。逐行填写工单内唯一的 `id`、操作 `kind` 和值 `value`。输出包含原始请求、路线、单位、区段和可重复核对的实距。

|操作|填写|结果|
|---|---|---|
|`forward`|实距|实距上的所有桩号见证，方程处分别给 BK、AH|
|`inverse`|图纸桩号，可选 `section`|每个候选实距和归属区段；单一实距有两个区段见证时结果仍为 `unique`|
|`distance`|起点及 `end` 桩号，可选 `section` 和 `end_section`|列出所有起终点实距组合；`signed` 是终点实距减起点实距，`distance` 是其绝对值|

`inspect` 列出各区段及增减方向。同一个位置的多个区段见证在距离表中用竖线对应列出。以选段查询时，`no_match` 表示所选段无解。未选段时才表示全线无解。匹配了多个物理位置或位置组合的记录状态为 `ambiguous`，写入现场指令前可依据图纸选段。输入错误退出码为 2，并注明出错上下文。批量输入校验失败时程序不写结果到标准输出。使用 Shell 重定向时请写到新文件，Shell 会在程序启动前清空已有目标。

本版支持一维沿线距离。横向偏距、曲线的平面坐标、单位换算和实际仪器精度须在其他测量环节确定。

## 复算

```sh
python3 tools/v0_spike.py
python3 -B -m unittest discover -s tests -v
python3 station.py examples/missouri.json batch examples/work-order.csv
```

V0 原始结果与 V1 的公开方程、回程距离、负向微单位、错号、给定区段无解和批量失败用例随项目提供。[阶段实录](docs/iterations.md)
