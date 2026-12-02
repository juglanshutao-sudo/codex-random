# 量雨罐账本 · Catch-can Ledger

一排喷头试灌后，最干的那几罐接到了多少水？这个离线工具按分区计算平均收水深度、最低四分之一均匀度（DUlq）与最低一半均匀度（MU），并给出每罐的分组权重。输入目标水深后，还能比较平均位置与干区各自达到**组平均目标**所需的时间。

## 跑一次现场流程

需要 Python 3.10+，仅用标准库。已在 Linux、Python 3.12.14 验证。进入本目录运行：

```sh
python3 -B catchcan.py examples/h510.csv --target-mm 6.35
python3 -B catchcan.py examples/ruler.csv --target-mm 6.35 --members
python3 -B catchcan.py examples/nursery.csv --target-mm 6 --members --save nursery-report.zip
python3 -m zipfile -l nursery-report.zip
python3 -m zipfile -e nursery-report.zip reopened
```

苗圃教学样本的西区共 8 罐，5 罐有效。以 6 mm 为目标，全区平均需 40 分钟，最低四分之一需 300 分钟。打开 `reopened/ledger.csv` 找到 W1 的有效零读数、W2 和 W3 各自的 1/8 权重，以及 W6 至 W8 的排除原因。这个极端差值帮助定位待复查的罐位。用新文件名导出下一轮复测，可以保留两份原始快照。[真实运行记录](evidence/cli.txt) · [可打开的示例报告](evidence/nursery.zip)

