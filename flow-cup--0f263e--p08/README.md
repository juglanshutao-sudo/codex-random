# 土样液塑限复核 · Flow Cup

将铝盒称量和闭槽击数转成逐罐含水率、25 击流动曲线、整数液限 LL、塑限 PL 和塑性指数 PI。面向复核记录的公路土工实验室技术员。输入可含多份试样。打开[教材样本的流动曲线](evidence/fhwa/curve-001.svg)查看三只原罐的读数，或看[交班样例台账](evidence/shift/ledger.csv)中的一份完整结果、一份待复测结果和一份实测非塑性记录。

## 实际操作

需要 Python 3.10 以上。CSV 工作流仅使用标准库；导入可填写 PDF 时需安装 requirements-pdf.txt 中的 pypdf。在本目录运行，选择尚未存在的输出目录。

```sh
python3 -B flow.py examples/fhwa.csv out-fhwa
python3 -B flow.py examples/shift.csv out-shift --pl-spread 2
python3 -B -m unittest -v
python3 -B evidence/v0_probe.py
```

按照 [examples/shift.csv](examples/shift.csv) 的表头录入称量。每行记录一个罐，`sample` 识别同一试样，`tin` 保留物理罐号，`test` 为 LL 或 PL。`tare_g` 是空罐，`wet_g`、`dry_g` 都含罐，单位为克。仅 LL 填正整数 `blows`。一份试样的同一类试验中，重复使用同一个罐号须先区分独立测次。实测未能搓成条时可单列 NP，填写观察说明，其余测量列留空。缺测可直接留待补录。

1. 在终端查看 READY 或 HOLD。问题测次有来源行号，整项试验缺失时另列同试样的上下文行。文件级错误退出码为 2；已完成审查和导出时为 0，包括发现 HOLD 的情形。
2. 在 `ledger.csv` 查看按样本汇总的整数结果。空值表示缺测或暂缓出数，NP 连同 `PI_basis` 记录判定依据。HOLD 样本上仍可读取独立通过的 LL 或 PL。
3. 在 `audit.json` 查看输入文件 SHA-256、质量门槛、各罐原始输入、末行行号、净干土／水质量、含水率、残差、回归参数与问题行。`diagnostic_ll25` 包含外推或有问题的拟合用于排查，正式复核候选只看 `ll_pct`。
4. 用样本的 `chart` 文件查看半对数击数轴、实测点、拟合线、25 击空心读数及来源表。橙色虚线段表示超出实测范围。无有效 LL 罐时不生成图。补齐或复测后保存新版 CSV 并使用新的输出目录，前次记录可继续对照。

## V3 · 从 FHWA 原表开始

可将保存后的 FHWA 1624 Rev 02-07 表直接作为输入。下列命令演示教材三罐称量在官方表格中的录入结果。

```sh
python3 -m pip install -r requirements-pdf.txt
python3 -B flow.py examples/fhwa-1624.pdf out-form
python3 -B flow.py examples/reversal.csv out-reversal --ll-reversal 1
```

打开 [填写版工作表](examples/fhwa-1624.pdf)，与 [提取的 CSV](evidence/v3/worksheet/normalized.csv) 对照 A（湿总重）、B（干总重）、D（空罐）。输入需有样本号；含有 LL 的工作表须选择 Method A。程序只读取保存的表单字段，提取测次可独立用 CSV 再运行。每个测量来源行还可沿 audit.json 的 worksheet.trials 找回原表字段名。表中保存的最终 LL 值单列保留，与复核值的差为复核值减去表载值，单位是百分点。[报告与差额](evidence/v3/worksheet/audit.json)

打开 [反转样例复测清单](evidence/v3/reversal/retakes.csv)。25 击罐 L25 为 5%，35 击罐 L35 为 35%，两罐相差 30 个百分点，默认容许上升 1 个百分点。超过门槛就暂缓 LL 和 PI，PL 可继续读取。可调整本地门槛 --ll-reversal。程序按击数比较所有不同击数组，输出最严重的一对。[带两个复测方标的曲线](evidence/v3/reversal/curve-001.svg) · [交班复测清单](evidence/v3/shift/retakes.csv)

