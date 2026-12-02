# Pi Forge · 工程量纲核对台

从物理变量和基本量纲指数推导 Buckingham Π 群。选择重复变量可得到便于解释的一组基。拿到别人给的公式时，将变量幂次填入 JSON，就能查出剩余量纲，或得到这条公式在基底中的精确坐标。

例如，风洞模型的阻力、密度、速度、长度和动力黏度给出两个独立组合：

| 生成的组合 | 工程含义 |
| --- | --- |
| `F/(rho*v^2*ell^2)` | 以长度平方作参考面积的无量纲力。转为常用阻力系数还须选参考面积和动压定义。 |
| `mu/(rho*v*ell)` | 雷诺数的倒数，取指数 −1 就得到 Re。 |

## 从输入到可复核的文件

在本目录运行。Python 3.10+，运行时仅用标准库，已在 Python 3.12.14 验证。

```sh
python -B -m piforge derive examples/drag.json > /tmp/pi-forge-drag.json
python -B -m piforge verify examples/drag.json /tmp/pi-forge-drag.json
python -B -m piforge check examples/drag.json examples/reynolds.json
```

`verify` 输出的字段为 `{"verified": true, "rank": 3, "nullity": 2, "field": "Q"}`。第三条的 `basis_powers` 为 `["0", "-1"]`，即 Re = Π₁⁰ Π₂⁻¹。误将阻力项的分母少写一个长度时，可以看到错误剩下哪一种量纲：

```sh
python -B -m piforge check examples/drag.json examples/pressure-mistake.json
```

```json
{
  "formula": "F/(rho*v^2*ell)",
  "dimensionless": false,
  "residual": {"M":"0","L":"1","T":"0"}
}
```

命令成功返回 0，候选乘积仍有量纲返回 1，输入、路径或证书错误返回 2。命令将结果写到 stdout，错误原因写到 stderr。库入口也接受普通 JSON 兼容对象：

```python
import json
from pathlib import Path
from piforge import derive, verify, check_product
table = json.loads(Path("examples/pendulum.json").read_text())
certificate = derive(table)
print(certificate["formulas"])       # ['period^2*g/ell']
print(verify(table, certificate))     # {'verified': True, 'rank': 2, 'nullity': 1, 'field': 'Q'}
print(check_product(table, {"period": 1, "g": "1/2", "ell": "-1/2"})["basis_powers"])
# ['1/2']
```

## 编写变量表

`dimensions` 按行列出任选的基本量纲；`variables` 的数组顺序给出矩阵列顺序。每个变量有一个唯一的标识符和一个 `powers` 映射。未知量纲名会报错，省略指数视为零。下例得到 `b^3/a^2`：

```json
{"dimensions":["L"], "variables":[
  {"name":"a","powers":{"L":"1/2"}},
  {"name":"b","powers":{"L":"1/3"}}
]}
```

指数写整数或引号包裹的整数、分数，分母为正。变量和量纲名各自唯一，允许 Unicode 标识符。可选 `repeating` 必须正好有 rank(D) 个线性独立的变量。省略时按原列顺序选取主元。改变重复变量或顺序可能改变公式，只要张成同一有理零空间即可。在管流例中把 `length` 和 `diameter` 同时放进重复集，会收到无量纲乘积 `diameter/length` 作为相关性见证。无量纲输入用空映射，见 [双无量纲输入](examples/dimensionless.json)。

## 两份工程练习

