# 晶胞体积复核台

晶体学投稿者收到体积警告时，可以从原始 CIF 检查申报体积、六个晶胞参数及各自的标准不确定度（s.u.）。命令行报告保留每个数值在所属数据块的行、列和原文。核对实验记录后更正一个字段，即可保存新的 CIF 和修正前后的两份报告。

## 从一条抄录错误开始

在本目录运行，日常复核仅需 Python 3.10 或更高版本。下例沿用论文中 100 K 测得的三斜晶胞，在练习副本中将正确的申报体积 `1267.74(10)` 改为了 `1297.74(1000)`。这处改动同时影响名义值和括号 s.u.。作者的原始数据在 `examples/compound_2.cif` 中以七个字段节录。

```sh
python desk.py list examples/transcription.cif
python desk.py review examples/transcription.cif --block compound_2
python desk.py correct examples/transcription.cif --block compound_2 --set 'volume=1267.74(10)' --out my-revision
python desk.py review my-revision/corrected.cif --block compound_2 --json
```

| 可追溯的结果 | 练习副本 | 按发表记录纠正后 |
|---|---:|---:|
| CIF 定位 | 第 11 行，第 21 列 | 第 11 行，第 21 列 |
| 六参计算体积 / Å³ | 1267.738250 | 1267.738250 |
| 申报减计算 / Å³ | +30.001750 | +0.001750 |
| 独立六参模型 s.u. / Å³ | 0.100632 | 0.100632 |
| CELLV01 申报/计算 | 1.02366557，A | 1.00000138，通过 |
| CELLV02 标准不确定度绝对差 / Å³ | 9.897486，A | 0.000632，通过 |

输出到新的 `my-revision/` 目录。其 `change.json` 记录原值、新值、位置和文件 SHA-256，`before.json`、`after.json` 保存被修正的数据块。原始输入始终可供比对。程序按词元位置替换并保留同一文件里的其他数据块、注释和 CRLF/LF 换行。若输入是不可计算的几何组合或数字未闭合，错误消息给出原因；只有复算成功才发布修订包。已有同名输出目录时可换新目录。可直接查看本次实际运行的 [修订记录](evidence/revision/change.json)、[修正前](evidence/revision/before.json) 和 [修正后](evidence/revision/after.json)。

## 协方差假设决定了哪个误差被计算

默认六参独立，不从空间群名或相等的数字推断约束。用 `--block` 选定约束适用的块，再用 `--model` 指定带 `source` 说明的模型。长度以 Å、角度以度输入，角导数按 Å³/° 输出。`fixed` 声明无变动的参数，`equal` 以一组同单位、等名义值、等 s.u. 的参数代表同一自由量。`correlations` 可提供任意自由量之间的相关系数，组名用相等组首项，未列出的不同组之间取零。模型拒绝重复配对、约束矛盾和非半正定相关矩阵。

```sh
python desk.py review examples/cube.cif --block cube --model examples/shared.json
python desk.py review examples/cube.cif --block cube --model examples/independent.json
python desk.py review examples/cube.cif --block cube --model examples/correlated.json
```

| 10.00(2) Å 立方样例 | 体积 / Å³ | 模型 s.u. / Å³ | 方差来源 / Å⁶ |
|---|---:|---:|---|
| 没有约束声明，三个角仅写 90 | 1000 | 未知 | 角的 s.u. 缺失 |
| 明确三个角固定，独立边 | 1000 | 3.464102 | 4 + 4 + 4 |
| 明确三个角固定，三边共用一个测量 | 1000 | 6 | (2 + 2 + 2)² |
| 明确三个角固定，ρ(a,b) = −0.5 | 1000 | 2.828427 | 4 + 4 + 4 − 4 |

**难点一，CIF 词法携带精度。** 整数、浮点、小数点后的零、指数与括号共同确定 s.u.。程序从十进制尾数的小数位数恢复括号尺度。`34.5(12)`、`3.45E1(12)` 都给出 s.u. 1.2。`?` 是未知，`.` 是不适用，未提供字段有独立状态。普通数字保留名义值、s.u. 显示未知，只有模型显式固定或字段明确给零时才能使用零方差。若任一自由量的 s.u. 遗失，整体模型保守地标为未知，包括局部一阶导数恰为零的情形。

