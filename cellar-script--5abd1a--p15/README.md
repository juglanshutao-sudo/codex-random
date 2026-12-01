# CellarScript · 可逆栈工坊

在普通栈语言中，丢掉栈顶便丢失了恢复它的信息。CellarScript 让学习者写出一个变换，把结果交给新进程，再只用程序与结果还原输入。八位字会回绕，因此溢出、条件退栈和逆向次序都能用短程序逐步观察。

## 从相邻两项算出下一对

需要 Python 3.10 或以上，只使用标准库。在本目录运行以下命令。

```sh
python3 cellar.py run examples/fibonacci.cell '[0,1]'
python3 cellar.py back examples/fibonacci.cell '[21,34]'
python3 cellar.py roundtrip examples/fibonacci.cell '[0,1]' --trace
```

前两个进程分别输出 `[21, 34]` 与 `[0, 1]`。第三个在 stdout 写入包含 input、output、recovered 的 JSON，将每条执行指令及执行后的栈写成 stderr 上的 JSON 行。每条记录给出方向、步数、定义块名、源行号和实际执行的指令。逆向在原行号显示逆指令。

```
def next
  swap
  add
end
run
  repeat 8
    call next
  end
end
```

`swap` 后栈尾为 `b a`，`add` 保留下面的 `b` 并将顶字变成 `a+b`。再执行八次负向变换，从 `21 34` 得到 `0 1`。可改动次数与输入，也可把 `call` 换为 `undo` 比较方向。

## 把逆程序保存下来

```sh
python3 cellar.py run examples/borrow.cell '[127]'
python3 cellar.py invert examples/borrow.cell > returned.cell
python3 cellar.py run returned.cell '[127,7]'
python3 cellar.py run returned.cell '[127,8]'
```

新文件是可编辑的普通 CellarScript 源码。在正向，程序压入临时零字，累加来源字、循环移位并加九。逆程序会用 `pop 0` 验证临时字已归零。第三条命令恢复 `[127]`；第四条退出码为 2，报告具体失败的步数、栈顶实际值与期望值。失败没有最终结果写到 stdout。启用轨迹时，stderr 保留出错前已成功执行的步骤。

## 写程序

每个非空行写一条指令或块标记，`#` 后为注释。先写零个或多个 `def name ... end`，最后写唯一的 `run ... end`。名称用小写 ASCII 字母开头，可接小写字母、数字与下划线。保留字不能用作定义名。字面量为十进制非负整数，最多五个数字。所有栈示例的右端是顶端，`a b` 表示栈尾的两格。

| 指令 | 栈尾变化 | 逆指令 |
|---|---|---|
| `push k` | 追加常量 k | `pop k` |
| `pop k` | 栈顶必须等于 k，然后移除 | `push k` |
| `plus k`, `minus k` | 顶字加 k 或减 k | 两者互逆 |
| `swap` | `a b → b a` | 自身 |
| `rot`, `unrot` | `a b c → b c a` 或 `c a b` | 两者互逆 |
| `add`, `sub` | `a b → a (b+a)` 或 `a (b−a)` | 两者互逆 |
| `mix` | `a b → a (b XOR a)` | 自身 |
| `rol`, `ror` | 顶字的八个比特循环左移或右移一位 | 两者互逆 |
| `call name`, `undo name` | 展开先前的已定义块，正向或逆向执行 | 两者互逆 |
| `repeat n ... end` | 顺序执行块体 n 次，允许零次 | 由逆块体重复 n 次 |

所有字与立即数 k 均在 0–255，算术模 256，初始栈以 JSON 整数数组输入。机器最多存 256 格。容量、深度或哨兵不满足时程序在该输入上无定义。每个合法单步给出一对一的部分函数，复合块按相反顺序运行每条指令的逆即可恢复源栈。这个结论还依赖容量检查在两个方向采用同一上界。程序没有外部调用、求值器或运行时循环。

编译限制为 UTF-8 源文件 262144 字节、每个展开块 8192 条原语、顺序保存的定义合计 65536 条，重复次数最多 4096，重复块最多嵌套 31 层。例程只可引用先前定义，禁止递归。空块是恒等变换；`repeat 0` 的块体仍需通过语法和限额检查。输入错误与运行错误使用退出码 2，成功使用 0。

## 三个可编辑的练习

- [相邻 Fibonacci 数](examples/fibonacci.cell) 验证两格协同算术和固定重复。
- [借用临时格](examples/borrow.cell) 和[保存的逆程序](examples/return.cell) 验证带常量守卫的部分可逆变换。
- [换基加一](examples/conjugate.cell) 把一字节的表示转两位，进行加法，再调用同一定义的逆。编辑中间的常量，可以改变变换而保留可逆性。

