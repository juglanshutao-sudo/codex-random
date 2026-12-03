# 展开账本 · Unwind Ledger

音轨程序在正常路径上关闭了句柄，第二次读取触发 IO 时还能关闭吗？展开账本把同一份教学字节码交给两个独立实现：一个沿控制流传播栈类型和资源所有权，另一个按给定的异常和分支选择执行，每次获取都分配可追踪的编号。适合编译原理课堂检查异常处理表的半开区间、演示移动语义和解释验证器的保守判定。

## 从静态诊断生成重放输入

```sh
python3 ledger.py witness examples/retry-leak.asm
python3 demo/witnesses.py
python3 tests/loop_experiment.py > /tmp/ledger-loop.jsonl
```

retry-leak.asm 的第一次读取失败会进入重试处理器，第二次读取也失败才会泄漏。witness 输出可直接传给子进程的 replay 参数数组。此例推导出 `--fail-at 'read#1:IO' --fail-at 'read#2:IO'`。解释器确认两次注入都命中，最后一个入口帧仍持有 track，退出时编号 1 的释放次数为 0。[重放输出](evidence/v3/witness-tour.txt)

对汇合冲突，工具分别验证两条路径实际抵达同一 pc 的栈和持有槽。路径可能抵达后正常结束，报告故将前驱帧角色与运行终态分列。对于 conservative.asm，常量 1 计算出真，而第二条静态路径需要假；工具将这一条标为 infeasible-path，并列出发生冲突的源行、所需值与计算值。[分支诊断](evidence/v3/conflict-witness.json)

输入推导沿给定前驱链恢复每处 coin 的序号、read/call 的动态尝试次数和异常种类。UL1 的布尔值不能复制，整数常量与读取序号均可直接求值。随后独立解释器逐步比较 pc、实际进入边和终点类型/所有权。只有复现这些条件、命中所有注入且（对具体故障）重现原故障时才会报告 replayed。预算不足为 budget-unobserved；其他未能独立确认的候选为 unconfirmed。未遍历其他可能到达同一 pc 的历史路径。witness 的退出码沿用 verify；返回 1 表示静态验证拒绝，见证的具体分类在 JSON 中。

## 第一次实验

需要 Python 3.9 或更高版本，仅使用标准库。从本目录运行。

```sh
python3 ledger.py verify examples/leak.asm
python3 ledger.py run examples/leak.asm --fail-at 'read#2'
python3 ledger.py assemble examples/track.asm > /tmp/track.ulb
python3 ledger.py verify /tmp/track.ulb
python3 ledger.py run /tmp/track.ulb --fail-at 'read#2'
python3 demo/replay.py
```

前两条故意以状态 1 退出。在 leak.asm 里，第二次 read 恰好在受保护区间结尾，诊断为 exception-leak。具体运行在 pc 4 退出，槽 track 仍持有编号 1，释放次数为 0。在修好的 track.asm 中，pc 6 的异常进入 pc 10，pc 11 释放编号 1。正常执行会把同一个句柄移交给外层 archive 再关闭。演示脚本还会打印冲突前驱、内层处理器重新抛错，以及两次循环回边。完整输出见 [tour.txt](evidence/tour.txt)。

## 指令和所有权

每行放一条指令、声明或单独的标号，如 `retry:`。分号开始注释。标识符使用 ASCII 字母、数字、下划线，首字符不能是数字。可阅读的 UL1 字节码用 JSON 编码，列出每条指令的操作码、已解析的目标 pc、原始行号和异常表。两个入口采用相同结构校验。

| 汇编 | 正常效果 | 失败语义 |
|---|---|---|
| slot s · scope n · end n | 声明唯一命名的槽和词法作用域。声明不分配资源 | 不能进入另一作用域内部，不能把活句柄留在已退出的槽里 |
| open s · close s | 空槽接收一个新句柄；关闭占用槽并清空 | 占用槽被覆盖或读取空槽均拒绝 |
| move s d | 转移到空槽 d；清空 s | 禁止别名和自移动 |
| read s | 借用句柄，压入从 1 开始的读取序号 | IO，在栈和局部槽提交前抛出 |
| .extern f borrow/consume [E ...] · call f s | 借用保留 s；消费释放 s。两类调用均不压栈 | 每个列出的 E 都是可能的输入；失败时原持有者保留 s |
| push n · nonzero · coin · drop | 整数常量、整数转布尔、读取布尔输入、弹出一项 | 下溢和错误类型拒绝 |
| branch L · jump L | branch 弹出布尔值，真时跳转，假时顺序执行 | 每个汇合处要求栈类型序列、占用槽集合相同 |
| .catch A B E H · throw E | A 至 B（不含 B）中最内层匹配 E 的范围接管，入口栈只含一个 error | 区间可以嵌套；部分交叉范围及重复处理项拒绝 |
| .throws E ... · ret | 异常可按函数签名逃逸；正常 void 返回要求空栈 | 两种出口都要求所有局部资源已释放 |

`--choices 110` 指定前三次 coin 的结果，剩余结果为 0。`--fail-at 'archive#1:Full'` 指定某个命名调用的第几次尝试以及异常名，可以重复指定不同调用次数。不选异常名时使用签名列出的第一种。读取产生模拟整数数据，外部函数按声明模拟，主程序为单个函数体。

