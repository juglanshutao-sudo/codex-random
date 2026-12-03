# 同拍回路 · Instant Knot

本项目 V3 已通过独立复验。[审查报告与受审版本](REVIEW.md)

读到 `x = x OR NOT x`，你可以写下唯一满足等式的答案 1。如果只允许门读取已经确定的输入，第一步该由谁给出这个 1？这套离线命令行工作台让你改动反馈回路、逐轮检查控制值，并用另一套二值算法核对所有稳定赋值。

## 运行一拍

在本目录使用 Python 3.9+，无第三方依赖。实际验证环境为 Linux、CPython 3.12.14。

```sh
python3 knot.py examples/switch.knot -i seed=1
python3 knot.py examples/switch.knot -i seed=0
python3 knot.py examples/tautology.knot --json > result.json
python3 knot.py examples/controlled-loop.knot --conditions
python3 -m unittest discover -s tests -v
```

第一个命令依次推出 `latch=1 → lamp=1 → mirror=0`。把输入改成 0，三个门都悬置。枚举得到两个解，两者都给出 `lamp=1`。若只关心 mirror 为什么悬置，查看它到环的路径 `mirror → lamp → latch → latch`。可直接打开[真实输出（seed=1）](evidence/seed1.txt)、[同一组方程（seed=0）](evidence/seed0.txt)和[唯一解的 JSON](evidence/unique.json)。

## 修改自己的方程

复制 [switch.knot](examples/switch.knot)，在文本编辑器中改写等式并保存为 UTF-8。左侧每个名称只定义一次。前向引用和反馈都合法。变量使用区分大小写的 ASCII 标识符，每行一个 `input 名称` 或 `名称 = 表达式`。常量为 0、1。运算符忽略大小写，优先级从高到低为 NOT、AND、OR，可用括号改变组合。# 开始行尾注释。给每个 input 指定一项 `-i 名=0` 或 `-i 名=1`。例如漏填、重复或输入 `seed=2` 会退出并报错，更正参数即可重新运行。

| 输入样例 | 从未知出发 | 二值赋值满足所有等式的数量 |
| --- | --- | --- |
| [x = NOT x](examples/paradox.knot) | 悬置 | 0 |
| [x = x](examples/choice.knot) | 悬置 | 2 |
| [x = x OR NOT x](examples/tautology.knot) | 悬置 | 1 |
| [x = x AND 0，后接两级门](examples/forced.knot) | 三轮推出全部线值 | 1 |

## 门值、原因与边界

每条内部线起初为 ?，代表信息尚缺。门的三值运算尊重信息偏序，? 可精化为 0 或 1。AND 的任一端读到 0 即可输出 0，OR 的任一端读到 1 即可输出 1。NOT 需等到输入确知。其余情形依据两端。每轮所有方程只读上一轮的快照，稀疏记录列出新决定的线和充分的门级理由。按事件回放即可重建任一轮。新信息只增不减，有进展的轮数至多为方程数。从全未知出发的有限单调迭代得到最小不动点。

静止后只保留仍可能影响各悬置输出的未知端。Tarjan 算法列出这些依赖中的强连通反馈分量。对每根悬置线的广度优先搜索给出一条到最近反馈分量的路径。单点分量表示实际自环。再从入口做一次限定在分量内的广度优先搜索，求出回到该入口的最短非空有向环。JSON 中拼接 `paths_to_feedback[n]` 与 `cycles_by_entry[入口][1:]` 即为完整见证。每对相邻信号都可在 `blockers` 逐边核对。并列最短路径依赖名称排序。结果只解释所给网络的逐门传播顺序。把子式化简成逻辑恒真式可能改变构造性。

每一轮推出的线值都适用于每个二值解。起始输入和常量成立，随后每个控制值或完整输入的门都保持这一性质。固定这些已证位后，对 r 根未决线枚举 2ʳ 组补全。第二个求值器用独立二值运算检查候选与全部方程，保留精确计数和前三个完整见证。默认 r 至多 14，可用 `--cap N` 调低。r=0 也会实际验证一次。超过上限仍进行三值分析并输出确知线与阻塞路径。枚举跳过时 JSON 记录 `exact=false,count=null`。当所有线已经构造出来，逐门证明也蕴含唯一解。解析允许 128 根具名线（含输入），每条右式最多 100 个词元。这里只有一拍的静态信号，无延时、寄存器或物理器件时序。

## 参照与实际差距

