# 行星档案字段取样 · Orbital Fieldcut

面向需要核对仪器通道的行星数据研究人员。给定相邻的 PDS4 XML 和二进制文件，先查看记录及重复组结构，再抽取目标通道。每个数值既有可绘图的 CSV 行，也能回到原文件的一段确切字节。运行需要 Python 3.10 或更高版本，主程序只用标准库。

## 抽取最后两条记录中的角点通道

在此目录执行以下命令。结果目录须尚未创建，父目录须已存在。

```sh
python fieldcut.py inspect fixtures/test_group_fields.xml
python fieldcut.py extract fixtures/test_group_fields.xml \
  --table three_group_fields --field g1/g1/f2 \
  --records 20:21 --groups 10,4:5 --out my-corners
```

这里从第二张表选择记录 20–21、外层重复组的第 10 次、内层的第 4–5 次，以及该内层组声明的第二个字段。每条记录、每个组内的选择均按升序排列。两个字段都叫 `PIXEL_CORNER_LON`。声明路径中的 `g1` 是当前父项下按 XML 顺序数的第一个组，`f2` 是第二个字段。组实例另用 `--groups` 选定。可用唯一字段名代替路径，若有重名，诊断中列出可选路径。表标识也可写成带引号的 `'#2'`。

打开 [样本 CSV](sample/last-corners/values.csv) 和 [字节证据](sample/last-corners/evidence.json)。末行数值为 **30.583614407903305**，单位标签是 `deg`。给定表起点 16800、记录宽 880、外层步距 88、内层位置 9 和步距 16、字段位置 9，记录 21、实例 (10,5) 的起始字节为 `16800 + 20×880 + 9×88 + (9−1) + 4×16 + (9−1) = 35272`。Python 可单独回读该值。

```sh
python -c "from pathlib import Path; import struct; b=Path('fixtures/test_group_fields.dat').read_bytes()[35272:35280]; print(b.hex(), struct.unpack('>d', b)[0])"
# 403e9567c0fb6b4a 30.583614407903305
```

## 选择和解释结果

- 记录号和实例号均从 1 开始。单号 `3`、含两端区间 `3:8`、带引号的 `'*'` 都可使用。多层实例从外到内写作 `--groups '*,2:4'`，省略时遍历各层。表的 offset 从 0 开始，每层 location 从 1 开始。
- 组长度包含全部重复。程序以 `group_length / repetitions` 为一个实例的步距，逐层加上起点与步距，在文件中直接 seek。布局允许间隙。固定宽度的有符号和无符号整数支持 1、2、4、8 字节，IEEE 754 浮点支持 4、8 字节，多字节类型按标签区分大小端。
- 每次导出创建一个新目录。CSV 给出表、字段路径、记录、各层实例、原始数值、单位标签及绝对起止位置。JSON 文件的 metadata 含标签 SHA-256、实体文件名和大小、完整字段定义与选择条件。samples 内的 `[start,stop)` 包含起始字节，结束字节位于范围之外。`hex` 保留磁盘字节顺序。
- 数值是存储值解码的结果。标签中的 scaling_factor、value_offset 和 Special_Constants 作为元数据原样记录，应用物理单位换算、掩码和缺失值策略由研究者决定。NaN、无穷大在 JSON 中写作字符串 `NaN`、`+Infinity` 或 `-Infinity`。IEEE 原始位模式在 hex 中。
- `inspect --json` 适合后续程序使用。第一张公开样本表的 `Record_Binary` 写着 `groups=12`，其下实际只有一个组。inspect 显示此警告，extract 对该表默认退出 2。研究者检查标签后可明确按实际 XML 子项解读，其警告也会进入导出的证据。

```sh
python fieldcut.py extract fixtures/test_group_fields.xml \
  --table two_group_fields --records 1 --groups 1,1 --field g1/g1/f1 \
  --allow-count-mismatch --out first-cell
# 第一个值为 267.01802737462884，取自 [0,8)。
```

