# 寄存器着色工作台 · Live Range

学习循环与分支合流的寄存器分配时，常见的疑问是“两个变量在哪里同时需要？”和“减少一个寄存器，到底增加了哪些访存？”。输入一段小型控制流 IR 和寄存器数 K，可以逐行查活跃集、找到每条干涉边的源码见证、查看真正插入的 load/store，并在同一输入上比较分配前后的执行结果。

## 运行

Python 3.10+ 标准库，无需安装包。以下命令在项目目录执行。

```sh
python -B workbench.py analyze examples/loop.ir -k 2
python -B workbench.py analyze examples/loop.ir -k 6
python -B workbench.py run examples/loop.ir -k 2 --args 11
python -B workbench.py analyze examples/loop.ir -k 2 --format json > /tmp/loop-allocation.json
python -B workbench.py verify examples/loop.ir -k 2 /tmp/loop-allocation.json
python -B -m unittest -v
```

四个子命令均支持用 `-` 从标准输入读取 IR。分析结果写到标准输出，输入错误、证书校验失败、执行缺少实参或超出步数预算都返回 2 并写标准错误。可用 `run --max-steps N` 修改默认的 10,000 条源指令预算。

## 跟踪一次合流

`examples/loop.ir` 累加小于参数 n 的正奇数。循环头的入口活跃集为 `{i,n,one,parity,sum}`。比较指令还产生分支条件 `more`，此时六个值同时活跃。虽然 exit 只关心 sum，循环回边把另外四个值带回 head；计算第三次扫描时才确认稳定。

在 `choose` 中，读取 `parity` 决定走哪个分支。两个分支都重新定义它，因而它从该分支指令的出口集合消失，然后在各分支写入新值后重新活跃。`odd` 改写 sum，`even` 保留旧 sum，两者都从 `step` 进入下一轮。想单独观察合流，可运行 `examples/join.ir`，实参 0 返回 7，实参 1 返回 21。

| K（可跨指令保存值的寄存器数） | 1 | 2 | 3 | 6 |
|---|---:|---:|---:|---:|
| 循环示例分配的栈槽数 | 5 | 4 | 3 | 0 |

K=2、n=11 时源程序与目标程序均执行 91 条源指令并返回 25。目标程序在这条路径实际执行 63 次载入与 26 次存储。文本报告同时记录定义后即可复用的寄存器与每条指令所用的临时位置。[完整文本推演](evidence/loop-k2.txt) · [机器可读证书](evidence/loop-k2.json) · [双执行记录](evidence/run.json)

## 用运行轨迹比较溢出成本

`compare` 在同一控制流上扫描预算，同时显示图度数策略（degree）与使用一次示例执行记录指导选择的策略（profile）。用下面两条命令，让训练输入运行不同次数的循环，再用同一测试输入比较两种分配。

```sh
python -B workbench.py compare examples/loop.ir -k 1 2 3 4 5 6 --profile-args 7 --args 17
python -B workbench.py compare examples/loop.ir -k 2 --profile-args 0 --args 17
```

| K=2，测试 n=17 | 栈槽 | 代码中的 load/store 条数 | 执行的 load/store 次数 | 总访存 |
|---|---:|---|---|---:|
| degree | 4 | 6 / 5 | 96 / 38 | 134 |
| profile，训练 n=7 | 4 | 5 / 7 | 61 / 29 | 90 |
| profile，训练 n=0 | 4 | 6 / 7 | 95 / 55 | 150 |

训练时按源指令记录访问次数。每执行一次指令，每个不同的输入名字若被溢出就需要一次载入，每个写入名字若被溢出就需要一次存储。度数均不小于 K 时，profile 选择“训练访存次数 / 当前度数”最低的名字作为潜在溢出对象；其余移除与回填过程与 degree 相同。记录同一个输入的训练与测试时，各溢出名字的训练成本之和即为实测访存总数。输出还保留每个名字的训练成本与两种策略最终溢出的名字。

n=7 的训练样本访问了循环体，n=0 跳过循环体。后者在测试路径上比基线多做 16 次访存。两种策略下的峰值始终为 6，测试输入都返回 64，执行 136 条源指令。每个预算与策略的分配均通过符号验证，并将执行结果及步数与同一输入的源解释器核对。图着色并未求出成本全局最优解，访问次数也不等价于硬件耗时。省略 `--profile-args` 将使用同一训练和测试输入。`--format json` 导出全部预算行。[六档预算输出](evidence/sweep.txt) · [JSON 结果](evidence/sweep.json) · [训练路径失配反例](evidence/mismatched-profile.txt)

## IR 语法与机器模型

一行一条指令，`#` 后是注释。标签与变量各有命名空间，可用 ASCII 字母、数字、下划线，首字符为字母或下划线。文件首块是入口。每个基本块有唯一标签、显式终结指令，所有块在 CFG 上都须从入口可达。分支的第一个目标对应非零，第二个对应零。

