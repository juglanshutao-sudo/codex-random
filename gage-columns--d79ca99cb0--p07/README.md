# Gage Columns

从 USGS NWISweb 的历史 RDB 快照导出观测长表，并根据长表、行备注与表头重建原始文件。适合需要在共享数据前检查同一时刻多条序列、估算说明和发布状态的分析人员。Python 3.10+，仅使用标准库，运行时可完全离线。

## 试用

```sh
python gage.py inspect examples/chattooga.rdb
python gage.py csv examples/pairing.rdb > observations.csv
python gage.py export examples/chattooga.rdb chattooga.zip
unzip -p chattooga.zip observations.csv | head -4
python gage.py verify chattooga.zip
python gage.py restore chattooga.zip recovered.rdb
cmp examples/chattooga.rdb recovered.rdb
```

真实样本包含 31 天的平均流量。第 4 列保存观测文本，第 5 列有 30 个 A 和 1 个 P。完整列名用于配对，例如 `03_00060_00003` 仅取自身后缀为 `_cd` 的列；同一参数和统计的另一记录器仍有独立 DD。数据值保留原始字符，包括前导零、尾随小数零、Ice、空字符串及空格。电子表格导入时请将所有原始值与标识符列指定为文本。

## 复核两次导出的修订

同一站点秋季回拨时会出现两个相同的本地时刻。下例中，同一传感器的 EDT 记录只从 P 改为 A；EST 记录从 1.40 改为 1.45，同时从 P 改为 A。先把两次采样归档，再输出逐观测对照表。

```sh
python gage.py export examples/revision-before.rdb before.zip
python gage.py export examples/revision-after.rdb after.zip
python gage.py compare before.zip after.zip > revisions.csv
```

`compare` 先验证两份 ZIP 的源文件 SHA-256 与记录一致性。标准输出为 CSV，标准错误给出两份源摘要及按观测键计算的计数。表头移动、记录重排和备注变化不会被计入观测修订。完全相同的观测只计入 `unchanged` 汇总。

匹配字段为报告机构、站号、本地时间原文、时区原文及列存在状态，以及 DD、参数代码和可选统计代码。时区列缺失和明确填空作为不同状态。时间与数值均按原文比对，`9` 改为 `9.0` 会报告为精度表示变化所在的 `value` 项。传感器标识改变会分别出现删除与新增。区分 `added`、`removed`、`value`、`qualifier` 和 `value+qualifier`，前后各保留物理行号和值/限定符列号。某一侧没有该观测时，该侧的来源行号为空。

任一侧出现重复键，一组候选均标为 `ambiguous`，逐侧逐条列出，不推定对应关系。机构、站号或时间为空白时，候选标为 `incomplete-key`，可根据行号回查。摘要按键计数，候选行数可能大于键数。[示例 CSV](evidence/v3-comparison.csv) · [示例汇总](evidence/v3-summary.txt)

## 打开存档

| 文件 | 用途 |
|---|---|
| observations.csv | 每一源数据行 × 每条序列一行，提供站点、原始时间及时区、描述符、参数和统计代码、原始值、标记及其列坐标。 |
| context.csv | 每个源行的所有普通字段，包含原始站号、时间，以及未作为序列识别的自定义备注。 |
| manifest.json | 保存表头、类型、注释、空行、各行结尾、UTF-8 BOM 状态和原字节的 SHA-256。观测行在布局中以 null 占位。 |

`source_line` 为源文件物理行号，`value_position`、`qualifier_position` 均从 1 开始。代码列缺失对应 `no-column`，代码列存在且为空对应 `blank`，非空对应 `present`。组合标记如 `A,e` 逐字保存，意义以原文件注释为准。Gage Columns 的完整性核验会重建源数据，并交叉检查派生标识、行序与存档记录的 SHA-256。该校验适用于意外修改，信任来源另以发布方提供的哈希或签名为准。

## 输入和写出约定

- 单表头的 legacy NWISweb 日值或瞬时值时间序列表。要求唯一列名，含 agency_cd、site_no、datetime。可有 tz_cd 及其他普通列。
- 数字描述符 + 五位参数 + 可选五位统计，用下划线连接。源表头与类型行完整保留，类型支持正整数宽度加 s、n 或 d，大小写皆可。程序不据此截短或转换文本。
- UTF-8（可带 BOM），LF 或 CRLF，每行用一个 tab 分隔相邻字段；末尾空列须保留最后一个 tab。首字符为 # 的整行是注释。多个表头、重复名称、错列数、孤立标记和无法识别的数字开头字段将触发错误。
- 自由注释原样归档。inspect 把符合 `# DD 参数 [统计] 描述` 的行作为展示标签，身份以列名为准。
- 文件按内存内快照处理。导出/恢复使用同目录临时文件并以硬链接发布，只接受尚未存在的目标名；需要本地文件系统支持硬链接。错误退出码为 2。分析时可另存排序、编辑后的 CSV，保留 ZIP 内的原序以供恢复。

[数据来源与许可](examples/SOURCES.md) · [设计依据与范围](docs/design.md) · [验证记录](evidence/rounds.md)

## 验证

```sh
python evidence/v0_probe.py
python -m unittest discover -s tests -v
```

## 独立验收与本批展示

[已审源码、发现与复验](REVIEW.md) · [批次交付记录](../_lab/batches/20261202-d79ca99cb0/DELIVERY.md) · [作品展览](../_lab/batches/20261202-d79ca99cb0/index.html)