- **管路压降。** 给定压差、管长、直径、密度、平均流速、动力黏度和粗糙度，可形成压差比、长径比、逆雷诺数和相对粗糙度。运行 `python -B -m piforge check examples/pipe.json examples/pipe-friction.json` 得到坐标 `["1","-1","0","0"]`。例如合成工况 Δp = 2700 Pa、ρ = 1000 kg/m³、v = 1.5 m/s、长度 2 m、直径 0.02 m，得到乘积 0.012。按 Darcy–Weisbach 定义再乘 2 得 Darcy 摩阻系数 0.024。这个常数来自定义。[变量表](examples/pipe.json)
- **单摆。** 周期、重力加速度与摆长给出 `period^2*g/ell`。取 1/2 次幂仍无量纲。由量纲可以推导周期与长度、重力的幂次关系；摆幅、阻尼、材料模型及比例常数需要额外物理输入。Pint 的示例另加入摆锤质量，最后该变量的指数为零。[变量表](examples/pendulum.json) · [Pint 单摆示例](https://pint.readthedocs.io/en/0.25.3/advanced/pitheorem.html)

## 核对证书

`D` 行为基本量纲、列为变量，`B` 行为变量、列为各 Π 的指数。生成器用 Fraction 做行消元，分母最小公倍数和整数公因数给出每列的本原整数代表，且该列的自由变量指数为正。证书核对器直接重建输入 D、重算公式并检查三个条件：

1. `D*B=0`，即每列的每种量纲都相消。
2. `D_minor` 中指定零起始行及所列主元列的 r 阶子式非零，故 rank(D) ≥ r。
3. `B_minor` 中指定行及所有基列构成 n−r 阶非零子式，故有 n−r 个线性独立的零空间向量。

由维数定理，两条下界同时取等号。验算只需要乘法和子式行列式，采用 Bareiss 消元，不运行基生成器。零阶行列式约定为 1。有效有理基变换只需同步更新 `B`、公式和对应子式；依赖的基或篡改的输入会被拒绝。乘方解释针对正值量的形式幂积；零或带符号的实测值另需指定定义域。本原列张成整个有理零空间，整数格饱和性需另证。量纲指数表假设变量已经用相容的乘法量制描述，摄氏读数等仿射量应先解释为绝对温度或温差。

## 立项、参照和验收

面向做缩比实验与工程教学的人。NASA Common Research Model 风洞能独立控制温度、压力与流速，以分辨马赫数、雷诺数和动压的影响。这说明实验设计确有“需要匹配哪些组”的问题。阻力练习采用简化的黏性流动变量表，涵盖可压缩性或弹性变形的研究需扩充变量。[NASA 风洞实验方法](https://www.nasa.gov/common_research_model/high-speed-crm/experimental-approach/)

| 实际阅读的参照 | 具体取舍和差距 |
| --- | --- |
| [Pint · Buckingham Pi](https://pint.readthedocs.io/en/0.25.3/advanced/pitheorem.html) | 以其单摆和管损练习核对量纲式。Pint 能读单位名、派生量纲与数量对象，本工具采用显式有理指数，以便移交后逐项核对。 |
| [BuckinghamPy · README](https://github.com/saadgroup/BuckinghamPy#readme) | 泵功率示例把功率标为非重复变量并展示多组候选。本工具按指定重复集输出确定的基；当存在许多合法重复集时，目前由使用者选择。 |
| [SymPy · Matrices](https://docs.sympy.org/latest/tutorials/intro-tutorial/matrices.html) | 使用其 RREF 的主元和列零空间作差分对照。本工具另外保留物理变量名、非零子式和乘方坐标，让使用者可以用小矩阵复核。 |

难点是避免分数消元误判近相关输入，同时保留易读的重复变量选择。验收涵盖阻力与单摆规范结果、两种基变换、无量纲及满秩退化、篡改证书和文件重开。实现和文档由本批 P15 负责人独立编写，按 MIT 授权。核心只依赖 Python；可选交叉核验使用 SymPy 1.14.0（BSD-3-Clause）。上述资料作为参照，工程练习中的数值为合成示例。

```sh
python -B -m evidence.v0
python -B -m unittest discover -s tests -v
python -B -m evidence.workflow
# 以下对照需要已安装 SymPy 1.14.0
python -B -m evidence.oracle
```

[可重开的阻力证书](evidence/drag.certificate.json) · [端到端记录](evidence/workflow.txt) · [迭代与版本证据](docs/iterations.md)

### 补全重复变量

`python3 -B -m piforge complete examples/drag.json --given rho v` 按原变量顺序给出三个能补足秩 3 的选择，分别加入 F、ell 或 mu，每项都含矩阵、两个非零子式及可独立检查的完整 derive 证书。将物理上更有解释力的候选作为最终重复集由用户决定。省略 --given 时使用表中 repeating；显式空的 --given 从空集起步。--limit 默认 12，truncated 表示仍有其它可行补全。已相关的选择会返回一个无量纲幂积作为依赖见证。[阻力案例原始结果](evidence/drag-completions.json)

### 在两种 Π 基之间换算

在阻力案例中，选择 ell 得源基 A=(阻力组合, 1/Re)，选择 mu 得目标基 B=(F·rho/mu², Re)。下面直接读取两份已保存的证书，并将第三个文件交给独立乘法检查器。

```sh
python -B -m piforge transform examples/drag.json evidence/drag.certificate.json evidence/drag-mu.certificate.json
python -B -m piforge verify-transform examples/drag.json evidence/drag.certificate.json evidence/drag-mu.certificate.json evidence/drag-transform.json
```

`target_to_source` 的每列是一个目标组合在源基中的指数。因此目标第一项为 A₁·A₂⁻²，第二项为 A₂⁻¹。若同一物理幂积在目标基中的坐标列为 y，则源坐标为 `target_to_source × y`；反向使用 `source_to_target`。运算限定于有理指数，支持一般已核验的有理基和零维核。两份证书须对应同一量纲表及变量顺序，可选用不同重复集。验证命令对两份基各检查量纲与子式，再核验原变量空间中的两组逐行乘法恒等式。

使用可选的 SymPy 运行 `python -B -m evidence.transform_oracle`，能复现随机有理表上所有补全和精确换基的逐表对照。[转换矩阵](evidence/drag-transform.json) · [验证结果](evidence/drag-transform-check.json) · [原始对照表](evidence/transform-oracle.json)
