# 张量收缩账本 · Contraction Ledger

给定相同的三个矩阵，先乘哪两个，会决定要暂存多少个数。输入小张量的明确表达式、形状与元素，这个解释器按两种顺序执行，列出每一步仍需保留的指标、允许消去的指标及乘法和加法次数。最后逐个枚举原式的指标取值，核对两条路径是否得到完全相同的结果。

## 跑一遍矩阵链

在本目录运行，CLI 和 SDK 仅需 Python 3.10 以上标准库。本次环境为 Python 3.12.14。

```sh
python3 -B cli.py compare examples/chain.json
python3 -B cli.py compare examples/chain.json --json > my-chain.json
python3 -B cli.py verify examples/chain.json my-chain.json
```

`ab,bc,cd->ad` 让三个矩阵依次连接。输入形状为 12×2、2×15、15×1。两种次序都输出 12×1，首项是 54，末项是 736。

| 路径 | 首个计算 | 中间结果元素数 | 总乘法 | 总加法 | 活跃元素峰值 |
| --- | --- | ---: | ---: | ---: | ---: |
| 从左到右 | 前两个矩阵产生 12×15 | 180 | 540 | 348 | 249 |
| 最少当步运算 | 后两个矩阵产生 2×1 | 2 | 54 | 40 | 71 |

第一步若选前两个，`c` 还要和第三个矩阵对齐，故保留 `ac`、消去 `b`。若选后两个，`b` 还要和第一个矩阵对齐，故保留 `bd`、消去 `c`。两条路径各自只生成一个非最终中间张量，大小相差 90 倍。原式的 360 个全局指派提供第三份数值答案。[输入](examples/chain.json) · [终端账本](evidence/chain.txt) · [完整证书](evidence/chain-certificate.json)

## 写一条表达式

```json
{
  "expression": "i,i,i->",
  "operands": [
    {"shape": [2], "values": [2, 3]},
    {"shape": [2], "values": [5, 7]},
    {"shape": [2], "values": [11, 13]}
  ]
}
```

`i` 在三个输入中共享。第一步得到保留 `i` 的 [10,21]，第二步才可求和，得到 10×11 + 21×13 = **383**。若把头两个向量先做点积再乘第三个向量的和，会算出 744。[可运行输入](examples/shared.json)

- 每个英文字母标记一个轴，大小写有别。同名字母在所有位置长度一致。逗号分隔操作数，箭头右侧明确列出输出轴及其次序，空白忽略。左侧空项表示标量，箭头右侧为空表示标量输出。
- 每个操作数带非负整数 `shape` 及行主序一维 `values`，最后一轴变化最快。标量的形状是 `[]`，有一个值。零长度轴用空数组存值，沿空域求和得到 0。
- 输入数值可写 JSON 整数、带引号的分数（如 `"-2/7"`）或带引号的有限小数（如 `"0.125"`）。内部按精确有理数运算，输出为整数或最简分数字符串。语法范围为显式求和、轴相等约束和排列，超出范围的隐式输出、省略号与长度广播会报错。
- 输入最多 32 个操作数，每个轴长度、每个张量的元素数、每步枚举数和全局指派数各自上限 250,000。无外部计算服务。所有张量和结果都在内存中，因此适合诊断小算例。

| 想核对的行为 | 输入命令的文件 | 预期 |
| --- | --- | --- |
| 同一因子重复轴取迹 | [trace.json](examples/trace.json) | `ii->` 只加 1、5、9，得 15；改成 `ii->i` 返回这三个对角元素 |
| 只改变输出次序 | [transpose.json](examples/transpose.json) | `ij->ji` 输出形状 [3,2]，元素 [1,4,2,5,3,6]，乘加均为零 |
| 标量参与乘法 | [scalar.json](examples/scalar.json) | `,i->i` 得 [4/3,1/24] |
| 两个同名轴长度矛盾 | [bad-shape.json](examples/bad-shape.json) | 退出码 2，指出 A0 的轴 i 长度为 3，此前为 2 |

以 `python3 -B cli.py compare examples/trace.json` 运行其中一例。将文件名写成 `-` 可从标准输入读取。文本模式最多预览 24 个值，`--json` 输出全部结果。

## 怎样读账和重算证书

每一步从选中的因子读取具名轴。只要轴出现在目标输出或任一剩余因子，就保留；`remaining_users` 记录哪些未选因子仍会用到这个轴。其余轴全部消去。遇到同一操作数内重复的字母，所有同名位置使用同一坐标。最终步骤按箭头右侧的顺序写出元素。

设该步保留轴尺寸之积为 O，消去轴尺寸之积为 R。没有轴时积为 1。每个新元素累积 R 个项，第一项直接赋值。二元步骤因此有 O×R 次乘法和 O×max(R−1,0) 次加法。一元步骤只需相同的加法，取对角或换轴的访存单独体现为结果元素数。分数乘法也按一次标量乘法计。

