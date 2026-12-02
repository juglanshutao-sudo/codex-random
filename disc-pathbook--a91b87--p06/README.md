# 光盘路径双账 · Disc Pathbook

发布归档镜像前，核对烧录时写入的目录索引是否还能描述盘上的目录。工具从主卷描述符出发，沿目录记录读出实际路径，再分别解释小端 L 表、大端 M 表与声明存在的备份表。发生分歧时，输出路径、记录字段、绝对字节偏移和扇区号，便于回到镜像制作环节复查。项目由批次 20261201-a91b87 的 P06 负责人开发。

## 先看一次实际检查

只需 Python 3.10 或更高版本，无第三方 Python 包。已用 Linux 和 Python 3.12.14 运行以下命令。

```sh
python3 demo/replay.py
python3 disc_pathbook.py archive.iso
python3 disc_pathbook.py archive.iso --json > archive-report.json
python3 -B -m unittest discover -s tests -v
```

第一条命令从附带的压缩镜像恢复一张分区资料盘，并在临时副本中改动大端表的一个目录地址。原始盘有 4 个目录和 2 条文件记录，修改后的盘仍能从根目录读到同样的路径。报告指出 `/MAPS` 在大端表中指向第 25 扇区，目录记录则指向第 24 扇区。这条报告可直接定位两处字节。

```text
table.extent  M  byte 43020 (sector 21)  /MAPS  table LBA 25; directory LBA 24 at byte 47174
```

[真实终端输出](evidence/session.txt) · [完整 JSON 样例](evidence/reports.json)

## 命令行为

| 退出值 | 含义 | 下一步 |
| --- | --- | --- |
| 0 | 已检查范围内目录三方一致 | 将报告与本次制盘版本一同保存 |
| 1 | 检出结构分歧或越界 | 按报告中的扇区和字段核对原始镜像，修正制盘流程后重测 |
| 2 | 无法完成检查 | 查看 `reason`，确认输入格式、可读性与规模 |

JSON 含 `status`、`volume_id`、`volume_blocks`、`path_tables`（各副本的完整行数）、`directories`（绝对主卷路径、LBA、扩展属性块数、数据长度、目录记录偏移）和 `diagnostics`。扇区号、字节偏移从 0 起算，路径表内的父序号从 1 起算。每条诊断的 `source` 指示 PVD、目录记录或具体路径表；`tree.unindexed` 的偏移指向缺少索引的目录记录。不同镜像的偏移会变化。

核心检查包括双端序数值冲突、必需路径表缺失、可选表副本、路径表父行及目录 extent、重复路径与目录别名、点/父目录链接、记录跨扇区、目录尾部填充和截断。L/M 表内容相同时，仍分别同目录树核对，能发现两表共同写错父目录的情况。出现双端序数值冲突时，后续诊断使用小端值继续；应先核查初始冲突。最多展示前 200 条明细，`diagnostic_count` 给出总数。达到目录数量、路径长度或解析记录的工作上限时返回退出值 2，报告包含已读部分。

## 输入范围

使用单卷、单会话、每扇区和逻辑块均为 2048 字节的 ISO 9660 数据镜像；工具以只读方式映射输入，无须挂载。选取第一份主卷，检查基本 ISO 命名空间。Joliet 名字、Rock Ridge 重定位后的逻辑视图、UDF、原始 2352 字节 CD 扇区、多卷以及其他逻辑块大小超出范围。请提供在检查期间内容稳定的常规文件。完整性结论限于本工具核对的目录与索引字段；文件载荷、哈希、引导目录和完整标准符合性需要其他检查。

## 参照、需求与验证

