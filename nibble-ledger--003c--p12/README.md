# Nibble Ledger · 定长账务记录中的 COMP-3

迁移或核对大型机定长账务文件时，先用布局指出金额字段，再将二进制导出为可编辑的 CSV。改完金额后可以重建原记录，保留客户标识、填充区、未解释的 EBCDIC 字节，以及仍与新金额同号的历史符号。读出和写入均按十进制数字处理。

示例中第 2 笔的金额位于整份文件的字节 15–17。`00 00 0B` 是带历史负号的零，表格显示为 `-0.00`。将它改为 `-7.25` 后，三个字节成为 `00 72 5B`，其余字段仍可逐字节对账。

## 对账实操：修正 R03 的贷项金额

[这张模拟贷项凭证](examples/correction-r1/README.md)应入账 187.45，原文件记为 178.45，两者都按贷项存成负数。操作员在解码表中只改第 3 条记录的 `amount` 单元格，保留 `record_hex`，保存并重新打开编码结果。样例含原件、编辑后的 CSV、修正后的二进制和独立复算步骤。

```sh
python3 -B compare.py examples/layout.json examples/correction-r1/before.bin examples/correction-r1/after.bin
```

```text
record 3 | amount [27,30) | -178.45 -> -187.45 | sign B -> B
  byte 27: 17 -> 18
  byte 28: 84 -> 74
records=4 changed_records=1 changed_bytes=2 declared=2 undeclared=0
```

原有 `audit` 对这两份文件均报告 4 条合法记录、0 个坏字段。要核对某次编辑，使用上面的只读命令：它按记录顺序配对原件与候选件，列出每个变动字段的前后十进制值、物理符号及实际改变的字节。字节位置从文件首字节的 0 起算，区间含起点、不含终点。数值相同而历史符号改变也会列出，布局之外的改动标为 `undeclared byte`。将这些差异与凭证逐项核对；仅凭 `undeclared=0` 无法认定其他已声明字段均获准修改。

比较退出码为 0（逐字节相同）、1（比较完整且有差异）、2（输入或运行错误）。两端均须为相同布局、相同条数、相同顺序的完整有效记录；按业务主键重新配对不在其范围内。命令逐条读取，用临时文件暂存报告，读到最后一条也通过校验后才输出差异。

[工单 FDEEP-003CD6C1-P12-R1 的独立复核与离线重跑命令](evidence/FDEEP-003CD6C1-P12-R1.md)

## 运行

从本目录运行，需 Python 3.8+ 标准库；本次环境为 Linux、Python 3.12.14。命令以文件为输入输出。以下路径可换为自己的工作目录，`mktemp`、`cmp` 仅用于演示。

```sh
work=$(mktemp -d)
python3 -B ledger.py decode examples/layout.json examples/ledger.bin "$work/ledger.csv"
cat "$work/ledger.csv"
python3 -B ledger.py encode examples/layout.json "$work/ledger.csv" "$work/rebuilt.bin"
cmp examples/ledger.bin "$work/rebuilt.bin"
python3 -B ledger.py encode examples/layout.json examples/edited.csv "$work/edited.bin"
cmp examples/edited.bin "$work/edited.bin"
python3 -B ledger.py decode examples/layout.json "$work/edited.bin" "$work/reopened.csv"
cat "$work/reopened.csv"
```

原样 CSV 及两处修改后的 CSV、二进制样本均在 [examples](examples/) 中。原件 3 行，每行 12 字节。本机读回修改后金额依次为 `-17.09`、`-7.25`、`-0.01`。

## 布局和写入约定

参照 [示例布局](examples/layout.json)。`record_length` 是每条物理记录的字节数，支持 1 至 1,048,576。一个文件使用一种布局。每个字段须给定以下参数。

| 参数 | 含义 |
|---|---|
| `name` | 唯一 CSV 列名。以 ASCII 字母或下划线开头，后续可含数字和连字符。`record`、`record_hex` 为保留名。 |
| `offset` | 字段第一个字节在记录内的偏移，从 0 起算。字段必须落在记录内且互不重叠。 |
| `precision` | 总数字数 p，1–31。字节数为 `p // 2 + 1`；p 为偶数时最高半字节须为 0。 |
| `scale` | 末尾隐含的小数位数，范围 0–p。例如 `S9(3)V99` 对应 p=5、scale=2。 |
| `signs` | 字段级符号策略，取值见下表。 |

| 策略 | 可读末半字节 | 新建或变号写入 |
|---|---|---|
| `preferred` | C 正、D 负 | C 正、D 负 |
| `host` | A、C、E、F 正；B、D 负 | C 正、D 负 |
| `unsigned` | F | F；含负号的文本（含 `-0`）报错 |

这些策略描述可接受的物理符号。带负号的全零字段在有符号策略下均以负零展示和写回。IBM 的首选算术零是 C；这里保留磁盘表示，未模拟具体编译器的算术归一化。符号策略与每个字段的 copybook 及实际生产方约定配套选择。

- **从原件重建**。解码会生成 `record,record_hex` 和各个数值列。`record` 从 1 起算，重编码时必须与行序一致。`record_hex` 是整条记录的原始字节，长度和每个已声明字段都必须有效。编码仅覆写声明的字段；同号保留原符号，变号使用表中默认值。即使是负零也按文本符号判断。
- **从十进制行新建**。CSV 可以只含全部数值列，列序任意。省略整个 `record_hex` 列时，未声明的字节填零。若保留此列，每行须有完整十六进制值。UTF-8 CSV 带标题且列名唯一。使用文本编辑器或按文本导入电子表格，避免软件自行更改 31 位数字或负零。
- **精度**。以 ASCII 数字和可选正负号表示，小数点为 `.`。整数部分必填。小数位不足时补零；超出的位全为零时仍可精确写入。例如金额 `1.2300` 可写入两位小数字段，`1.2301` 报错。溢出、指数、NaN、千位分隔符均报错。
- **错误恢复**。坏 BCD、符号或 pad 的错误带记录号、字段名、从文件起点算的字节偏移及 high/low 半字节。截短记录给出首个缺失字节。批处理遇第一个错误返回 2，修正源文件或布局后可以重试。两条命令在成功后才替换目标文件；输入、布局与输出路径须相异。