## 执行前检查栈高

```sh
python3 cellar.py check examples/borrow.cell
```

`forward.input_height` 为 `[1,255]`。程序至少需要一个输入格，而且要为临时格留出一格。净增长是 1，相对初始高度的最大增长也是 1。逆向区间是 `[2,256]`，净增长为 −1，结束前需要通过一个常量守卫。返回的数组表示含两端的区间，`null` 表示任何合法栈高都会越界。这个检查只计算高度。比如 `push 2` 接 `pop 3` 有可行高度，但没有可以满足守卫的数据。[实测输出](evidence/borrow-effect.json)

对第 i 个原语，令 d 为截至该步之前的累计高度变化，r 为其所需格数。输入栈高 h 必须满足 h ≥ r − d。对所有原语取最大下界，同时用最大累计增长 p 给出 h ≤ 256 − p。这些不等式同时覆盖了全部执行前缀，所以高度区间是精确的。展开后的检查对指令数线性。

## 追踪同一处定义的多次调用

```sh
python3 cellar.py run examples/guard.cell '[3]' --trace
```

定义第 2 行的 `pop 3` 在第 5 行调用时成功，在第 7 行调用时看见 5 并失败。最后一个 JSON 对象含 `error`，其中的 `context` 指出调用位置，能区分哪一次调用出错。重复块还记录从 1 开始的源程序迭代号。逆执行时可看到迭代号递减。调用极深时显示最外面 32 层，另报隐藏层数，原语定义行仍单独保留。[错误轨迹](evidence/call-site-error.jsonl) · [完整 Fibonacci 往返轨迹](evidence/fibonacci-trace.jsonl)

## 立项、参照与验证

本项目属于编程语言教学工具，批次 `20261201-5abd1a`，槽位 P15，负责人 `/root/p15`。价值来自可独立复算的小实验。下列教学材料展示了实际练习场景，没有进行用户访谈或用户收益测量。关键难点是把嵌套组合逆序降为可重跑的代码，并让失败能回到具体调用处。最初的不确定性是两个格子都参与更新时，反向是否需要保留轨迹。V0 用有限状态枚举验证了最小实例。

| 2026-12-01 实际查阅的材料 | 对本项目产生的具体影响与边界 |
|---|---|
| [T. Yokoyama, Reversible Computation and Reversible Programming Languages, §2](https://people.cs.rutgers.edu/~uli/cs516/spring2020/readings/ReversibleComputing-TheoreticalCompSci2010.pdf) | 阅读其 Janus 的过程逆调用和 Fibonacci 对案例。把该案例写成字节栈的迭代变换，独立导出逆源码。这里选用定长重复，覆盖范围限于有限展开程序。 |
| [Gforth Manual · Stack Manipulation](https://www.complang.tuwien.ac.at/forth/gforth/Docs-html/Stack-Manipulation-Tutorial.html) | 阅读以栈操作前后值作解释和练习的章节。沿用从左至右读栈的方式和 swap、rot 的排列，让每步轨迹可以在纸面上重算。 |
| [Factor Handbook · Stack effect checking](https://docs.factorcode.org/content/article-inference.html) 与 [声明说明](https://docs.factorcode.org/content/article-effects.html) | 阅读编译期栈效应检查与输入输出记法。V3 用同一个程序计算正逆两个方向的高度区间；这里只分析数目，值约束交给带源位置的运行诊断。 |

源码、程序和测试在本项目独立编写，引用的论文、手册与外站内容保留各自版权。执行依赖仅有 Python 标准库。实际验证环境为 Linux、CPython 3.12.14。使用资料检索查阅参照，并通过命令行、unittest 和完成前验证流程检查交付物。

```sh
python3 evidence/probe.py
python3 -m unittest discover -s tests -v
```

验收覆盖全部 65536 个八位字对的八步 Fibonacci 结果及其逆、临时字守卫、两种方向的嵌套调用定位、独立进程打开导出的源码和 20560 个高度检查。项目测试使用矩阵幂公式对照正向结果，用独立的栈格模拟对照静态检查。上述枚举针对指定程序。语言整体的可逆性来自各原语的部分双射及其组合。[迭代记录](ITERATIONS.md) · [测试原始输出](evidence/v3-tests.txt) · [独立评审](../_lab/batches/20261201-5abd1a/reviews/p15-product.md)