**难点二，两个比较用到不同的方差式。** 体积采用 `sqrt(det G)` 的半角积形式，先检查三个角能组成正定度量。每一相等组的局部导数先求和，再与组 s.u. 相乘。模型总方差由各组的方差和非零交叉项组成。一阶线性传播在近退化晶胞、高不确定度和非线性较强时需要独立判断。通用 CIF 往往缺少精修协方差，报告写明本次假设及各项贡献。

CELLV01 将申报/计算之比与闭区间 [0.999, 1.001] 比较。CELLV02 独立参照使用公开公式中的**申报体积**，长度项随其正比、角度项随其反比。用明确声明固定的参数作零项，其余参数各作为独立的一项。申报 s.u. 与此参照的绝对差超过 2、4、8 Å³ 时分为 C、B、A，取最高等级。另列的 `declared_su_minus_model_A3` 是与用户约束模型的有符号差。此实现只复核这两则公开检验的数值核心，期刊完整 checkCIF、精修协方差估计和提交业务另由相应工具完成。

## 申报 s.u. 与哪些相关系数相容？

如果作者没有提供协方差，可选一个自由参数对做条件敏感性分析。以下三次运行仅改变 ρ(a,b)，其余相关系数和边际 s.u. 沿用各自模型。

```sh
python desk.py review examples/compound_2.cif --vary a b
python desk.py review examples/transcription.cif --vary a b
python desk.py review examples/coupled.cif --block cube --model examples/coupled.json --vary a b
```

发表数据中，模型允许的 u(V) 范围为 0.055318–0.131124 Å³。申报的 0.10 Å³ 在区间内，按其两位小数就近舍入，ρ(a,b) 从 −0.155919 到 0.127097 都相容，包括零。抄录练习中将括号误改为 1000 后，任何可行的 ρ(a,b) 都无法给出申报的 10.00 Å³。合成三边对照中，两个背景相关系数 0.8 将 ρ(a,b) 约束到 [0.28,1]，相应体积 s.u. 至少为 5.2 Å³；这仍能按整数精度印成 5。论文和修订副本可分别检查，范围只回答指定配对的条件问题。

JSON 报告的 `pair_sensitivity` 保留自由量顺序、背景矩阵、允许范围和方差斜率。启用 `--json` 可保存复核件。程序同时给出精确匹配与假设按印刷末位舍入时的结果；体积 s.u. 无法单独识别作者的实际协方差。缺少自由参数的 s.u. 时仍列出可行 ρ，体积 s.u. 范围标为未知。[算法、三个案例和外部验算](evidence/v3/STAGE.md)

## 三种实现参照与数据出处

