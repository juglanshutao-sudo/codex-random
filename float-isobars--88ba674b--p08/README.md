# 浮标等压剖面对照 · Float Isobars

海洋研究者选定压力面后，可比较同一 Argo 浮标相邻周期的水温与实用盐度，并回查每个差值所用的两端实测层。附带的浮标 6902766 在 100 dbar 主剖面的温度由 23.81760 °C 变为 24.01646 °C，后期减前期为 **+0.19886 °C**。两端均经过线性插值。此值描述两次观测的差异，浮标在周期间会漂移。

## 运行与复核

使用 Python 3.12，在本目录安装锁定的 NumPy 和 SciPy。已安装依赖时，比较及复核均可离线运行。

```sh
python -m pip install -r requirements.txt
python isobars.py compare samples/D6902766_001.nc samples/D6902766_002.nc --levels 1 10 100 500 2000 > comparison.json
python isobars.py table comparison.json > comparison.tsv
python -m unittest -v
```

打开 TSV 按压力和参数筛选。第 0 条为主剖面，第 1 条为近表层，索引从零开始。通过 `--params TEMP` 只看温度，`--qc 12` 接受 QC 1、2，`--max-gap 5` 把相邻有效括点跨度上限收紧至 5 dbar。默认 QC 只收 1，最大跨度为 20 dbar。指定 `--profiles 1 1` 可手动选取一对剖面。文件按早、晚顺序提供，相同文件比较自身可作零差控制。[完整报告](evidence/comparison.json) · [表格样品](evidence/comparison.tsv)

从 JSON 的 `pairs[].rows[]` 找出所需参数和压力。每侧的 `nodes` 按浅、深列出源压力组，组内保留原层号 `level`、压力 `p`、参数值 `v`、压力旗标 `pq` 与参数旗标 `vq`。`profiles` 给出文件侧、剖面号、采样方式、DATA_MODE 和四个源变量名，`sources` 给出文件名与 SHA-256。100 dbar 的两期主剖面均落在层号 95、96 之间，前一期压力约 99.8、100.8 dbar，后一期为 99.4、100.5 dbar。可在原文件中按这两个索引逐值复查。

## 如何决定有无差值

- 按每个 N_PROF 自己的 DATA_MODE 选列。R 使用 PRES、TEMP 或 PSAL；A、D 使用各自的 ADJUSTED 列与对应 QC。压力与参数 QC 必须同时命中许可集合。缺测属性、NaN、无穷、未知模式、意外单位均有处理。用户可显式纳入 0、2、3、4、5、8 以审计其他旗标，9 表示缺测。
- 自动配对要求浮标号、方向、采样方式一致且后期周期号比前期大一。采样方式比较方括号前的名称及方法，保留两份完整说明。某种采样出现多条候选时，需手动选剖面号；未配对索引列入 `unpaired`。手动选取允许研究者比较不同采样方式，同时检查浮标、方向、周期。自对照要求文件 SHA-256 一致且剖面号相同。
- 按实际压力排序并保留原始行号。精确命中按压力列的存储精度比较。其余目标需在相邻的观测压力间插值，同压同值保留全部来源，同压有效值冲突会拦截该压力组。坏 QC、缺失参数和位于两端原始行之间的缺失压力都会形成断点。
- `exact` 与 `linear` 有值。失败会保留 `outside_range`、`no_pressure`、`qc_rejected`、`missing_parameter`、`missing_pressure_between`、`pressure_conflict` 或 `gap_too_wide`。两侧均成功才计算差值；失败侧取 JSON null，TSV 空栏。无效请求以状态 2 退出，说明写入标准错误。

## 参照与范围

