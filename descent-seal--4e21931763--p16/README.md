# 递降印契 · Descent Seal

[本版交付状态与独立复验记录](RELEASE.md)

写一对交换参数的互递归函数，找出计数器究竟在哪几次调用后下降，再把判断交给独立程序重放。输入是自然数尾调用小语言，结论覆盖文件中的每个入口和任意自然数实参。

**项目** 20261202-4e21931763-P16 · **批次** 20261202-4e21931763 · **类别** G 基础系统 · **运行** Python 3.10+ 标准库，已在 Linux x86_64 / CPython 3.12.14 实跑。

## 从两跳下降开始

在项目目录运行以下命令。第一条显示两个调用点和全部幂等自环。第二条从原程序重新验证已保存的证书。第三条展开第 2 号矩阵的两个调用。

```sh
python3 -B seal.py check examples/relay.json --save /tmp/relay.cert.json
python3 -B replay.py examples/relay.json /tmp/relay.cert.json
python3 -B seal.py explain examples/relay.json /tmp/relay.cert.json 2
python3 -B seal.py run examples/relay.json left 3 19 --trace
```

`left(remaining, tag)` 在 `remaining>0` 时去 `right(tag, remaining-1)`，随后回到 `left(remaining-1, tag)`。两张直接矩阵都没有严格对角元。闭包有 5 张不同的矩阵，第 2 号自环在 `remaining` 上严格下降，第 3 号在 `right.count` 上严格下降。实跑从 `left(3,19)` 经六次尾调用返回 19。

[V3 守卫、可达性与退出码](evidence/v3.txt) · [V1 完整演示](evidence/demo.txt) · [可重开的成功证书](evidence/relay.cert.json) · [可重开的未证明见证](evidence/lost.cert.json)

## 写一个程序

```json
{"functions":{"drain":{"params":["amount"],"body":{
  "if0":"amount",
  "zero":{"return":0},
  "positive":{"call":"drain","args":[{"pred":"amount"}]}
}}}}
```

每个函数声明有序的 `params` 和一个 `body`。分支使用 `if0/zero/positive`，可以嵌套；同一路径每个参数最多测试一次。叶子是 `return` 或尾调用 `call/args`。表达式可用自然数常量、参数名和已知为正的参数的 `pred`。禁止负数、布尔值、重复键、缺分支、未声明的变量、错误元数或越过守卫的前驱。函数数为 1–32，每个函数 0–8 个参数。入口名和参数名使用 ASCII 字母、数字、下划线，最长 64 字符，开头须为字母或下划线。

每条路径含唯一调用地址，如 `left.p` 是该函数正分支，`.z` 是零分支。复合矩阵始终以初始调用者参数为行、最终被调者参数为列。`<` 表示列参数严格小于行参数，`=` 表示小于等于，`.` 表示缺乏比较信息。复制参数产生弱弧，受守卫的前驱产生严格弧，在证书格式 2 中，字面量 0 对已知为正的行参数产生严格弧，对其他自然数行产生弱弧。其他常量保守地产生未知列。格式 1 的所有常量都产生未知列；重放、解释会选用档案中声明的版本。用一对明确的函数名保留零行和零列矩阵的类型。

## 如何相信结论

1. 从每个源调用点提取一个大小关系图。一个函数中的不同调用点分别保留。只有来源、目的和矩阵都相同才可共用闭包项。
2. 从所有调用图开始，按广度优先向右拼接类型兼容的原始调用。同一中间参数两端都有弧才能连通；其中任一段严格则整条链严格，多条链有严格者优先。每个新图记录一个较早前缀及最后的调用点，所以可恢复一个最短的调用点序列。
3. 检查饱和集合中所有同函数图。若矩阵平方等于自身，它是幂等自环。每个这样的自环至少有一个 `<` 对角元时，大小变化原理保证任何无限调用链将迫使某个自然数线程无限严格下降，自然数的良基性排除了该情形。无调用或无回路时，这个条件也成立。
4. `replay.py` 只共享源语法和规范化摘要，另写了用稀疏弧集合表示的提取器与复合运算。它从原文件验证每一项的非空来源、原始生成元的完整性，以及每项右接任一相容生成元仍在表内。对路径长度归纳即得全部非空路径都在表内。它再独立核对所有幂等环、严格位、判词与失败见证。SHA-256 绑定规范化源程序；真正的证明检查来自上述重放。

| 命令状态 | 退出码 | 如何解读 |
| --- | --- | --- |
| `check PROVED` | 0 | 对该语言的所有输入都终止 |
| `check UNPROVED` | 1 | 给出可重复的抽象环，该环不满足判据；具体运行可能终止 |
| `check BUDGET` 或 `run fuel` | 3 | 达到图数或尾调用数上限，可增大对应预算重试 |
| 非法输入、证书被拒绝 | 2 | 修正报告所指的问题后重新运行 |
| `replay VERIFIED` 或 `run returned` | 0 | 分别表示档案的结论复核成功、一次实跑返回 |

`check --budget N` 限制不同图的总数（默认 2048，范围 1–100000），只在再发现新的图时超限；恰好装下全部闭包可正常出证书。超限保存的是含阶段计数的报告，复核器会拒绝把它当完整证书。`run --fuel N` 限制尾调用数，若第 N 次调用后到达返回分支仍可返回。已保存证书可用 `explain` 按编号查看源分支守卫、实参表达式、零常量规则及累计矩阵，已存在的输出路径会被完整替换。