## 如何读验证和回放

工作队列在入口记录空帧。每个可达 pc 至多首次入队一次；若再次到达的帧相同，停止沿该边传播；若不同，返回两个独立的前驱路径。每条可能抛错的指令在修改所有权前生成异常边。异常处理器清除原标量栈并接收 error。成功报告给出逐指令入口帧、带边种类的控制流和不可达 pc。失败报告包含源行、操作码、进入状态和入口路径。程序可含循环，因此验证性质是每次实际退出必须平衡，未保证程序终止。

`verify examples/join.asm` 的 first_path 和 second_path 在 pc 7 汇合，一个持有 bus，另一个持有 track。分别用 `run examples/join.asm --choices 1` 和 `--choices 0` 重放。静态路径仅代表可能控制流。`examples/conservative.asm` 总会选择真分支并正确返回，但验证器不传播常量，仍会拒绝。解释器可以直接运行被拒绝的字节码来研究这一差别。命令状态码为 0（验证通过、正常返回或已声明的异常逃逸）、1（拒绝或具体故障）、2（输入错误）、3（超过具体执行步数）。`--steps N` 设置正数预算，预算耗尽仅表示本次观察停止。

## 验收与有限实验

```sh
python3 stages/v0.py
python3 -m unittest discover -s tests -v
python3 tests/experiment.py > /tmp/ledger-trials.jsonl
```

V0 仅分析正常执行，接受 open/read/read/close；独立执行在任意一次 read 失败时都留下编号 1。V1 的有限实验交叉枚举借用/消费模式、四种分支资源转移、三种正常收尾和三种异常收尾，共 72 个程序。对每个程序枚举两个 coin 输入和三种调用结果，共 432 次。具体真值要求程序返回、无活槽、每个分配编号的释放次数恰为 1。6 个程序通过静态验证；本样本内通过而出现错误的程序为 0。306 次具体运行暴露错误。以上仅涉及这个无环程序族和步数上限 50。循环、嵌套处理器、多个抛出点另由 10 个手写测试覆盖。原始记录及参数顺序见 [实验脚本](tests/experiment.py)、[逐次结果](evidence/trials.jsonl)、[汇总](evidence/summary.json)和[测试记录](evidence/tests.txt)。

## 需求与参照

- WebAssembly 规范将指令的输入、输出写成栈类型，并为无条件跳转定义栈多态。这里用逐 pc 的入口帧让学生观察 push、drop 和 branch 的类型约束；只实现明确的可达指令转移和标量类型。[WebAssembly 指令验证](https://webassembly.github.io/spec/core/valid/instructions.html)
- JVM 规范将正常转移结果与 exceptionStackFrame 区分，用异常处理器验证约束异常出口。这对应课堂里经常被正常路径遮蔽的中途抛错。项目使用精确异常名和半开区间，无继承分派和 JVM 类文件兼容层。[JVM §4.10](https://docs.oracle.com/javase/specs/jvms/se24/html/jvms-4.html#jvms-4.10)
- Move 验证器文档把资源与引用安全列为单独检查，并描述在可信函数签名下逐函数验证。这里用可见的 borrow/consume 签名展示调用提交点与唯一所有者，语言范围限定为不可复制的本地句柄，不包含泛型、全局存储或借用图。[Move Bytecode Verifier](https://github.com/move-language/move/blob/main/language/move-bytecode-verifier/README.md)

源码、原创教学样例与实验数据采用 MIT 许可证。实现和复验工具为 Python 标准库 argparse、json、collections、unittest 和 subprocess。没有音频、二进制第三方样本或联网运行依赖。

## 故障注入是否真的发生

查看 run 报告的 selectors。每项列出 name、attempt、requested 与 observed_attempts。hit 另附实际 exception、pc、line。若程序已结束而未走到请求次数，记为 not-reached；若执行因预算暂停，记为 budget-unobserved。多次请求分别报告。用下列命令复现评审的四个边界；对应 JSON 和修改前的第三次读取报告在 [V2 记录](evidence/v2/)。

```sh
python3 ledger.py run examples/track.asm --fail-at 'read#2'
python3 ledger.py run examples/track.asm --fail-at 'read#3'
python3 ledger.py run examples/track.asm --fail-at 'read#2' --fail-at 'read#3'
python3 ledger.py run examples/track.asm --fail-at 'read#2' --steps 5
```

## 循环与组合故障实测

mix-loop.asm 在每轮正常读取和受保护的 IO 出口都进入同一决策点。固定循环 1 至 5 次，对每种长度穷举所有读取失败子集。62 条调度中有 42 条包含至少两次失败，共发生 258 次读取。每条都在指定次数处实际抛错并恰好释放编号 1。该结果只覆盖本例、列出的次数与输入域。22 个单元测试还检查重新打开 JSON 字节码文件并重放、循环回边帧冲突、预算边界以及静态条件矛盾。[调度原始数据](evidence/v3/loop-trials.jsonl) · [测试记录](evidence/v3/tests.txt)