Argo 官方的核心剖面指南要求按剖面模式选择对应的参数列，并解释实时和延时质量旗标。本工具在每个结果中保留实际使用的列和旗标。[Argo profile files](https://argo.ucsd.edu/data/how-to-use-argo-files/)

argopy 文档中的 `interp_std_levels` 工作例将多条剖面投影到共同压力层。这里保留原始括点、跨度及权重，让读者追查某个差值跨越了哪些观测。[argopy 数据操作](https://argopy.readthedocs.io/en/latest/user-guide/working-with-argo-data/data_manipulation.html)

Argo 手册说明 GDAC 的单周期文件命名及主剖面模式如何影响文件名。样本从该目录组织获取，实际两份 D 文件均含 R 模式近表层。[Argo 数据访问手册](https://oneargo.github.io/argo-format-user-manual/10-acces-donnees.html)

本题聚焦跨周期的垂向坐标和配对依据。相邻的 Bottle Flags 处理瓶采化学值、瓶号及质量标记。主要难点是同一份文件内的模式混合，以及不齐的采样网格中质量断点和同压冲突。程序支持经典 NetCDF 3 的 Core Argo 剖面、未打包浮点压力、温度、实用盐度。BGC、NetCDF4/HDF5、跨周期间隔大于一、海水密度及误差传播超出本版范围。操作者需按自己的观测问题选择门槛和采样配对。数据格式和手册提供需求依据，尚无研究者实地试用记录。

## 阶段与证据

|阶段|目标与实际改动|复现与结果|未闭问题|
|---|---|---|---|
|V0|先核实两个真实文件内的独立模式与共同压力括点；实现只读探针。|运行 `python probe.py`；在 QC=1 下，主剖面有效温度层数 441、438，近表层 2、1。[原始结果](evidence/v0.json)|探针只检查温度及 100 dbar；配对、盐度和失败分支由 V1 覆盖。|
|V1|实现 Core NetCDF 输入、按模式质控、多剖面配对、无外推插值、JSON 追溯与 TSV 重开。|实档五个压力面、两参数、两对剖面共 20 行，6 行可算差值。10 项自动测试覆盖实档逐值回读、解析解、填充值、质量断点、冲突、层距、自对照、颠倒周期、候选歧义和 CLI 重开。[运行记录](evidence/tests.txt)|样本仅一台浮标的两期，A 模式与冲突等边界由人工修改的临时测试资料覆盖。|
|V2|复现等压重复测点中第一行被缺压隔断、另一行仍与对侧相连的反例。逐一考虑连续的两侧候选，成功时用 `selected_levels` 标出所用行。|99、缺压、99、101 dbar 的四行输入，从第 2、3 行插出的 100 dbar 值为 22；同压有效值冲突继续拒算。见 `test_duplicates.py`。|无法从缺测行推知该处的实际压力。|
|V3|增加可复查的政策差异表。比较前检查源文件摘要、剖面和参数压力面，逐项列出差值及两侧原因。|同一对浮标文件从 20 dbar 收紧至 5 dbar 后，20 项中 2 项停止给出差值，2 项失败原因变化，16 项保持。见[逐项表](evidence/gap-policy.tsv)。|差异表反映所选质控政策的影响，未评估仪器误差。|

复现门槛比较：

```sh
python isobars.py compare samples/D6902766_001.nc samples/D6902766_002.nc --levels 1 10 100 500 2000 --max-gap 5 > gap5.json
python policy_diff.py evidence/comparison.json gap5.json
```

[独立审查及复验](../_lab/batches/20261202-88ba674b/reviews/P08-product.md)

## 数据与署名

原始数据由 International Argo Program 及参与的各国计划收集和提供，数据组装中心为 Coriolis。出处为 Argo，*Argo float data and metadata from Global Data Assembly Centre (Argo GDAC)*，SEANOE。DataCite 权利元数据登记为 CC BY 4.0。两份 NC 为原样分发，JSON/TSV 是本项目派生计算结果；探针、CLI、测试及文字为本项目编写。[数据 DOI](https://doi.org/10.17882/42182) · [权利元数据](https://api.datacite.org/dois/10.17882/42182) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

|文件|SHA-256|
|---|---|
|[D6902766_001.nc](https://data-argo.ifremer.fr/dac/coriolis/6902766/profiles/D6902766_001.nc)|f9b5bda9cb477cbfca419c1b00755075c5a8b21327b0a8934dfb9de6e2714715|
|[D6902766_002.nc](https://data-argo.ifremer.fr/dac/coriolis/6902766/profiles/D6902766_002.nc)|30c894795fd4f1383b0bafea6c938c4d8b3a5d9dfe58d033f9ecaede94c8011a|
