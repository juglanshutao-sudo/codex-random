# SEG-Y Tracebook · 地震道目录

将地震文件的卷头与每个道头编成 SQLite 清册。地球物理资料管理员可离线查看原始坐标和缩放后的坐标、导出道几何 CSV，或查出特定一道中若干样本在原文件的字节位置。建库逐道跳过振幅区，查询可独立于原始大文件运行。

随附加拿大 Abitibi–Grenville SOS Line 4 反射剖面的卷头与前三条完整道。第二道的第 100 个样本占用字节区间 **[22480, 22484)**，实际四个字节为 `40 5b 70 2a`。目录仅将该编码标记为 IBM 浮点。成果：[野外样本清册](evidence/field.csv) · [变长 rev1 清册](evidence/variable.csv)。

## 使用

需要 Python 3.9 或更新版本，包含标准库 sqlite3。验证环境为 Linux、Python 3.12.14。以下命令从本项目目录执行，建库目标需要是一个新文件。

```sh
python3 tracebook.py build examples/sos4-prefix.sgy survey.sqlite --allow-rev0
python3 tracebook.py info survey.sqlite
python3 tracebook.py list survey.sqlite > geometry.csv
python3 tracebook.py locate survey.sqlite 2 100 1
```

返回的 `start_byte` 从 0 起，`end_byte` 是区间后的第一个字节。命令行道号指文件内物理顺序，从 1 起。后两个参数分别是一道中的首样本编号（从 1 起）和连续样本数。CSV 中的 `seq_line` 则保留道头中的测线序号。用下列命令独立检查该次定位或构建 rev1 示例。

```sh
od -An -tx1 -j22480 -N4 examples/sos4-prefix.sgy
python3 examples/make_variable.py variable.sgy
python3 tracebook.py build variable.sgy variable.sqlite
python3 tracebook.py list variable.sqlite
./verify.sh
```

## 解释清册

- `header_byte`、`data_byte`、`end_byte` 分别指道头开始、载荷开始和载荷结束后的字节。`ns` 是本道样本数，`interval_us` 是时间数据道头采样间隔字段的原值。其他域数据须按生产者说明解释间隔。
- `sx/sy` 为震源坐标，`gx/gy` 为检波点组坐标，`cdpx/cdpy` 为 rev1 共深度点坐标。每项都保留原始整数；正倍率乘、负倍率除、零按一处理。非标准倍率保持原始字段并留空派生坐标。未知单位仍保留数值；SOS4 示例的单位码为零，无从据此判断 CRS。长度单位由卷头测量系统与道头单位码共同解释；角秒、十进制度和压缩 DMS 按源单位输出。
- 默认支持未加带标的 big-endian rev1.0、240 字节道头、格式码 1/2/3/4/5/8、已知个数的扩展文字头和以 EndText 收尾的未知个数扩展头。定长标志为 1 时须满足卷头与道头采样数及间隔一致；变长场景始终使用道头采样数。格式码决定字节宽度，所有振幅保持原编码。
- 传统卷需要显式 `--allow-rev0`；其扩展头与 rev1 专有字段按旧版处理。工具依靠文件大小、格式码、修订字和逐道边界检测结构错误。目录代表建库时的文件布局，样本查询时应使用当时的原文件。Rev2、带标签的磁带镜像和厂商自定义道头不在本工具支持范围。
- 中断、截断、固定长度矛盾或输出名称冲突均不会发布半成品。新目录通过与目标同目录的临时 SQLite 文件及硬链接一次发布，文件系统需支持硬链接。已有目录可改用新文件名重建。

## 需求依据与参照

2026-12-01 查阅以下一手资料。卷头/道头检索、绕过不规则几何、核对坐标的工作流程已有公开实现；让管理员离线传递可回查字节位置的小目录，是本项目据此作出的具体设计推论。未进行用户访谈。三个工具均查阅文档或源码，本轮没有运行其二进制。

| 查看内容 | 对本工具的直接影响 | 仍有的能力差距 |
| --- | --- | --- |
| [ObsPy 的 SEG-Y 读取入口](https://github.com/obspy/obspy/blob/master/obspy/io/segy/core.py) 的 headonly 及延迟展开头字段选项 | 编目无需搬运所有波形，扫描与按道访问分开 | ObsPy 还能解码样本并提供科学处理对象 |
| [segyio 的未结构化文件访问](https://github.com/equinor/segyio/blob/main/README.md) 中 ignore_geometry 的说明及示例 | 使用物理道号建主键，几何空缺或重复仍可查询 | segyio 还提供三维轴、切片和数组访问 |
| [Seismic Unix 的 surange 实现](https://github.com/JohnWStockwellJr/SeisUnix/blob/master/src/su/main/headers/surange.c) 处理震源、接收点与标量的方式 | 保留原值并同时给出有单位的缩放值 | 该工具提供整线极值，本工具导出逐道可复查清册 |

结构、长度策略及扩展文字头终止规则依据 SEG 技术标准委员会 2002 年 rev1 标准的 §§5–7 与表 2、3。从 IRIS 托管的 PDF 实际读取相关页。规格文本版权归 SEG，本仓库没有复制标准 PDF。[SEG-Y rev1 PDF](https://www.iris.edu/hq/es_course/content/2010/wednesday/seg_y_rev1.pdf)

## 样本、授权与复核

`examples/sos4-prefix.sgy` 原样节录自然资源部 SOS4 偏移剖面 `sos4_mig.sgy` 字节 0–58331，未改写卷头。原件 95,693,380 字节，节录 58,332 字节，节录 SHA-256 为 `0d1769223fed5807cd29f027e9f35e1feabb726085959558c0b448b8af3819d7`。Contains information licensed under the Open Government Licence – Canada. 来源为 Natural Resources Canada, Abitibi Grenville SOS Seismic Reflection Line 4。[数据目录](https://open.canada.ca/data/en/dataset/ae04dfab-0a6f-5082-9ac4-4db0dbfe04d2) · [原始 SEG-Y](https://ftp.geogratis.gc.ca/pub/nrcan_rncan/vector/lithoprobe/segy/ag/sos4_mig.sgy) · [许可](https://open.canada.ca/en/open-government-licence-canada)

另一个 rev1 数据集由项目自己的 Python 脚本生成，用于刻意覆盖变长、正负坐标倍率与扩展头，数据不代表野外观测。程序、夹具脚本和测试均为本项目原创，没有复用参照工具代码。所用工具为 Python、SQLite、命令行 HTTP 客户端、pdftotext 与标准库 unittest。P07 负责人（`/root/p07`）完成 V0 探查、真实样本取证与 V1 实现。批次主智能体（`/root`）接续实现 V2 的 EndText 修复与 V3 的目录审计。`/root/p09` 独立审查 V1，随后复验修复和新增功能。[独立评审记录](reviews/p09.md)

[阶段、实测结果与审查状态](STAGES.md)。验收覆盖真实片段建库、独立进程重开、几何导出、跨道拒绝、截断定位、未知扩展头数和既有目标文件保护。

### 重开档案后核对目录

运行 `python3 tracebook.py audit book.sqlite survey.sgy`，将当前卷头和每道实际物理位置、采样数、间隔及坐标与保存的目录逐项比较。第一项不一致包含道号、字段和两边的值。它可以检出文件长度相同而坐标已改写的情况；样本载荷的逐字节身份须用文件摘要另行核对。