| 已查阅的参照 | 对照层次和采用的能力 | 本项目验证 |
|---|---|---|
| [IUCr 的 CIF 数值语法](https://www.iucr.org/__data/iucr/cif/standard/cifstd5.html) | 阅读 §4–6 的数字、文本及指数括号示例。先按词元保存原文，再求 s.u. | 等价科学记数、零和缺失、引号字符串、位置定位与错误修复 |
| [Gemmi UnitCell](https://gemmi.readthedocs.io/en/latest/cell.html#unit-cell) | 阅读六参数与 volume 接口。以 Gemmi 0.7.3 实际读取补充 CIF 并逐块计算 | 合成斜晶胞中心差分检验六个导数，真实 12 个结构块逐个比体积 |
| [IUCr CELLV01](https://journals.iucr.org/services/cif/checking/CELLV_01.html) 与 [CELLV02](https://journals.iucr.org/services/cif/checking/CELLV02.html) | 阅读两套公式、单位和阈值，区分体积比和独立项 s.u. 偏差 | A/A 触发与双通过修正，边界测试覆盖 A/B/C 及通过 |

**发表数据。** Brendan F. Abrahams、Christopher J. Commons、Timothy A. Hudson、Robin Sanchez-Arlt，*Supramolecular hydrogen-bonded networks formed from copper(II) carboxylate dimers*，Acta Cryst. C **80** (2024), 239–253。期刊按 CC BY 开放发表。样例按 compound 2 的 Crystal data 节重排七个测量字段，并已逐词元与补充文件原件核对。练习副本包含人工标注的改动。复核使用该文件 12,052,612 字节的版本，SHA-256 见 [原始文件对照](evidence/deposit-comparison.json)，本目录只收录晶胞数值和输出。原件中七个值位于第 20906–20912 行。[论文及作者](https://doi.org/10.1107/S2053229624004534) · [原始 CIF](https://doi.org/10.1107/S2053229624004534/jx3083sup1.cif)

**运行范围。** Python 标准库承担逐词元定位、十进制读数、几何与报告，投稿草稿可以完全离线复核。支持 UTF-8/ASCII、CIF 1 标量 Core 字段，常见的无关循环表、注释、引号、分号文本可以保留。范围外包括 CIF 2、字典 save frame、循环中的晶胞值、mmCIF 点分字段、独立 s.u. 标签和单位后缀。指数使用 IUCr 示例的 E 先于括号语法。修正需要目标字段已存在；若整个字段缺失，先在副本用文本编辑器补入。结构性词法错误需先修复文档，数字或度量错误可以按块报告。多块文件省略 `--block` 可一次检阅全文件。`review` 在至少一个晶胞成功算出，且每块均为已计算晶胞或纯出版元数据时返回 0。名称无关，只有标签全部属于 _publ_、_journal_ 或 _citation_ 才能按出版元数据跳过。纯元数据文件、身份不明的块及含 invalid/incomplete 晶胞的文件返回 1，读取、用法或结构错误返回 2。警告级别与可计算状态分别记录。`--json` 供复查或下游处理。

## 验收与复现

```sh
python -B -m unittest discover -s tests -v
python desk.py review evidence/revision/corrected.cif --block compound_2 --json > reopened.json
cmp reopened.json evidence/revision/after.json
```

可选外部基准依赖 Gemmi 0.7.3（MPL-2.0）。以下命令会获取公开补充文件，运行时不需要上传 CIF。

```sh
python -m venv .venv
.venv/bin/python -m pip install gemmi==0.7.3
.venv/bin/python tests/probe.py
curl -fL https://journals.iucr.org/c/issues/2024/06/00/jx3083/jx3083sup1.cif -o jx3083sup1.cif
.venv/bin/python tests/check_publication.py jx3083sup1.cif
```

| 阶段 | 目标与实际变化 | 实际验证 | 当时剩余范围 |
|---|---|---|---|
| V0 | 独立探针，先核斜晶胞体积、六个中心差分导数与立方约束 | Gemmi 与公式同得 498.258251684 Å³。共享与独立三边得到 6 和 3.464102 Å³。[原始结果](evidence/v0-probe.json) | 词法、原位更正和完整文件仍待实现 |
| V1 | 加入按块定位、数字解析、显式协方差、两项检验、修订包与重开 | 12 个回归测试通过。发表补充 CIF 中 12 个有晶胞的结构块与 Gemmi 最大体积差 4.55×10⁻¹³ Å³。示例修复后两项均通过。[测试记录](evidence/v1-tests.txt) · [完整原件选块报告](evidence/deposit-compound-2.json) | 一阶模型和上述 CIF 子集；当时待全文件产品复核 |
| V2 | 逐块判断是否仅含出版字段，保留期刊元数据及跳过依据 | 12 个结构和 1 个出版块成功；移除一个角仍报告失败。[复验](evidence/v2/STAGE.md) | 完整文件复核通过，缺失协方差时只能手动试取相关系数 |
| V3 | 给定其他相关项，解析求出单一配对的条件可行域；由印刷精度检验体积 s.u. 的相容性 | 19 个测试通过；3 个场景与特征值及 Gemmi 差分基准的最大 s.u. 端点差为 1.36×10⁻¹⁰ Å³。[验证](evidence/v3/STAGE.md) | 限于一阶、单对相关性变化；独立复验结论见文末 |

重跑 V3 数值基准可在 Python 3.12 虚拟环境使用 `.venv/bin/python -m pip install numpy==2.3.5`，随后执行 `.venv/bin/python tests/pair_oracle.py`。普通 CLI 和单元测试均只用标准库。

实现与合成夹具作者为 Codex（批次 20261202-b32bae84e856，P07）。外部期刊文字、Gemmi 源码及完整数据集均未随项目分发。

## 独立验收

论文完整附件得到 12 个结构和一块出版元数据。独立数值基准验证了可行相关区间，演示中的 0.10 Å³ 与一段连续相关系数相容。 [复验记录与受审版本](../_lab/batches/20261202-b32bae84e856/reviews/P07/README.md)