- `left` 总选活跃表最左两个因子。`greedy` 在所有对中最小化当步乘法加加法之和，并列时选结果较小的，再按活跃表位置选最靠左的一对。新结果占据原左项的位置。局部搜索不保证整条路径最优。
- `peak_intermediate` 取所有非最终步骤结果中的最大元素数，没有中间步骤记 0。`largest_result` 也纳入最终结果。在示例的贪心路径上，二者分别为 2 和 12。
- `live_elements` 计算本步开始时所有活跃张量，加上即将写完的新结果；`peak_live` 取全程最大值。它是理想逐步释放下的逻辑槽数。Python 对象、分子分母位宽、索引缓存、输入副本及核对器的空间都在此口径之外。运行时间须单独测量。
- 证书含规范化输入的 SHA-256、轴长、各步输入 ID/形状、保留和消去轴、每组项数、逐步成本、总账、结果及独立枚举次数。核验命令以另存的输入重算整份证书并逐字段比较。轴长相同、非对角值被改的两份取迹输入即使结果相同，也会有不同指纹。

SDK 使用与 CLI 相同的字典格式。

```python
import json
from pathlib import Path
from ledger import compare, verify

problem = json.loads(Path("examples/shared.json").read_text(encoding="utf-8"))
cert = compare(problem)
assert cert["paths"]["left"]["steps"][0]["remaining_users"] == {"i": ["A2"]}
assert cert["result"]["values"] == [383]
assert verify(problem, cert)
```

## 需求与对照

目标使用者是核对 Einstein 表达式的数值程序开发者与学习者。NumPy 和 opt_einsum 的公开示例都把选择收缩顺序、估算计算量、检查最大中间结果列为实际工作步骤。我们据此把“为什么此处可以消去这个轴”和“结果能否由原式重算”作为交付目标。需求证据来自工具文档和论文，此次未开展用户访谈。

| 参照 | 查看方式与具体对照 |
| --- | --- |
| NumPy | 阅读显式输出、对角、转置示例及路径示例。在 NumPy 2.3.5 实测 300 个固定种子小例逐元素相等。矩阵链中 NumPy 也先选 (1,2)，`Largest intermediate` 为 12。本账把非最终中间单列为 2。NumPy 显示的 109 次估算 FLOP 与本解释器实际执行的 54 次乘法、40 次加法使用不同计数约定。[求和手册](https://numpy.org/doc/stable/reference/generated/numpy.einsum.html) · [路径手册](https://numpy.org/doc/stable/reference/generated/numpy.einsum_path.html) · [实测报告](evidence/numpy-v1.txt) |
| opt_einsum | 阅读双阶段路径设计、逐行收缩表及微扰理论表达式例。其文档提供穷举、动态规划、分支和贪心搜索。本工具的可比较对象是两条确定性路径，另提供逐步指标引用、标量计数和可重算证书。本次对照基于文档。[路径查找](https://optimized-einsum.readthedocs.io/en/stable/path_finding.html) |
| Gray 与 Kourtis，Quantum 5, 410 (2021) | 查阅论文摘要关于不规则网络、路径对计算与内存代价的影响及随机路径搜索。这里用小规模、可逐项穷举的链与三方共享轴观察两种代价；规模与方法不足以复现论文的量子电路性能结果。[Hyper-optimized tensor network contraction](https://arxiv.org/abs/2002.01935) |

目录登记中相近的自动求导作品追踪反向梯度，本项目研究同一前向求和值在不同括号顺序下的成本。实现与示例为本项目自写，运行仅调用 Python 标准库，交叉验证脚本另用 NumPy（BSD-3-Clause）。文献提供方法参照。

## 阶段与复验

```sh
python3 -B evidence/v0.py
python3 -B -m unittest -v
python3 -B cli.py verify examples/chain.json evidence/chain-certificate.json
python3 -B evidence/numpy_check.py
```

- **V0** 用三向共享指标构造可证伪的试验，将提前消去与保留分量两种中间式独立算到结尾。正确的分量路径与逐项原式均为 383。[运行代码](evidence/v0.py) · [原始输出](evidence/v0.txt)
- **V1** CLI 和 SDK 均可交付完整路径与证书。11 个测试覆盖实际命令、成本手算、逐步引用、标量、分数、空轴、转置、对角、非法输入和证书篡改。另以固定种子对 300 个随机整数系统比较 NumPy 的形状与每个元素。最后一条复验命令需要 NumPy，其余三条仅需标准库。[测试](test_ledger.py) · [测试输出](evidence/tests-v1.txt) · [外部基准脚本](evidence/numpy_check.py)

负责人为 `/root/p16`，批次为 `20261202-2a9598eba2c8`，登记提交 `3daadb5`。V1 已冻结，独立审查与后续迭代待批次安排。[实现](ledger.py) · [命令入口](cli.py) · [项目元数据](project.json)
