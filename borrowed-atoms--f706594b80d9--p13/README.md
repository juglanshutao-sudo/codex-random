# 借来的名字 · Borrowed Atoms

输入带绑定符和未知项的方程组，求出使两边 α 等价的最一般替换，以及自由参数还须满足的原子新鲜性条件。适合检查编程语言笔记里的绑定规则、试验反例，或把一次冲突追溯到原式。Python 3.10+，仅需标准库。以下命令均在本目录运行。

```sh
python3 -B atoms.py solve examples/rebind.nom --trace
```

示例把一个 lambda 的绑定名从 `a` 改成 `b`。待解的 `X` 和 `Y` 代表任意有限项。

```text
lam([a]pair(a, X)) = lam([b]pair(b, Y))
d # (d c)*Y
```

输出的替换为 `X := (a b)*Y`，`Y` 是自由参数。改名需要 `a # Y`，第二行经过逆置换得到 `c # Y`。因此可以取 `Y := b`、`X := a`，让两个 body 中的原子都被各自的绑定符约束。若取 `Y := a`、`X := b`，即使满足替换式，原方程两边的自由原子也不同。

## 检查具体解

```sh
python3 -B atoms.py check examples/rebind.nom examples/rebind.good
python3 -B atoms.py check examples/rebind.nom examples/rebind.bad
```

具体替换每行写 `X := 项`，须给每个输入未知项一个地项（不含未知项）。第一条返回 0，第二条返回 1 并给出不成立的原式行号。`solve` 会用独立的绑定索引表示检查整个符号解，还会用闭项 `[w]w` 实例化所有自由参数，打印并验证一个地项见证。

## 方程语言

| 写法 | 含义 |
|---|---|
| `a`、`x2` | 小写字母开头的原子，名称相同才相等 |
| `X`、`Body` | 大写字母开头的未知项，可实例化 |
| `unit()`、`pair(t, u)` | 构造子由名称与元数标识，`unit` 是另一个原子 |
| `[a]t` | 单原子抽象，同名的内层绑定符可以遮蔽外层 |
| `(a b)(b c)*X` | 悬置的置换，先交换右边的 `b` 和 `c`，再交换左边的 `a` 和 `b` |
| `t = u` | 模 α 等价的方程 |
| `a # t` | `a` 在 `t` 中没有自由出现 |

每个非空行写一个约束，以 `//` 开头的后缀是注释。标识符使用 ASCII 字母、数字和下划线。空问题的解是恒等替换。文件名可用 `-` 读取标准输入。输出会将置换写成等效的规范交换序列。

名义替换在绑定符下直接实例化未知项，所以 `[a]X = [b]b` 可取 `X := a`。交换动作同时作用于绑定名和原子出现，保持自由与受绑定的关系。异名抽象比较时先加新鲜性约束，再交换绑定名对齐两侧。这里处理有限树、单一原子类别与无解释构造子。没有对象语言的 β/η 归约、类型推断、未知置换或循环项。替换和轨迹在内存中显式展开，深树受 Python 递归深度限制，带重复子项的链可产生指数大小输出。

## 追踪失败与回放

```sh
python3 -B atoms.py solve examples/late-conflict.nom --trace
python3 -B atoms.py replay examples/late-conflict.nom examples/late-conflict.certificate.json
python3 -B atoms.py replay examples/rebind.nom examples/rebind.certificate.json
```

失败样例先因改名保留 `a # Y`，随后第二行解出 `Y := pair(c, a)`。约束被再次检查，轨迹以 `L1.guard.recheck.2` 的 `a # a` 结束。路径的数字从 1 开始，表示构造子的第几个子项。`--json` 输出包含全部规则步骤、源位置、解或冲突，适合保存或管道处理。`replay` 重新运行确定性推导并逐字段校验证书。两类证书均可校验。检查地项与符号解使用独立的语义代码，失败证书回放使用同一套归约规则。证书解析在每一层拒绝同名 JSON 键。超出 4,300 位或运行环境转换上限的整数字面量按输入错误处理。