只处理本地同目录的 detached File_Area_Observational/Table_Binary。对所选表先检查布局与整表长度。重叠、越界、步距无法整除、截断、packed bit、未知类型以及乱序区间均报错；计数覆盖开关仅放宽子项计数。标准错误显示原因，失败退出码为 2。谱阵列、变长字段、压缩实体和对完整 PDS4 模式的合规审查超出本版范围。不同表可共享同一实体。自定义科学标签的覆盖限于上述定长类型及定位规则。

## 设计依据与验证记录

NASA Extract Table 操作文档展示列目录、按编号选表、选字段和 CSV 导出。这些操作对应本工具的 inspect、表标识及字段路径选取。附加的组实例与绝对字节范围服务于重名通道核查。此处的工作流依据公开文档和真实测试产品设计，未进行用户访谈。[NASA Extract Table 操作指南](https://pds-engineering.jpl.nasa.gov/wp-content/uploads/development/pds4/8.1.0/preparation/pds4-tools/operate/index.html)

PDS4 数据字典将 group_length 定义为包含重复项及填充的总长度，field_location 从 1 起算。该约定、不同记录宽度及跨表 offset 构成定位难点。另一难点是同一表多层重复、同名字段及错误标签的证据保留。公开测试产品提供两个记录宽度、出现序号和末端字节的可重复核验。[PDS4 数据字典](https://pds.nasa.gov/datastandards/documents/dd/v1/PDS4_PDS_DD_1O00.html) · [公开标签](https://github.com/Small-Bodies-Node/pds4_tools/blob/686ca0b31628f6d7ba40a54da9626a90cb3a33a7/pds4_tools/tests/data/test_group_fields.xml)

| 阶段 | 目标及实际结果 | 文件与限制 |
|---|---|---|
| V0 定位试验 | 对 35,280 字节实体手工构造两表首尾地址，用 struct 解码；第二表从 16800 开始，为 0.0，最后一段恰好结束于 35280 | [探针](verification/probe.py)、[原始输出](verification/v0.json)。仅四个已知位置 |
| V1 端到端 | 实现目录、选择、定址、双格式导出和失败诊断。整记录 oracle 枚举全部 4,410 个值，对齐每行 CSV 和 JSON。另验 18 种编码、异常及已有输出保护 | [复测脚本](verification/check.py)、[运行记录](verification/v1.txt)。数值编码覆盖来自自制布局 |
| V1 上游交叉核验 | 使用公开 pds4_tools 1.4 的 no_scale 模式，按声明位置和实例坐标从其五个字段数组中逐值取数；全部 4,410 项相同 | [上游读取器对照](verification/public_reader.py)、[运行记录](verification/public_reader.txt)。两个读取器共用该公开样本 |

```sh
python verification/probe.py
python verification/check.py
# 需要独立读取器对照时，在已安装 NumPy 和 pds4_tools==1.4 的环境执行
python verification/public_reader.py
```

## 样本与许可

fixtures 中的 XML 和 DAT 原样来自 University of Maryland / Small Bodies Node 的 pds4_tools，已核对不可变提交的字节。XML 自述由 MAVEN/IUVS 产品改为功能测试用途，不能用作科学观测结论。原仓库版权为 2015–2024 University of Maryland，随作品提供完整 [LICENSES](fixtures/LICENSES)。本项目其余命令行代码、负例、测试和示例导出由本批编写或生成。[源仓库定版目录](https://github.com/Small-Bodies-Node/pds4_tools/tree/686ca0b31628f6d7ba40a54da9626a90cb3a33a7/pds4_tools/tests/data)

## 用原始档案复验一次摘取

`python fieldcut.py verify fixtures/test_group_fields.xml sample/last-corners` 按已保存的表、路径、记录及组选择重做摘取，逐字节对照 CSV 和 JSON。样例包含四个值。接手者可以确认文件的其余 35,248 字节与该次取样的原始实体一致。

- V2 依独立评审意见检查 File 声明的字节数和 MD5，并在新产物中记录整个实体的 SHA-256。改变不在摘取范围的首字节也会被正确的 MD5 声明检出。
- V3 加入离线重放命令，让接手人从标签和原始数据核验两份导出物。运行 `python verification/archive_check.py` 覆盖正常回放、改写 CSV、改写未选字节及不符的声明长度。[原始输出](verification/archive.txt)