- Gérard Berry 在《The Constructive Semantics of Pure Esterel》第 4 章区分自我辩护与外部可建立的信号。这里用小型布尔方程呈现这一区别。完整 Esterel 的暂停、并行控制和跨拍状态另需语言运行时。[原书](https://www.college-de-france.fr/sites/default/files/documents/gerard-berry/UPL1145408506344059076_Berry_EsterelConstructiveBook.pdf)
- Sharad Malik 的论文说明反馈拓扑仍可产生只取决于当前输入的组合行为。示例用同一回路的不同输入检验这一点。本文工具只做给定向量的稳定赋值与构造性分析，未计算时序界。[论文与摘要](https://collaborate.princeton.edu/en/publications/analysis-of-cyclic-combinational-circuits/)
- Neiroukh、Edwards 与 Song 分析控制输入怎样切断环，并概括使电路呈组合行为的部分输入条件。用图 1 的两门回路作为外部对照，工具输出覆盖可构造输入的两个条件 a=0 或 b=1。这里通过有界全输入扫描提取所有极大条件，论文的符号式后向分析与规模优化不在当前实现中。[论文](https://www.cs.columbia.edu/~sedwards/papers/neiroukh2006efficient.pdf)

## 哪些外部输入能切断反馈？

运行 `python3 knot.py examples/controlled-loop.knot --conditions` 查看 [实际四行表与条件](evidence/v3-conditions.txt)。只有 a=1、b=0 时 M、N 同时悬置。把 b 改为 1，OR 门首先定值；把 a 改为 0，AND 门首先定值。在 JSON 的 `maximal_constructive_conditions` 中，每个字典是一种部分赋值，该字典未指定的输入可以任取。字典数组取并集。空数组表示无成功向量，单个空字典表示任意输入都可构造。

该模式分析至多六个外部输入，先运行 2ᵏ 次构造性分析，再按约束位数从少到多检查至多 3ᵏ 个部分条件。每个条件的全部补全均需可构造，被更一般的已确认条件覆盖时即可略过。输出的每个条件都无法再删去一项约束，条件之间允许重叠。单独用 `-i` 选择一个完整向量可继续检查逐轮理由、闭环和经典解。

## 开发与复现记录

| 版本 | 待解问题与实际变化 | 运行证据与剩余问题 |
| --- | --- | --- |
| V0 | 先写四种单变量门函数，检验未知与假被区分后能否产生四种不同结果 | [最初内核](evidence/v0_kernel.py)可直接运行。[四例输出](evidence/v0.txt)吻合手算。当时只能修改 Python 函数，没有多线链路。 |
| V1 | 增加可编辑的方程语法、同步多轮理由、未知子图分量、到环路径、有界全赋值枚举、文本与 JSON 出口 | [运行记录](evidence/v1-tests.txt)含 6 项测试。固定种子 27717 的 160 个回路在两种输入下与独立元组表示的穷举及乱序即时传播比对。还验证屏蔽依赖、上限、错误恢复和见证次序。复杂分量的内部环与多个输入条件目前需人工跟踪。 |
| V2 · IK-01 | 把经典穷举预算移到残余未决线，同时让独立二值解释器检查完整候选的每条方程。 | 15 根已证线加一个取反自环时，V1 [跳过枚举](evidence/review-before-residual.txt)；V2 [只试两组、确认无解](evidence/v2-residual.txt)。[9 项测试](evidence/v2-tests.txt)覆盖零剩余、边界、超限、完整见证及不正确候选的复核。尚缺环内逐边闭合证书。 |
| V3 · IK-02 | 为每个入口求最短闭环并与到环路径拼接。增加有界多输入条件扫描，重现控制端切断反馈的情况。 | 对 a=b、b=c、c=a、d=b，原先[只走到 b](evidence/review-before-ring.txt)，现在[可追完 d→b→c→a→b](evidence/v3-ring.txt)。在图 1 上[四个向量、两个极大条件](evidence/v3-conditions.txt)均吻合论文。[12 项测试](evidence/v3-tests.txt)覆盖多分量、自环、屏蔽支路以及每条见证边。每个环节点最多新增一次 O(V+E) 搜索，紧凑输入条件分析另受六输入界限约束。 |

P13，批次 20261202-f3af00c7，类别 G，负责人 p13。V1 冻结提交 3d05da41 已于独立审查中发现 IK-01、IK-02。[独立复验通过](REVIEW.md)。源代码、例题和运行记录均为本项目原创，使用 MIT 许可，文献权利归原作者。实现及验证工具为 Python 标准库、unittest 和命令行。