| 命令 | 0 | 1 | 2 |
|---|---|---|---|
| solve | 有解 | 无解 | 输入、I/O 或递归容量错误 |
| core | 有解，返回地项见证 | 找到不可删冲突 | 输入、I/O 或递归容量错误 |
| check | 接纳 | 原约束不成立 | 输入错误或赋值不完整 |
| replay | 证书匹配 | 证书不匹配 | 无法读取或解析输入 |

其他可直接运行的样例有 [嵌套遮蔽](examples/shadow.nom)、[有意捕获](examples/capture.nom)、[两种悬置的分歧集](examples/fixed.nom) 和 [间接循环](examples/cycle.nom)。用 `solve <文件> --trace` 查看推导。

## 定位一组不可删的冲突约束

```sh
python3 -B atoms.py core examples/cores/borrowed-name.nom
python3 -B atoms.py replay examples/cores/borrowed-name.nom examples/cores/borrowed-name.core.json
```

第一条返回 1，并保留原文件的三行，即L4 的 `a # X`、L5 的 `X = (a b)*Y`、L6 的 `Y = b`。整体无解。删掉其中任一行，剩下两行都能满足。工具逐行给出该次删除的地项见证。例中删去 L4 后可取 `X := a, Y := b`，它通过 L5、L6，恰好违反 L4。回放只对选定子集重建无解推导，再用独立的绑定索引解释器检验每个地项见证。空赋值也能为单条地项矛盾提供删除见证。

`core` 按原文件顺序尝试删除约束。删后仍无解就保留这次删除，否则记下当时的地项见证。后续删除进一步放宽约束，所以同一见证可用于最终子集。输入有 n 行约束时，提取与最终推导总共调用至多 n+2 次求解器。返回的是**按包含关系极小**的一个子集。若要确定全局行数最少的冲突，还须比较其他子集。[不同大小的独立冲突](examples/cores/two-conflicts.nom) 中，按上述顺序返回 L5、L6、L7，另一组 L2、L3 也已无解。

```sh
python3 -B atoms.py core examples/cores/borrowed-name.nom --json
python3 -B atoms.py replay examples/cores/borrowed-name.nom examples/cores/invalid-witness.core.json
python3 -B atoms.py core examples/rebind.nom
python3 -B atoms.py replay examples/rebind.nom examples/cores/consistent.core.json
```

第一条导出原行号、整行原文、子集推导和逐删见证。第二条用人为改错的见证演示拒绝，退出 1。最后两条针对有解输入，输出完整地项解并验证它，均退出 0。新证书以 `borrowed-atoms/core/1` 标识，包括 UTF-8 源文本摘要（以文本模式读取文件时统一换行符）。调整原注释或增删空行后需要重新生成。合法的其他地项见证也可通过核查，只要为子集的每个变量赋值，并且恰好违反所删除行。原 `borrowed-atoms/1` 证书保持相同格式与内容。

## 验证与证据

```sh
python3 -B -m unittest -v
python3 -B validate.py
python3 -B validate_cores.py
python3 -B evidence/v0_probe.py
```

有界实验共检查 162 个系统、27,018 组系统与地项赋值组合。直接解释原式与检查输出解均接纳 1,324 组，两种方向的误判均为 0。全局交换三个原子名后，接纳结果全部一致。删掉剩余新鲜性条件的对照多接纳了 154 组。实验对列出的有限语料穷举。同一 α 等价类的不同具名写法作为不同输入计数。

预设假设、反驳条件、三个参照及能力差距见 [研究记录](evidence/design.md)。逐系统的赋值数、接纳数、弱化对照反例和逐赋值谓词摘要见 [实验原始输出](evidence/model-grid.json)。[阶段记录](evidence/stages.md) 说明实现范围与验证边界，[测试记录](evidence/tests.txt) 保留各项结果。两项证书读取问题及复现见 [独立产品评审](reviews/product.md)，对应修复见 [V2 回归记录](evidence/v2-tests.txt)。V3 对 9 个案例的全部 145 个子集执行交叉检查，验证了 16 组逐删见证。[子集枚举结果](evidence/cores.json) 和 [当前测试记录](evidence/v3-tests.txt) 可复跑。

[独立终验记录](reviews/README.md)列有评审者、修订前后的实测、所验提交及适用边界。
