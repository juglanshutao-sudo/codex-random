# Rational Word Witness · 权序列等价台

替换加权模型时，同一输入词可以经过多个状态路径，各路径的有理权重还会相消。这个命令行工具检查两个模型在**所有有限词**上的权重是否一致。相同时输出可交给另一程序验证的闭包证书。发现差异时输出最短区别词、精确分数与逐前缀状态。同长词按输入字母表顺序取第一个。

## 五分钟跑通一次模型替换

需要 Python 3.8 或更高版本及标准库。在项目目录运行以下命令。

```sh
python3 demo/run.py
python3 rww.py compare examples/account-equivalent.json > proof.json
python3 rww.py verify examples/account-equivalent.json proof.json
python3 rww.py compare examples/account-regression.json > witness.json
python3 rww.py verify examples/account-regression.json witness.json
python3 rww.py evaluate examples/account-regression.json '["deposit","tick"]'
```

示例账户的左模型维护余额和常数 1，三个事件分别增加 3/2、扣除 1/3、将余额减半。替换模型以余额和「余额加一」为坐标。第一对模型的证书含两个基行。第二对将一个衰减系数改成 2/3。单独存款或单独衰减都与旧模型一致。先存款再衰减时，两边得到 **3/4** 和 **1**，差是 **−1/4**。可把返回的令牌数组直接放入回归测试。

| 输入文件（examples/） | 能复核的情形 |
| --- | --- |
| account-equivalent.json | 支持三个事件的有理权账户在变换坐标后保留行为 |
| account-regression.json | 单个参数变化，最短词包含存款和衰减两个事件 |
| cancel.json | 两条权值相反的冗余路径对任意长度精确抵消 |
| fourth-difference.json | 总维数为 5，第一次分歧出现在 4 个 t，权重 352 与 328 |
| empty-witness.json | 空字母表的唯一输入是空词，两边权重为 2 与 1/2 |
| first-token.json | z 和 a 都能区别模型，输入表把 z 排在前面 |
| invalid-denominator.json | 分母为零的输入返回错误 |

## 输入自己的模型

模型对是 UTF-8 JSON 对象。下面这一对将每个 `tick` 的倍率从 1/2 改成 2/3。将它存为 `pair.json` 后可直接运行 `python3 rww.py compare pair.json`。

```json
{
  "alphabet": ["tick"],
  "left":  {"initial": [1], "final": [1], "transitions": {"tick": [["1/2"]]}},
  "right": {"initial": [1], "final": [1], "transitions": {"tick": [["2/3"]]}}
}
```

每侧的初向量和终向量长度均为该侧维数。每个字母恰有一个方阵。矩阵第 i 行、第 j 列是从 i 到 j 的转移权。初向量从左侧乘入，随后按词中事件次序乘矩阵，最后乘终列得到标量。空词 `[]` 使用单位矩阵。事件可以是「存款」这样的多字符令牌。权重可写成 JSON 整数、整数字符串或分数字符串，分母为正。小数应显式换成分数，例如把 0.1 写为 `"1/10"`。所有计算均使用精确有理数。

| 子命令 | 成功结果 |
| --- | --- |
| `compare MODEL` | `equivalent` 附基行、初始坐标和按字母排列的闭包坐标，或 `different` 附反例与轨迹 |
| `evaluate MODEL '["event"]'` | `evaluated` 附两侧权重、左减右的差以及含空前缀的完整轨迹 |
| `verify MODEL PROOF` | `verified` 附核验的结论及绑定模型的 SHA-256 |

所有命令均支持 `--work N`。有效结论和核验成功的退出码均为 0，错误输入或证书为 2，资源不足且未得到本次操作结论为 3。JSON 结果写入标准输出。输入权重先约分再生成模型标识，改变字母表次序会改变标识。

## 判定与核验的依据