## 计算与复测

含水率为 `100 × (湿总重 − 干总重) / (干总重 − 空罐重)`。液限按各罐未取整的含水率等权拟合 `w = a + b log10(N)`，在 N=25 处取值。要求至少三个独立击数且覆盖 25，三段各能分配到一罐，范围为 15–25、20–30、25–35，最大最小至少相差 10。重量次序错误、罐号冲突、重复击数或斜率非负等会暂缓该项。

PL 使用至少两份独立测定含水率的算术平均值。默认重复测值最大差为 **2 个百分点**，等于门槛可以出数。门槛与重复次数为本工具的复核约定，可用 `--pl-spread` 调整差值；教材允许从一个合并收集的塑限试份算含水率。LL 和 PL 分别按四舍五入报告到整数，然后计算 PI，按已取整的 PL ≥ LL 报告 PI 为 NP。若实测 NP 与数值 PL 同时出现，需回原始表确认。单纯缺测不产生 NP。

| 原因码 | 复核动作 |
|---|---|
| MASS_ORDER / MASS_INVALID | 回查三次称量、克单位及罐号，须有正的净干土质量 |
| TIN_MISSING / DUPLICATE_TIN | 补上罐号或核实是否重复录入 |
| BLOWS_INVALID / PL_HAS_BLOWS | 核对闭槽击数及试验类型 |
| LL_MISSING / THREE_DISTINCT_COUNTS_REQUIRED / REPEATED_BLOWS | 补液限记录或在不同击数复测 |
| EXTRAPOLATION / COUNT_RANGE / COUNT_BANDS | 增加适当稠度的测次，重新覆盖三个区间及 25 击 |
| MOISTURE_REVERSAL | 核对两罐的击数和称量，按本地反转门槛复测 |
| NONDECREASING_FIT / NEGATIVE_INTERSECTION | 检查试份、击数、质量配对和闭槽观察 |
| PL_REPEATS_REQUIRED / PL_SPREAD | 查看塑限测次及极差，重新独立搓条称量 |
| NP_REQUIRES_NOTE_ONLY / NP_CONFLICT | 核对实验员观察与同样本测值 |

## 教材数据的差异

FHWA 学员教材第 122 页列出 27、22、17 击与三组质量。按原称量重算得到 34.701493%、36.488169%、38.753799%，对这三点拟合得 **35.373053%**。教材图旁标 **36.3%**，相差 **−0.926947 个百分点**。将含水率先取为教材表的 35%、36%、39%，再拟合得到 **35.390078%**。取整仅改变约 0.017 个百分点。原图的画线和读数细节不足以从这三组数值唯一复现，故保留两者核对。第 123 页仅有一次塑限称量且该页 PI 算式另用 PL=22，示例 CSV 只转录第 122 页液限罐。交班示例中的独立塑限称量由本项目构造。[输入](examples/fhwa.csv) · [完整逐罐核算](evidence/fhwa/audit.json) · [两种舍入试验](evidence/v0.txt) · [教材第 122 页](https://www.fhwa.dot.gov/pavement/materials/hmec/pubs/module_b/lab_manual.pdf#page=122)

## 核验与范围

V0 留下[可独立执行的计算探针](evidence/v0_probe.py)。V1 跑通真实教学样例、多样本 CSV、独立 PL 重复、NP、外推和坏称量，保存[十二项测试输出](evidence/unit-tests.txt)及[复验入口](reviews/README.md)。[立项和参照](EVIDENCE.md)说明实际查阅的工作表、教材、工程手册和独立软件。此版本只复核多点击实杯台账，现场操作、仪器校准、法定标准版本适用性及最终签发由实验室确定。

V2 修正记录及 V3 导入、复测、图表和 18 项测试见[阶段核验](evidence/v3/stages.md)。

[独立终验与受审提交](reviews/accepted.md)
