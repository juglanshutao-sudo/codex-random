# CF Ragged Repack

气象站同时上报数据时，记录可能按到达顺序交错排列。离线分析常需一次读取某个站点的全部记录。这个命令行工具在 CF 二种 ragged timeSeries 表示之间转换，同步移动时间、观测、区间、质控及其他含样本维的变量，并可将归档恢复为原始到达顺序。

对于随附的虚构观测流，原站点下标为 `2 0 0 2 0 2`，归档中的三个站点计数为 `3 0 3`。第二站保留在站表中。归档还记录每一行在源文件的位置 `1 2 4 0 3 5`，逆转换用这些位置恢复交错顺序。气温以带比例因子的 int16 存储；填充值和质控标志与对应观测一起移动。

## 从命令行使用

需要 Python 3.10 或以上、NumPy 和 SciPy。可在项目目录执行以下命令。安装到虚拟环境后，也可用 `cf-ragged-repack` 代替 `python ragged.py`。

```sh
python -m pip install .
python ragged.py audit examples/weather-stream.nc
python ragged.py repack examples/weather-stream.nc station-blocks.nc --to contiguous
python ragged.py repack station-blocks.nc restored-stream.nc --to indexed
python ragged.py verify examples/weather-stream.nc restored-stream.nc
```

`audit` 输出 JSON，包含布局、两类维度、站点计数、随样本一起移动的变量和可恢复标记。`verify` 比较 CDF 版本、维度、属性、变量名称、类型和每个变量的原始编码值，允许 NetCDF 文件头的变量排列与填充位置变化。输入可为原始 CDF 或 gzip 封装的 CDF，按文件内容识别。输出名以 .gz 结尾时直接生成 gzip；普通 .nc 和 .nc.gz 可混合使用。正常退出码为 0，输入或转换错误返回 2，诊断写入 stderr。输出路径必须尚不存在，工具先在同目录暂存、重读并逐值校验，再以硬链接原子发布。目标文件系统需支持本地硬链接。

## 实际数据、演示与复现