## 这个环能真的走第二圈吗？

同一段调用序列在大小变化图中可以重复，具体程序还要满足每一条分支守卫。`probe` 先重放整个证书，再精确求解所选自环的一圈、连续两圈和一圈后原状态重复三个问题。默认检查失败见证，也能通过 `--node` 选择已证程序中的自环。

```sh
python3 -B seal.py check examples/reset.json --save /tmp/reset.cert.json
python3 -B seal.py explain examples/reset.json /tmp/reset.cert.json 0
python3 -B seal.py probe examples/reset.json /tmp/reset.cert.json --node 0
python3 -B seal.py probe examples/lost.json evidence/lost.cert.json
python3 -B seal.py probe examples/repeat.json evidence/repeat.cert.json
python3 -B seal.py probe examples/relay.json evidence/relay.cert.json --node 2 --json
```

| 选中的调用路径 | 一圈 | 连续两圈 | 一圈后完全相同的具体状态 |
| --- | --- | --- | --- |
| `reset.p` 把正参数设为 0 | 从 1 可走 | 第二次要求参数仍为正，矛盾 | 无 |
| `once.z` 从 0 跳到 7 | 从 0 可走 | 第二次要求 7 等于 0，矛盾 | 无 |
| `swap.p → swap.p` 连续两次交换 | 从 [1,1] 可走 | 可走 | [1,1]，按源程序回放后相同 |
| `left.p → right` 交换并递减 | 从 [1,0] 可走 | 从 [2,0] 可走 | 无 |

每个活跃参数在这门语言里始终是原始变量加一个整数偏移，或是一个常量。沿路径代入可以把每个零/正守卫化为原始变量的整数上下界，区间相交为空时给出首个冲突位置。若一圈后要求状态相同，输出表达式又给出变量间的平移等式或常量锚点。解算器沿等式图传播偏移，求与区间相容的整数解，并在返回固定点前用源程序实际执行一圈。空元组也是合法的固定点，对应 JSON 的 `[]`。

没有固定点的结论只覆盖所选路径的一圈。即使这个环不能走两圈，其他路径仍需单独分析；工具保留原证书的 `unproved` 判词。确认了相同函数和参数可重复时，这个确定性语言才有相应输入发散的具体见证。`--json` 输出给出可行初值、冲突守卫和固定点，便于再检查。

## 校验与边界

```sh
python3 -B evidence/v0.py
python3 -B verify.py
python3 -B verify_guards.py
python3 -B verify_probe.py
python3 -B seal.py check examples/arity.json
python3 -B seal.py check examples/relay.json --budget 4
python3 -B seal.py check examples/lost.json --save /tmp/lost.cert.json
python3 -B replay.py examples/lost.json /tmp/lost.cert.json
python3 -B seal.py run examples/lost.json once 0 --trace
python3 -B seal.py check examples/zero-arity.json
python3 -B seal.py check examples/unsafe-pred.json
```

`lost` 的零分支调用 `once(7)`，正分支立即返回。对输入零，实跑返回 7；抽象丢失常量与下一次分支之间的关联，因此得到没有严格对角元的幂等环。`stuck` 提供实际可重复的原样调用；`zero-arity` 检查零参数经过单参数中间函数的回路；`arity` 展示 2×1 与 1×2 的复合。所有示例均为本项目构造，并用公开的 JSON 格式运行。1–32 个函数和图数预算面向小程序，大量参数排列仍可能导致指数级闭包增长。

## 立项、参照与差距

面向程序语言学习者和审查终止分析结果的开发者。一个逐调用、仅看同位置参数是否下降的朴素办法会漏掉换位后的计数器；手填闭包又难以复核遗漏。项目目标是让用户能从源分支一路追到合成结论，验收看换位、失证、预算和篡改各自是否被区分。与模式覆盖分析或只执行有限步的检查相比，本项目对互递归路径计算大小变化闭包。

- Ben-Amram 与 Lee 的论文定义 2.9–2.10 和定理 2.11 给出关系复合、幂等及严格对角判据。这里实现该判定及独立的闭包见证；论文还讨论构造全局排名函数，本项目的输出是图证书。[Ranking Functions for Size-Change Termination II](https://lmcs.episciences.org/1000/pdf)
- Agda 官方接口中 `terminates` 检查完成调用图；`TerminatesNot` 附带出现问题的调用路径。这里同样从每处源调用起步，失败见证保留调用地址。Agda 处理的结构递归和 guardedness 超出本语言的自然数范围。[Agda.Termination.Termination](https://agda.github.io/agda/Agda-Termination-Termination.html)
- Arend 官方说明第 2、4、5 节给出调用矩阵行列、组合运算、九参数置换带来的闭包膨胀和幂等判据。本工具按源行和目标列显示路径，并报告资源耗尽。Arend 使用强连通分量及 IDE 图形浏览，本版按全程序饱和，通过终端查询矩阵。[Arend termination checker](https://arend-lang.github.io/documentation/language-reference/term-checker.html)

参照实际打开核对，记录日期 2026-12-02 至 2026-12-03 UTC。无第三方代码、数据、图片或运行时依赖被打包。仓内实现、样例与证书为本项目原创；参考著作和软件归原作者，依其发布条款。

[迭代与独立审查状态](REVIEW.md) · [作者实测原始输出](evidence/checks.txt)