对两台机器取分块对角转移，拼接其初向量，把右侧终向量取负再拼接。于是任意词的终投影恰等于两侧权重之差。比较器按字长及字母顺序访问前缀。若新行在更早各行的张成空间内，对它乘任何固定后缀矩阵也得到这些更早行的同一线性组合。若被跳过的前缀接此后缀能区分模型，则其中至少一个更早前缀接相同后缀也能区分。因此只扩展独立行仍可找到规定顺序的首个最短词。总维数为 d 时，最短区别词长至多 d−1。

等价证书将每个基行绑定到产生它的原始前缀。`verify.py` 重放这些前缀、核验独立性与零终投影，再重建初向量，并对每个字母和每个基行重算矩阵作用、检查闭包坐标。由归纳可知任意词的行都属于此空间，因此其终投影恒为零。

反例核验另用反向列向量。长度 k 的列空间由所有恰长 k 的后缀作用于终列张成。核验器逐层检查所有更短长度，再在首个不同位置检查每个次序更早的字母与其余后缀。只有最短性、同长次序和完整数值重放全部吻合才接受。`verify.py` 不依赖比较器模块。

## 给模型作者的结构诊断

`trim` 列出各侧原状态编号（从 0 开始）。`kept[k]` 是精简模型第 k 个坐标在原模型中的编号。`unreachable` 从任意非零初权出发均不可达，`reachable_without_final` 可从初始到达，却不能沿任何非零边进入非零终权。任一有贡献的完整路径上的每个状态必须同时通过两项检查，因此删去其余状态对每一个词、每一侧的**精确权重**均无影响。如果一侧没有保留状态，输出一个初权、终权和自环权均为 0 的占位状态，使模型满足原有输入规范。不同非零路径之间的线性相消仍可能使模型进一步缩小。

```sh
python3 rww.py trim examples/support-trim.json > support.json
python3 rww.py verify-trim examples/support-trim.json support.json
python3 rww.py trim examples/support-trim.json --model-only > compact.json
python3 rww.py compare compact.json > compact-witness.json
python3 rww.py verify compact.json compact-witness.json
```

样例的左侧从四个坐标保留原编号 1，右侧两个坐标均不可达。交接包内含精简模型、原及新模型摘要和坐标分类。核验器独立从矩阵迭代到固定点，逐项验证映射、初终边界、每个保留的转移系数以及空侧的占位状态。产生的精简模型可继续比较、求值和交换证书。原始反例的状态轨迹始终沿用原坐标，核验最短性时才转入受支持的路径坐标。[结构诊断样例](examples/support-trim.json) · [可交换的映射包](evidence/v3/support-package.json) · [精简模型](evidence/v3/projected.json)

## 资源范围与证据

模型文件上限 1 MiB，证书文件上限 8 MiB。两侧合计至多 40 个状态，每侧至少一个。字母表至多 16 个不重复的可打印令牌，每个至多 64 个字符。单独求值词长至多 256。输入约分后分子绝对值及分母至多 512 位，运算中间值至多 2048 位。默认工作预算为 2,000,000，上限为 20,000,000。预算按向量运算长度记账，实际用时也受整数位数影响。反例最短性核验可能比发现反例需要更多工作量。遇到 `inconclusive` 可查看原因；`--work` 仅调整标量工作预算。

```sh
python3 evidence/v0/probe.py
python3 -m unittest -v
python3 demo/run.py
```

[预注册风险与验证口径](research/protocol.md) · [三个参照与取舍](research/references.md) · [阶段记录与原始输出](evidence/STAGES.md) · [可交换的等价证书](evidence/v1/account-proof.json) · [可重放的回归反例](evidence/v1/account-witness.json)

源码、原创示例和说明采用 [MIT 许可证](LICENSE)。运行和测试均使用 Python 标准库，研究参照保留各自原有授权。本项目以稠密矩阵表示有理数域模型，当前工作预算内的大规模性能尚未建立基准。

[独立评审与复验记录](reviews/README.md)
