# Sheet Provenance · 可逆数据表合并

把多份字段、列序和分隔符各异的观测记录合成一张可分析的 CSV。每行保留来源、记录序号及原文件起止行。交接时交付一个 ZIP，接收者可以导出统一表，也可以单独还原任一来源的原始字节并核对 SHA-256。反向重建使用统一表中的值，包内只需附加列映射、排版信息和主动排除的字段。

## 从样本开始

在本目录使用 Python 3.9+ 的标准库。以下命令在 Linux 上执行，输出文件名需尚未被占用。示例包已随源码提供。

```sh
python3 sheet_provenance.py verify examples/palmer/observations.zip
python3 sheet_provenance.py export examples/palmer/observations.zip measurements.csv
python3 sheet_provenance.py restore examples/palmer/observations.zip 2008 recovered.tsv
cmp recovered.tsv examples/palmer/season-2008.tsv
python3 sheet_provenance.py assemble examples/palmer/mapping.json my-study.zip
```

这组样本含 344 条真实企鹅观测。演示按年份划分，并人为改变每份导出的列序、标签、编码、换行或引号，以复现跨年合表情境。2008 年的 `sex` 在统一表中留空，其原值仅用于回还。三种编码和排版形式由随附原始观测表生成，测量值保持原样。[数据说明与归属](examples/palmer/SOURCE.md)

## 接入自己的数据

建立 UTF-8 JSON 配置文件。`fields` 决定统一表列序。每个来源指定唯一字符串 ID、相对配置文件或绝对路径、单字符分隔符、编码，以及原始表头到目标字段的一对一映射。映射必须列出源表每个表头，显式 `null` 会把值只存入恢复材料。某来源缺少的目标列在导出 CSV 中为空，清单中保留该来源有无映射的区别。

```json
{
  "fields": ["station", "depth_m"],
  "sources": [{
    "id": "survey-A",
    "path": "samples.tsv",
    "delimiter": "\t",
    "encoding": "utf-8",
    "map": {"SITE": "station", "depth (m)": "depth_m", "operator": null}
  }]
}
```

配置项支持 `utf-8`、`utf-8-sig`（有无 BOM 均可）、`latin-1`、`cp1252`。每个来源须有唯一、非空的表头，允许仅含表头的文件。使用双引号和双写转义，允许 CR、LF、CRLF、引号内换行及末行无换行。输入保留原字符串，包括空串、前导零、空格和缺失值标记。用户负责核对单位和字段含义，映射只改标签与排列。检查失败返回 2 并把原因写入 stderr，已有输出受保护。

## 一行怎样追溯

导出表以 `_source,_record,_line_start,_line_end` 开头。记录从 1 开始，表头占第 1 条。带换行的引号字段仍属一条记录，但可能覆盖多个物理行。源文件顺序由配置决定，文件内保留观测顺序。

`table.csv` 是 UTF-8/CRLF 统一表。`manifest.json` 保存每个来源的原始表头及顺序、映射、编码、各条记录的引号位置、行尾及来源专用值。验证器将统一行按来源逆映射，重建全部字节，并和建包时的 SHA-256 比对。两个文件构成完整 ZIP，可用标准压缩工具查看。摘要适于检查意外损坏，真实性需要来自可信渠道的摘要或签名。

本版本在内存中处理输入和包，适合能置入内存的本地研究表。命令按原始顺序还原归档快照。多工作表、行内注释、可变列数、隐式类型转换、单位换算及将后续编辑回写为原始数据，均超出当前输入契约。首个非空记录必须是表头，开头或中间的空白行会触发校验错误。

## 需求、参照与验收

- csvkit 展示了跨年堆叠数据、用来源列标记各批次的实际操作。我们采用相同的逐行来源信息，再提供每源映射和恢复命令。这一需求是基于公开工作流的推断，未开展用户访谈。[csvstack](https://csvkit.readthedocs.io/en/latest/scripts/csvstack.html)
- W3C 的实际树木数据示例把输出记录号关联到原文件记录。本项目在发生跨行字段时同时给出物理行范围。[CSVW §8.2.1](https://www.w3.org/TR/tabular-data-model/#simple-example)
- Frictionless 区分磁盘表示与逻辑值。本工具保留字符串拼写并对逆映射后的磁盘字节校验摘要。[Table Schema](https://specs.frictionlessdata.io/table-schema/)
- RFC 4180 允许字段可选加引号、字段内含行尾，普通重新序列化可能改变原件。行布局是本项目为此保留的附加信息。[RFC 4180 §2](https://www.rfc-editor.org/rfc/rfc4180#section-2)

验收使用命令行入口检查全部 344 条记录的投影字段、三个源文件的逐字节恢复、换行、BOM、重跑、覆盖保护、错误映射及包内数据改动。离线执行以下命令即可复验。

```sh
python3 evidence/probe.py
python3 -m unittest discover -s tests -v
python3 evidence/reproduce.py
```

批次 20261201-33f78d6c，P06 负责人，实用科学数据工具。主程序、测试和复现脚本均使用 Python 标准库。版本和审查证据位于 [研发记录](evidence/STAGES.md)。