- **离线演示**运行 `python examples/demo.py --output demo-results`。它使用公开命令生成归档和恢复文件，并打印各阶段 JSON。可直接查看随附的 [输入](examples/weather-stream.nc)、[分站归档](examples/weather-stations.nc)、[恢复文件](examples/weather-restored.nc)及[命令输出](evidence/v1-demo.jsonl)。原创虚构站点数据及其两个派生文件采用 [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/)；[生成器](examples/make_stream.py)可以重新创建输入。
- **独立外部样本**来自 NCAS cfdm 1.11.0.0 教程。运行 `python examples/fetch_ncas.py ncas.nc` 下载并校验指定 SHA-256，再运行 `python examples/demo.py --source ncas.nc --output ncas-results`。该文件包含 4 个站点和 24 条湿度观测，实际分站计数为 3、7、5、9。已运行两个方向并核验恢复文件全部 7 个变量。仓库仅保存结果，原数据由 NCAS 提供。[上游教程](https://ncas-cms.github.io/cfdm-docs/1.11.0.0/tutorial.html#sample-datasets) · [运行记录](evidence/v1-ncas.jsonl)
- **验收**运行 `python evidence/probe.py` 和 `python -m unittest discover -s tests -v`。本项目使用 Python 3.12.14、NumPy 2.3.5、SciPy 1.17.0 实测。安装有 netCDF-C 时，测试还会从系统库独立读取输出，以验证标量和不限长记录变量能共存。[测试输出](evidence/v1-tests.txt)

## 压缩外部档案

完成上方 NCAS 样本下载后，运行下列命令即可保留压缩格式，检查索引版并与原件比较。每次发布会重开最终 gzip，验证完整性和所有变量。损坏或截断的压缩输入会返回 2。

```sh
python examples/demo.py --source ncas.nc --output gzip-results --gzip
python ragged.py audit gzip-results/indexed.nc.gz
python ragged.py verify ncas.nc gzip-results/restored.nc.gz
```

NCAS 的 24 条观测在这个流程中完成双向转换，恢复 7 个变量。gzip 流解压后超过 8 MiB 会使用临时磁盘提供随机读取；转换阶段仍需容纳数据数组。输出目录需要暂存原始 CDF 及 gzip 版本所需的空间。[外部数据实测](evidence/v3-ncas-gzip.jsonl) · [最终 15 个测试组](evidence/v3-tests.txt)

## 适用文件与判断依据

支持单个根数据集的 NetCDF classic CDF-1 和 64-bit offset CDF-2，要求多站 `featureType=timeSeries`，且恰有一条合法的计数或索引变量。计数变量允许零和缺测标记代表空站，恢复时保留原始编码。已分配记录的时间须在各站内严格递增。时间的显式/隐式填值、missing_value、有效区间和打包属性在原编码域内校验。支持 standard_name、axis 或常见参考时间单位识别，_Unsigned=true 时间编码会被拒绝。对磁盘上的设备数据使用原始编码，重排沿样本所在轴进行。数组载入内存，需预留输入、重排结果和输出复核的空间；当前面向可装入内存的归档。

布局审计覆盖站点 ID 的维度及唯一性、计数覆盖范围、索引边界、坐标与辅助变量引用、时间顺序和边界维度。未完成的 indexed 流可以有尚未分配站点的预留样本；当前工具会说明这种状态并拒绝转换。缺少推荐站号或明确时间标记时输出警告。NetCDF-4、嵌套 profile 及全套 CF 合规检查超出本版范围。

第一次转换使用稳定分组或按站计数展开。额外记录占每个样本四字节，并带源布局变量名、类型、属性及原始空站编码。SHA-256 绑定布局、位置表和站点归属，可检测影响恢复的意外变动。逆转换消耗这些信息并恢复源结构。科学变量在转换中可以保持现有缺测和精度；要检查中间文件是否改过观测值，应在逆转换后运行 `verify` 与原文件比较。

## 需求与对照

| 参照 | 已核实的能力和需求 | 本项目的取舍及检验证据 |
| --- | --- | --- |
| [TU Wien ASCAT 转换模块](https://ascat.readthedocs.io/en/latest/_modules/ascat/cf_conversions.html) | 阅读公开实现，按站索引排序并生成 counts，反向通过重复站索引展开。两个步骤支持面向站点的读取。 | 原交错顺序无法仅由 counts 推回；本项目保留显式位置表，并测试实际原始顺序恢复。ASCAT 还覆盖 point 和密集布局。 |
| [NCAS cfdm](https://ncas-cms.github.io/cfdm-docs/1.11.0.0/tutorial.html#discrete-sampling-geometries) | 教程展示将 ragged 数据解释为科学场；已实际读取其二进制样本。 | 本工具提供文件级重排、逐变量比较，对 cfdm 的广泛科学场建模没有同等覆盖。 |
| [Unidata netCDF-Java](https://docs.unidata.ucar.edu/netcdf-java/5.11/userguide/cf_dsg_encoding_ref.html) | 对照官方 timeSeries 编码表审核了站维、样本维、counts 和索引的关系。 | CLI 在具体变量上报告错误，测试另以 netCDF-C 检验物理格式。本轮未运行 Java 服务。 |

CF 1.13 §9.3.3、§9.3.4 和附录 H.2 直接描述了各站长度不一的归档和实时交错写入。此需求来自标准所列工作流程，未将合成数据表述为生产部署。[CF 1.13](https://cfconventions.org/Data/cf-conventions/cf-conventions-1.13/cf-conventions.html)

## 研发记录

P05 项目负责人为本批 `/root/p05`。目录 `cf-ragged-repack--7f16ad890e--p05`。主体和可安装命令位于 [ragged.py](ragged.py)。各阶段的目标、改动、复验方式和遗留问题见 [阶段记录](evidence/stages.md)。