- **ECMA-119 第五版。** 阅读了目录层级、路径表序号、两种端序、目录记录与路径表记录的规范，依照 §§7.8–7.9、9.1、10.1、10.4 实现三方核对。核对范围限定在以上列出的字段。[标准原文](https://ecma-international.org/wp-content/uploads/ECMA-119_5th_edition_december_2024.pdf)
- **isovfy 与 isoinfo。** 查看了两项工具共用的维护手册。手册记载早期 genisoimage 实际生成错误推动了 isovfy 的多项检查。归档或发行人员已有检查目录、查看路径表的工作流程，这里为其添加可在 CI 中保存的逐字段交叉证据；本环境没有安装这两个程序。[工具手册](https://manpages.debian.org/bookworm/genisoimage/isovfy.1.en.html)
- **pycdlib。** 阅读了现有镜像目录遍历示例。它区分基本 ISO、Joliet、Rock Ridge 和 UDF 的路径；本项目显示基本 ISO 目录名，目录树可用独立读取器比对，扩展视图不在此次承诺内。[示例](https://clalancette.github.io/pycdlib/example-opening-existing-iso.html)
- **libarchive 3.7.4。** 在本机实际调用 ISO writer 创建样本，并使用独立 reader 枚举五个原始条目。示例保留原始生成物及测试辅助程序。参考 reader 的成功只能确认可遍历性，两个路径表仍单独核对。[独立枚举](evidence/independent-listing.txt) · [生产及读取脚本](demo/archive_oracle.py) · [libarchive](https://www.libarchive.org/)

## 复现和来源

`demo/field-disc.iso.gz` 是项目自建的目录和两段文件名文本，经系统 libarchive 生成后压缩。示例生成和读取脚本使用 Python 标准库 ctypes；只有生成另一份镜像或独立读取时需要系统 libarchive（BSD 许可），日常检查与示例回放仅需 Python。项目脚本和合成样本由本项目编写，未内嵌外部源码或标准内容。

```sh
python3 demo/archive_oracle.py create /tmp/field-new.iso
python3 demo/archive_oracle.py list /tmp/field-new.iso
python3 demo/probe.py /tmp/field-new.iso
python3 disc_pathbook.py /tmp/field-new.iso
```

首次生成时选择尚不存在的路径。libarchive 可在主卷写入生成日期，重新生成的镜像目录与内容可比，完整文件的字节哈希可能不同。随附的压缩样本固定，回放使用这份样本。

V0 核心探针在真实镜像上从 PVD、L、M 和根目录自身记录独立读到根扇区 23。[V0 原始结果](evidence/v0.json)

V1 作者测试覆盖嵌套树、M 表 extent 错位、可选副本、L/M 同时写错父目录、目录双端序冲突、截断和不支持的块大小。演示同时执行成功和分歧两个 CLI 分支并核对退出值。

### 同序错误与多扇区镜像

V2 根据独立审查复现了两表共同交换同父目录、同时修正子目录父号的样本。V1 将它判为一致。当前版本按 ECMA-119 §7.9.2 独立检查每张表的层级、父行号和目录标识符顺序，目录标识符依规范以空格补齐比较。该样本返回退出值 1，L 和 M 各给出一条 `table.order`。每条指向当前字段，并附上一条记录的对应字段。可运行以下命令复验。

```sh
python3 -B -m unittest discover -s tests -k same_wrong_order
```

V3 增加了指向对照字段的结构化 `related`。例如 `table.extent` 的主位置是路径表 extent 字段，`related.offset` 指向实际目录记录中的 extent 字段，二者分别带有来源、扇区和路径。双端序冲突同样列出两个字段；普通文件或子目录的数值冲突报告关联到具体条目。在 [JSON 回放](evidence/reports.json) 中可以直接提取这些位置。

另附一张由 libarchive 生成并独立枚举的宽目录镜像。它有 193 个目录和 2 条普通文件记录，根目录占 4 个扇区，两张路径表各有 2314 字节，均有跨扇区行。V3 测试分别改动根目录第 4 扇区的 `/F189` 和两张表尾的同名不同父条目。前者能定位大小端字段，后者能指出父序错误。两组原始目录与映射都能完整读回。[宽目录实测记录](evidence/wide-oracle.json) · [12 项作者复测](evidence/author-tests.txt)

```sh
python3 demo/archive_oracle.py create /tmp/other-wide-disc.iso --wide
python3 disc_pathbook.py /tmp/other-wide-disc.iso --json
python3 -B -m unittest discover -s tests -v
```

[独立评审与最终复验](reviews/README.md)
