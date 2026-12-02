# Helium Cup · 气体置换体积计数据复算

把一个样品的压力循环记录换算成骨架体积、密度和重复性。适合材料实验员核对仪器导出的数值，也可用于课堂上从空白和标样推导两个未知腔体积。读入本地 JSON，生成含观测值、每步容积比和逐次结果的 JSON 账本。

## 试算一份公开岩屑记录

需要 Python 3.10 或以上版本的标准库。进入本目录运行下列命令。输出文件名须尚未存在。

```sh
python3 helium_cup.py examples/published.json -o rock-report.json
python3 -c "import json; r=json.load(open('rock-report.json')); print(r['sample']['cycle_density_g_cm3']['mean'])"
```

得到 **2.687589845 g/cm³**，按文献精度取三位小数为 **2.688 g/cm³**。这份记录来自参考腔先加压的岩屑试验，有三类可交叉核对的量。

| 观测对象 | 公开结果 | 用原始数字读数复算 |
| --- | ---: | ---: |
| 已知 0.626 cm³ 的独立检验球 | 0.628 cm³ | 0.627814 cm³ |
| 质量 2.444 g 的岩屑 | 0.909 cm³ | 0.909365 cm³ |
| 同一岩屑的骨架密度 | 2.688 g/cm³ | 2.687590 g/cm³ |

检验球比其已知体积高 0.001814 cm³，独立于参加校准的 0.402 cm³ 标样。文献仅有一次岩屑读数，报告中的标准差为 `null`。这一对照复算已有实验，没有新测量。[原始数据与原报告](https://patents.google.com/patent/US4699002A/en) · [已生成的完整账本](evidence/published-report.json)

## 录入自己的数据

复制 [公开算例](examples/published.json)，逐项替换。一份输入对应一个样品、一份质量和同一套腔体与杯具。

| 字段 | 约定 |
| --- | --- |
| `name` | 样品或运行的名称 |
| `fill_first` | `sample` 为样品腔先加压，`reference` 为参考腔先加压 |
| `pressure_unit` | 三个压力共用单位和零点，可用 kPa、表压或线性 ADC 读数 |
| `standard_cm3`, `mass_g` | 已知标样的置换体积（cm³），未知样品的质量（g） |
| `cycles` | 每行含唯一 `id`、`kind`、初始低压腔读数 `base`、初始高压腔读数 `high`、两腔平衡值 `equilibrium` |
| `kind` | `blank` 空杯、`standard` 标样、`sample` 样品各至少一行。独立核验球写 `check`，并提供其已知体积 `check_cm3` |

省略 `-o` 时向终端打印报告。解析、物理约束或写入出错时返回 2 并输出诊断。异常循环保留在原始输入中，程序拒绝给整组数据签发数值结果。

```sh
python3 helium_cup.py examples/repeats.json
python3 helium_cup.py examples/ambiguous.json
python3 docs/v0_probe.py
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest -v
```

重复算例为人造的解析夹具。三次体积为 9.9、10.0、10.1 cm³，平均 10.0，样本标准差 0.1，RSD 为 1%。失效算例把标样读数写成了空白读数，两腔体积因此无法标定。[重复算例账本](evidence/repeats-report.json) · [错误输出](evidence/invalid.txt) · [测试实录](evidence/tests.txt)

## 压力分辨率能支持这次标定吗？

在 JSON 内设 `reading_error_bound`，或用 `--reading-error` 临时覆盖。此数为**每个压力读数的最大绝对误差**。例如，整数计数若只考虑四舍五入量化，可选择 0.5 计数。只有校准记录能支撑的假设才能用于自己的样品。加上 `--summary` 可在标准错误看到密度界与独立检验球的平均偏差，完整账本仍可导出。

```sh
python3 helium_cup.py examples/published.json --reading-error 0.5 --summary -o bounded.json
python3 helium_cup.py examples/one-count.json --summary -o unresolved.json
```

第一份记录的质量除以平均体积落在 **[2.63608, 2.73889] g/cm³**。独立球平均偏差为 **+0.001814 cm³**，误差区间包含零。若假设压力读数无误差，则球的偏差超出该模型。第二份输入改自公开记录，空白与标样的平衡读数分别为 875 和 876。±0.5 计数已使标定差区间包含零，无法从读数辨识有限的参考腔体积。程序保存带有 `indeterminate` 结论的审计报告并返回 **3**。其中的名义密度 0.031326 g/cm³ 仅供追溯。[有界结果](evidence/published-bounded.json) · [不可判定账本](evidence/one-count-report.json) · [多分辨率对照](evidence/sensitivity.tsv)

| `pressure_assessment.status` | 如何解读 |
| --- | --- |
| `not_assessed` | 沿用旧格式，仅有名义量和重复性。没有声明读数界。 |
| `bounded` | 在所给读数范围和固定质量、标准体积等假设下，得到有限且物理可行的体积及密度区间。检验球是否匹配需另读 `check_comparison`。 |
| `indeterminate` | 误差范围可颠倒压力次序、使校准差到达零，或无法证明置换体积为正。原因和能计算的部分保留在账本。 |

`--reading-error 0` 表示压力读数视作精确。区间计算允许每次压力读数分别在 ±误差界内变化，将同一标定同时用于所有样品循环。其覆盖对象是读数误差；重复测量标准差、 质量、标样体积、温度、气体吸附或系统漂移引入的影响需单独考虑。检验球已知体积落在区间只代表与这一压力误差模型相容。

## 从账本复核计算

设 `r = 样品腔自由气相体积 / 参考腔体积`。样品腔先加压时，`r = (equilibrium − base)/(high − equilibrium)`。参考腔先加压时取此比值的倒数。两个压力差保留各次循环的实测低压基线。

1. 分别求空白和标样的逐次比值算术平均 `b`、`s`。标样体积 `K` 给出参考腔体积 `R = K/(b − s)`，空样品腔自由体积 `C = R × b`。
2. 任一次循环置换体积为 `V = R × (b − r)`。空白循环可得到正负微小残差，样品要求 `0 < V < C`。
3. 每次样品密度为 `mass_g/V`。报告分别给出逐次密度的平均和质量除以平均体积。重复性统计给出次数、极值、算术平均、样本标准差（分母 n−1）和相对标准差百分数。单次数据只报告可定义的量。

只适用于等温、无泄漏、气体近似理想且无显著吸附的两腔平衡记录。骨架体积包括气体无法进入的封闭空间。若样品状态或仪器配置在批内改变，须分开处理。统计离散度只描述这一组循环的重复性；温度漂移、标样证书、质量校准和压力传感器对准确度的贡献需要另行评估。仅处理数据，无仪器通信。

## 设计、来源与状态

项目号 P06，批次 20261201-68f0cdf3，负责人 P06 项目代理。需求、参照及差距见 [立项与来源](docs/design.md)，轮次、环境及待审项见 [迭代记录](docs/history.md) 和 [独立评审](REVIEW.md)。本目录的原创程序、说明与合成夹具使用 [MIT 许可证](LICENSE)。公开实验仅录入注明出处的数值事实。运行工具为 Python、unittest 和标准库；作者验证按 Superpowers 的 verification-before-completion 指引执行。