实际采样时在喷灌区等面积网格上标罐位与编号，记录喷头状态、天气、邻区叠喷和试灌时长；分区量取水量，保存现场图。将区名和罐号对应回现场图可找到干点。邻区有叠喷时，需对齐各贡献区运行时长和测量时机。建议按指南布设至少 24 个有效点。本工具会报告小样本，保留可复算结果。[NMSU 现场指引](https://pubs.nmsu.edu/_h/H510/index.html) · [NC State 喷灌审计流程](https://content.ces.ncsu.edu/landscape-irrigation-auditing-made-simple)

直壁罐或以水深标定的收集器可直接读尺。在 `examples/ruler.csv` 中，P2 的 0.25 in、P3 的 6.35 mm、P4 的 63.5 mL/100 cm² 对应同一水深；三罐各占最低四分之一组的 1/6。带坡壁的未标定容器应量体积并记录口面积。P7 同时填了两种实测口径，P8 漏填水深单位；两行均留档并标明原因。[实跑结果](evidence/ruler-cli.txt) · [可重开的混合读数报告](evidence/ruler.zip)

## 记录格式与失误恢复

复制任一示例 CSV，保留第一行。文件须为 UTF-8，可带 BOM，支持标准带引号的逗号字段。

| 字段 | 填写方式 |
| --- | --- |
| `zone`、`can_id` | 区名、该分区唯一的点位编号。每个区代表一次试灌；多次复测分别导入或使用不同区名。 |
| `volume_ml` | 量筒读数，mL。确实没接到水填 0，未读数留空。 |
| `area_cm2` | 有效罐口受水面积，cm²，须大于零。圆罐按实测内半径计算 πr²。1 in² = 6.4516 cm²。 |
| `run_min` | 分区试灌分钟数，区内所有记录相同且大于零。 |
| `depth_value`、`depth_unit` | 直接测得的水深、明确的单位 `mm` 或 `in`。一张表可只含此对测量字段，可只含体积/面积字段，也可两对都列并逐罐选择。直接读数时将体积留空。零水深同样有效。 |
| `exclude_reason` | 选填。倾倒、泼洒、溢出等情况填写原因。可另加天气、位置等列，保存在原始快照中。 |

物理量接受普通十进制数字，最多 32 个字符。无效体积或面积会使该罐进入排除清单。原始行号指 CSV 逻辑记录编号（表头为 1）。重复编号、缺少区名、区内时长不一致或 CSV 结构破损时，命令返回 2 并指明错误；修正副本后重跑。已有报告和源文件受覆盖保护。报告在支持硬链接的本地文件系统上保存。

## 计算口径

1. 体积读数按每罐水深 = 10 × mL / cm² 换成 mm；直接读尺按 1 in = 25.4 mm 换算。等面积布点使每罐代表相同的地面面积。罐口尺寸不同会改变毫升读数，必须先换算水深；异型罐还可能有收集偏差，现场尽可能统一器材。
2. 对 N 个有效点，最低组总权重取 N/4 或 N/2。从低水深向上分配权重。边界一组若有 k 个同值，组内每罐均分剩余名额，每罐最多为 1。这是非整数和边界同值时采用的明确约定。水深 0、2、2、4、7 mm 的最低组权重为 1、1/8、1/8、0、0。加权总和 0.5 mm 除以 1.25 得到 0.4 mm。
3. 均匀度 = 100 × 低组平均深度 / 全区平均深度。施水率 = 60 × 该组平均深度 / 试灌分钟，单位 mm/h。运行时间 = 60 × 目标水深 / 该组施水率。排序、边界比较、加权和目标时间均使用精确分数，CSV 中逐罐权重保留分数，派生结果通常显示六位小数。目标深度保留输入的十进制形式，归档可精确重算。
4. 全部有效罐都为零时，施水率为 0、均匀度未定义。正目标在零速率下无法达到。全区没有有效罐时，深度、速率、均匀度与目标时间均留空。CSV 中原因见 `quality`；未指定目标时，分钟栏留空。

`summary.csv` 每区三行（全区、低四分之一、低一半）。`ledger.csv` 按输入顺序逐罐列原始读数和单位、测量方法、换算深度、两种权重以及排除理由。`source.csv` 保留输入字节，`SHA256SUMS` 可核验归档。进入解压目录执行 `sha256sum -c SHA256SUMS`。

## 两份教材算例与三个参照

| 参照 | 可核对的数据与本工具的处理 |
| --- | --- |
| [NMSU H-510，步骤 4、6、8–12](https://pubs.nmsu.edu/_h/H510/index.html) | `examples/h510.csv` 按原顺序录入 24 个 mL 读数。总量 1030 mL、最低六个 139 mL、最低十二个 358 mL。DUlq 53.98%、MU 69.51%，对应原文约 54% 与 70%。罐口采用例中的 15.9 in² = 102.58044 cm²；时长采用步骤 6 举例的 10 分钟，原文未将它标为此组实测时长。深度使用完整公制换算。 |
| [NMSU Circular 660，Example 2](https://pubs.nmsu.edu/_circulars/CR660/) | 原文公布 24 罐、30 分钟，全区与两低组平均分别为 0.43、0.25、0.31 in，未逐罐列数。`examples/cr660-reconstruction.csv` 是符合三项均值的教学重建（6 × 0.25、6 × 0.37、12 × 0.55 in）。各速率为 0.86、0.50、0.62 in/h，即 21.844、12.7、15.748 mm/h。0.25 in 目标的精确时间为 17.44、30、24.19 分钟；原文使用中途取整给出 18、31、25 分钟。 |
| [NC State，Catch-Can Field Method，Steps 1–3](https://content.ces.ncsu.edu/landscape-irrigation-auditing-made-simple) | 工作表接受体积或直壁容器读尺（英寸），按区收集读数，强调风况、叠喷和布点，使用最低一半计算均匀度。本工具在同一分区表内单列两种低组，并记录每个点对边界的贡献。现场人员可以原样录入读尺单位，同值归一化后才分组。布点和喷头的实物检验须由现场人员完成。 |

```sh
python3 -B catchcan.py examples/cr660-reconstruction.csv --target-mm 6.35
python3 -B evidence/v0.py
python3 -B -m unittest discover -s tests -v
```

验收覆盖原始读数、教材组均值、英制换算、不同面积、边界同值、非整四倍样本数、零值、倾倒及全区无有效值、原件保全和重新打开导出表。采样只代表该次喷灌条件，不能据此量出实际入渗、确定植物需水或保证所有点都达到目标。中心支轴的径向布点需使用不同的面积权重。

项目责任人为 P07（/root/p07），目录为 `catchcan-ledger--60acf055--p07`。实现使用 Python 的 Fraction、csv、zipfile 和 unittest，验证用 Superpowers verification-before-completion。本文及代码为本批原创，源资料链接上各自的版权说明适用于教材，样例仅转载数值或注明重建。独立审查状态及实质迭代见[迭代记录](iterations.md)。