```text
label:
  x = const -4
  y = arg 0
  z = copy x
  w = add y z       # 其余二元指令为 sub、mul、lt、eq
  br w yes no       # 或 jmp label 或 ret variable
```

变量允许重复赋值；每个使用必须在所有入路径上有定义。整数计算使用 Python 整数，比较结果为 0 或 1。`arg` 的编号从 0 开始。程序按 CFG 的全部潜在分支保守分析，包含无限循环和无返回路径；输入实参只用于执行。

`r0…r(K−1)` 是全程可用的持久寄存器；每个溢出变量有独享栈槽 `sN`。另有两个供单条指令内部使用的固定暂存寄存器 `t0,t1`，不计入 K，跨指令不能传值。对二元操作先读取两个输入，再写结果，因此溢出目标可复用 t0。一条源指令可展开为两次 load、计算、一次 store。程序的 load/store 统计是该抽象机器的访问次数。该模型未处理真实 ISA 的寄存器类别、调用约定或内存寻址成本。

## 分析、着色与校验

1. 分块汇总第一次定义前的 USE 以及全部 DEF。以空集开始逆序扫描，直到没有块改变。OUT[B] 是后继入口的并集，IN[B] = USE[B] ∪ (OUT[B] − DEF[B])。逆序扫描块内指令得到每个程序点的集合。
2. 同一程序点同时存活的不同名字两两干涉。写指令也与其他活跃出口值干涉，否则死写可能覆盖仍需保留的寄存器。因而 `peak_live` 衡量同时活跃的名字数，保留全部死写时，峰值小于等于 K 仍可能需要栈槽。
3. 在干涉图上优先移除度小于 K 的节点。无此节点时优先移除当前度最大的节点，报告里用星号表示。按栈的逆序尝试着色，找不到颜色才实际分配栈槽。度数相同按变量名确定顺序。该启发式产生可行结果，全局最小溢出数与最低访存次数不在保证范围内。
4. `verifier.py` 从每次使用向前驱反向追踪，跨越所有尚未重定义该值的指令，独立重建活跃集。它检查程序点、峰值、边与见证、位置覆盖和寄存器预算，并符号执行每组目标指令，检查位置读写、跳转目的和活跃值保存。此验证器共享 IR 解析器，独立于着色器和展开器。简化次序与扫描顺序属于算法解释元数据。

## 验证证据与来源

P01 审查发现 JSON 布尔量可通过 Python 的整数相等判断。V2 对寄存器预算、栈槽数、峰值、指令行号与干涉见证行号要求整数类型，整数值的浮点数字也会被拒绝。V3 新增轨迹成本策略及预算对照，作者复验 12 组测试，覆盖证书类型、训练路径失配、预算扫描和动态成本恒等式。[评审原始反例](reviews/p01.md) · [V3 验证记录](evidence/tests-v3.txt)

V0 在带回边和汇合的循环上验证核心不动点与 K 值扫描。V1 作者在 CPython 3.12.14、Linux 上验证完整工作流，运行 9 项测试，包括 60 个确定种子生成程序的三种预算、两个分支方向、死写覆盖、环路步数限制、无定义入路径以及 9 种篡改证书。[V0 输出](evidence/v0.txt) · [测试记录](evidence/tests.txt) · [证书复核输出](evidence/verify.txt)

- Cornell CS 4120 的 Live Variable Analysis 给出程序点语义和向后传播方程。本实现将其用于可重复定义的基本块 IR，分支可行性与别名分析超出范围。[课程原文](https://www.cs.cornell.edu/courses/cs4120/2022sp/notes/livevar/)
- Cornell CS 4120 的 Register Allocation 介绍干涉图、低度节点与乐观着色，并给出重新加载的溢出代码。这里提供确定性选择、显式溢出和可追溯的边；高级合并与重新分配新临时量尚未实现。[课程原文](https://www.cs.cornell.edu/courses/cs4120/2022sp/notes/regalloc/)
- LLVM 的代码生成器文档说明从虚拟寄存器分配到具体位置、插入溢出以及后续的栈帧生成。这里可运行抽象指令序列，目标 ISA 的序言、尾声、寄存器别名和活跃区间分割均在模型以外。[LLVM Code Generator](https://llvm.org/docs/CodeGenerator.html#register-allocation)
- regalloc2 的 checker 追踪寄存器及栈槽中的符号值，检验插入的移动和重载。这里依靠全程固定的位置映射逐条符号检查，无需处理其并行移动、块参数或固定物理寄存器约束。[regalloc2 checker](https://docs.rs/regalloc2/latest/regalloc2/checker/index.html)

实现、IR 示例、测试和导出记录均为本项目原创。Python 运行环境采用 PSF License。项目未嵌入第三方源码、图像或二进制，未指定独立项目许可证。

[独立评审与最终复验](reviews/README.md)