工具处理已移除运输封装、按定长顺序拼接的记录。copybook 需人工映射到 JSON；可变长 RDW/BDW、REDEFINES、COMP-6 和字符集转换超出本次范围。错误布局偶尔也能碰巧产生合法数字，因此仍应与来源系统的总账或样本核对。

## 验证与真实数据

```sh
python3 -B -m unittest -v
# 可选联网复现，下载约 30 MB 固定版本的上游公开样本，临时文件需约 110 MB
python3 -B verify_aws.py
# 若已有这两个文件，可离线核验
python3 -B verify_aws.py /path/to/COBPACK.OUTFILE.txt /path/to/COBPACK.ASCII.txt
```

单元与 CLI 测试覆盖 IBM/GnuCOBOL 的独立常量，31 位数，负零，6 种宿主符号，错位半字节，空批次，布局重叠，输入列缺失，尾部截断，失败时保留既有输出，以及成功修改后再次打开文件。

另用 [AWS 示例布局](examples/aws-layout.json) 读取 AWS 提供的 150 字节定长文件。逐行比较其参考文本的 6 个 packed 列（整数值比较），再从导出的 CSV 重建整个文件，以实际文件内容比较所有字节。89,280 条记录的 535,680 个字段数值一致，重建的 13,392,000 字节全部一致。详情和命令见 [验证记录](evidence/stages.md)。

## 为什么做、与什么比较

2026-12-02 查阅以下材料。AWS 的公开流程会按 copybook 派生的布局切开 EBCDIC 文件，将 packed 字段导为文本后与参考文件比对。Cobrix 的迁移使用者在 Azure Databricks 解析 IBM 大型机数据时提出了保留来源元数据以便排错的需求。后者是具体使用场景的公开记录。由这些工作流程推断出的本项目目标是让局部字段的人工修改可按物理记录复核。示例和测试实际检验了能否保留这些字节。 [AWS 工作流](https://github.com/aws-samples/mainframe-data-utilities/blob/5fc427629e51b87d4c6310860cac6f93c0eb756c/docs/99-README-v1.md) · [Cobrix #755，2025-03-25](https://github.com/AbsaOSS/cobrix/issues/755)

| 实际查看的参照 | 借鉴、验证与差距 |
|---|---|
| IBM Enterprise COBOL for z/OS 编程指南 | 阅读 6.4 表 6 的正、负和无符号物理字节，以及 6.5 的 NUMPROC 符号章节。固定字节作为独立测试预期。当前工具只解释数据表示；未在 IBM 主机运行 COBOL 编译器，也不执行 MOVE 或算术语义。[6.4 表 6](https://publibfp.dhe.ibm.com/epubs/pdf/igy6pg40.pdf#page=87) · [6.5 指南](https://www.ibm.com/docs/en/SS6SG3_6.5/pdf/pgmvs.pdf) |
| GnuCOBOL Programmer’s Guide，USAGE | 阅读手册对偶数位前置空半字节、传统正负号以及 `PIC S9(3) = -15` 的说明，采用独立字节 `015D`。手册还记录了特定 MinGW 实现的符号差异；这个项目只提供表列的明确策略。本机未运行 GnuCOBOL。[文档](https://gnucobol.sourceforge.io/HTML/gnucobpg.html) |
| AWS Mainframe Data Utilities | 阅读 v1 工作流、COBPACK2 布局和示例，实际运行本项目解码/重建核对上游数据与文本。相比其 copybook 解析、混合类型和 VB 支持，本项目聚焦显式定长布局、已知字段的安全修改与保真回写。未运行 AWS 脚本。[版本化工作流](https://github.com/aws-samples/mainframe-data-utilities/blob/5fc427629e51b87d4c6310860cac6f93c0eb756c/docs/99-README-v1.md) |

代码、12 字节示例记录及示范改账为本项目编写。IBM、GnuCOBOL 文档的权利归原作者，本仓库只引用表示规则和短数值事实。AWS 公开数据源为 Apache-2.0 项目的合成测试样本，核验脚本从固定提交读取数据，仓库未附两个上游大文件。未使用客户账务数据。[上游许可证](https://github.com/aws-samples/mainframe-data-utilities/blob/5fc427629e51b87d4c6310860cac6f93c0eb756c/LICENSE)

## 连续定位受损字段

`python3 -B ledger.py audit examples/layout.json examples/damaged.bin /tmp/damage.jsonl` 会扫描至文件末尾。每个坏字段报告第一个非法半字节的记录号、字段、绝对字节位置和高低位。尾部短记录单列，最后一行汇总完整记录、含错记录、坏字段和尾段长度。样例在第 2 条记录的字节 15 和 22 找到两处错误，第四条短记录缺失的第一个字节位置为 38。[示例报告](examples/damage.jsonl)

退出码 0 表示检查通过，1 表示完成检查且发现损坏，2 表示调用或文件错误。扫描逐条读取，报告逐行写出，成功完成时原子替换目标文件。encode 兼容编辑器保存的 UTF-8 BOM CSV。公共对照验证会核对表头的六个精确字段和顺序，并计数实际比较的单元格。

[独立终审](../_lab/batches/20261201-003cd6c1/reviews/P12-final.md) · [批次作品与复验](../_lab/batches/20261201-003cd6c1/README.md)
