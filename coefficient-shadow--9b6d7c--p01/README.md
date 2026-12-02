# 换一个系数域会少见几条环？

一个二维胞腔绕一维环走两圈，再把它粘上去，得到一阶整同调 Z/2。走四圈则得到 Z/4。无论在哪个素数域测量，两者在每一维的同调维数都相同。这个命令行实验可以从你给的边界矩阵分别算出两种结果，展示挠信息究竟在哪一步消失。

## 先看一对反例

从项目根目录运行，计算、演示与测试只需要 Python 3.10 或更高版本的标准库。

```bash
python -B shadow.py examples/projective-plane.json --compare examples/degree-4.json --primes 2 3 5
python -B shadow.py examples/degree-1.json --compare examples/degree-7.json --primes 2 3 5
python -B shadow.py examples/degree-1.json --compare examples/degree-7.json --primes 2 3 5 7
```

第一对在 F₂ 的维数序列都是 (1,1,1)，在 F₃、F₅ 都是 (1,0,0)。两者的整数一阶群依次为 Z/2、Z/4。第二对的一阶群依次为零群、Z/7，加入 F₇ 就能将它们区分。程序末尾的两行分别比较有限域维数与整数群。所有表格从 H₀ 开始，采用普通同调。

## 从矩阵到同调

例如，克莱因瓶的胞腔包含一个顶点、两条边和一个面。附着字 aba⁻¹b 中 a 的总系数为零，b 的总系数为 2。输入见 [examples/klein-bottle.json](examples/klein-bottle.json)。

```json
{"cells":[1,2,1],"boundaries":[[[0,0]],[[0],[2]]]}
```

`cells[i]` 给出第 i 维链群的秩。`boundaries[i-1]` 表示从第 i 维到第 i−1 维的矩阵，每列是一枚 i 维胞腔的有符号边界。零行矩阵写成 `[]`，r 行零列矩阵写成 r 个空数组。可输入 1 至 9 个链群，每个秩为 0 至 7，系数为最多 2000 位十进制数字的有符号整数。每次可指定多个各不相同的素数，单个素数支持 2 至 65521。程序逐项检验相邻边界的乘积，非法输入以退出码 2 和具体错误结束。

```bash
python -B shadow.py examples/klein-bottle.json --primes 2 3
python -B shadow.py examples/projective-delta.json --primes 2 3 --json
```

对于大整数，JSON 保留完整十进制数值。七阶子式可能超过 Python 默认的 4300 位读入阈值，重开这种导出可用标准库的精确十进制解析。

```python
import json
from decimal import Decimal
from pathlib import Path
result = json.loads(Path("result.json").read_text(), parse_int=Decimal)
```

文本表中，H_i(Z) 是整数群，dim 是直接在素域上消元得到的维数。右侧三栏从左到右给出整数自由秩、当前维被 p 整除的挠循环因子数、低一维被 p 整除的挠循环因子数。JSON 还给出每个边界的有理秩、各阶子式的最大公约数、Smith 不变因子与模 p 秩。第二条命令使用有两个顶点的射影平面剖分，可检查非零相邻边界与非坐标型核。

| 空间 | 整数 H₀、H₁、H₂ | F₂ 维数 | F₃ 维数 |
|---|---|---|---|
| 环面 | Z，Z²，Z | (1,2,1) | (1,2,1) |
| 克莱因瓶 | Z，Z ⊕ Z/2，0 | (1,2,1) | (1,1,0) |
| 实射影平面 | Z，Z/2，0 | (1,1,1) | (1,0,0) |

## 120 个附着次数的观测

取胞腔秩 (1,1,1)、边界 d₁=0、d₂=[d]，让附着次数 d 从 1 走到 120。这一族的一阶整数群分别为 Z/d，约定 Z/1 为零群。若 p 整除 d，d₂ 在 Fₚ 上变为零，一阶和二阶维数都为 1。其余情况 d₂ 是同构，这两维都为 0。下表的每一对都来自不同的整数群，碰撞表示每个选定素数、每个维度的结果全部相同。

| 累积观测素数 | 不同维数组合 | 碰撞对 / 全部对 | 最小碰撞次数对 |
|---|---:|---:|---|
| 2 | 2 | 3540 / 7140 | 1, 3 |
| 2, 3 | 4 | 1940 / 7140 | 2, 4 |
| 2, 3, 5 | 8 | 1300 / 7140 | 2, 4 |
| 2, 3, 5, 7 | 15 | 957 / 7140 | 2, 4 |

四个素数只产生 15 种观察，缺少的组合要求 d 同时被 2、3、5、7 整除，最小这样的 d 为 210。保留下来的 957 个碰撞对约占 13.4%。这个比例取决于次数范围和素数面板。在这一族中，加入 7 能识别缺失素因子。加入任意素数仍无法区分 2 和 4。

![上图为前 24 个附着次数在四个素域的探测结果，下图为四个累积素数面板的碰撞对数。](evidence/observations.png)

```bash
python -B experiment.py --limit 120 --primes 2 3 5 7 --out replay
python -B -m unittest -v test_shadow
python -B oracle.py
```

[原始观测](evidence/observations.csv) 每行保存次数、整数群阶、素数和三个维数。[完整分组](evidence/groups.csv) 列出面板各等价类成员，[汇总](evidence/panels.csv) 给出计数。若一组大小是 m，则该组贡献 m(m−1)/2 对。最小见证先取较小的第二个次数，再取较小的第一个次数。改动 `--limit`（2…5000）或调换 `--primes` 的顺序，可以重算每个前缀面板。重复使用输出目录会覆盖其三个同名 CSV。附图可选用 Matplotlib 3.7+ 从原始 CSV 重绘。

```bash
python -B figure.py replay replay/observations.png
```

## 判读范围与依据

记 bᵢ 为整同调自由秩，tᵢ(p) 为该维整数不变因子中被 p 整除的个数。泛系数定理给出 **dim Hᵢ(Fₚ) = bᵢ + tᵢ(p) + tᵢ₋₁(p)**，其中 t₋₁=0。若另有有理秩，就能从最低维起逐维求出所测素数的 tᵢ。这个数无法给出素因子的指数。以射影平面为例，H₂(Z)=0，F₂ 中看到的二维类却有一个，来自 H₁ 的 Z/2。若连自由秩都未知，有限观测还可能混淆自由部分与挠，例如对面板 {2,3,5}，d=0 和 d=30 在三维的观测相同。

整数算法以精确行列式计算 Δⱼ，即全部 j 阶子式绝对值的最大公约数。约定 Δ₀=1。最后一个非零阶为有理秩，相邻正 Δ 的比为 Smith 不变因子。Hᵢ 的自由秩是链群秩减去相邻两个边界的有理秩。由于 Cᵢ/ker dᵢ 同构于自由群 im dᵢ，ker dᵢ 是 Cᵢ 的直和项；又因 im dᵢ₊₁ 包含于此核，coker dᵢ₊₁ 与 Hᵢ 有相同的挠部分。因此可以从 dᵢ₊₁ 的大于 1 的不变因子读出 Hᵢ 的挠阶。子式枚举随矩阵尺寸快速增长，这限制了本实现的适用规模。输入只承诺自由整数链复形，程序不从任意矩阵重建几何空间，也不求同伦型或代表循环。

模型、最小实验和资料依据见 [立项约定](PROTOCOL.md)、[三项参照](REFERENCES.md)、[版本与验证记录](VERSIONS.md)。核心实现为 [homology.py](homology.py)，有限域向量穷举在 [oracle.py](oracle.py)，独立的子式排列展开和已知群检验在 [test_shadow.py](test_shadow.py)。
