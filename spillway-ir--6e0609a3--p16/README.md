# Spillway IR · 看清一次寄存器溢出

给编译器课程和后端实现者的直线 SSA 实验台。输入一个带类型的整数块和机器的总寄存器数 K，得到每个值的活跃区间、寄存器或栈槽位置、实际装载/回写指令，以及源程序和机器执行的结果。全部命令在本目录运行，使用 Python 3.9 或更新版本，只需标准库。

## 先跑一段有压力的代码

```sh
python3 -B spillway.py demo examples/pressure.ssa -k 3 --args 101 -41 23 --timeline --trace
```

在输出中找到 `%diff:i8 = sub %a, %b`。两条 LD 分别将 s0、s1 装入 r1、r2，SUB 先读两个输入，再复用 r1 写入差。r0 中的 46 一直保留到后续乘法。两个解释器最后均返回 54。这个块使用 3 个栈槽，执行 6 次载入和 4 次回写。对照试验可把预算改为 6，让四个长期位置全部使用寄存器。[输入块](examples/pressure.ssa) · [完整执行记录](evidence/pressure-trace.txt)

| 要做的事 | 命令 |
| --- | --- |
| 对照下一次使用驱动的重载复用 | `python3 -B spillway.py demo examples/pressure.ssa -k 3 --args 101 -41 23 --reuse-reloads --trace` |
| 跑通无溢出示例 | `python3 -B spillway.py demo examples/clear.ssa -k 4 --args -9 --trace` |
| 导出机器码、源块及位置表 | `python3 -B spillway.py compile examples/pressure.ssa -k 3 -o /tmp/spillway-demo.json` |
| 从保存文件读回并换输入 | `python3 -B spillway.py run /tmp/spillway-demo.json --args -6 12 4 --timeline` |
| 直接回放随仓示例 | `python3 -B spillway.py run examples/pressure.json --args 101 -41 23 --trace` |
| 观察类型错误与未定义读取 | `python3 -B spillway.py demo examples/bad-type.ssa` 或 `python3 -B spillway.py demo examples/use-before-def.ssa` |
| 回归和随机验证 | `python3 -B -m unittest -v`，接着运行 `python3 -B fuzz.py --seed 162026 --count 250` |

读取失败、类型错误、预算非法、导出损坏或解释结果不同都会返回退出码 2。把结果保存到已有路径会原子替换该文件，编译失败保留已有内容。参数个数必须与 arg 指令数相等。可用 `--help` 查各子命令。

## 怎样读分配结果

寄存器预算 K 包括两个用于溢出操作数的临时寄存器。SSA 的第 i 条指令先在 2i 读输入，再在 2i+1 写结果。活跃区间 [start,end) 在 end 时释放。例如压力块中 %a 的 s0 在时点 13 可供 %mask 重用，但 %mask 的异或仍会先读到旧 %a。K=2…32 可选，位宽 i8/i16/i32/i64，算术按位宽回绕。输出的 peak 是机器指令执行期间同时需用的物理寄存器峰值。[完整源语言、机器 ISA 与校验约定](docs/ISA.md)

## 证据与边界

- [V0 反例](docs/V0.md) 使用同一临时寄存器重载两个减法输入时，512 组中 448 组错误。
- [V1 复现记录](evidence/V1.md) 包含固定样例、损坏目标、文件读回和随机样本的运行结果。
- [技术资料与逐项差距](docs/references.md) 涵盖原始线性扫描动机、HotSpot 区间拆分和 regalloc2 检查器。
- [分配器](alloc.py)、[源解释器](ir.py)、[独立寄存器机器](machine.py)、[符号检查器](verify.py) 可分别阅读。本版覆盖单块、无分支的整数 SSA，全区间位置固定，未模拟真实 CPU 延迟或跨块调用约定。

[V1 独立评审](evidence/review/V1.md) · [V2 修复与反例复现](evidence/V2.md)

[V3 重载复用与四档预算的实测比较](evidence/V3.md) 覆盖 1000 对镜像和 6000 次执行。运行 `python3 -B compare_policies.py` 即可重做比较。

[独立初审、修正及冻结版本复验](docs/reviews/README.md)
