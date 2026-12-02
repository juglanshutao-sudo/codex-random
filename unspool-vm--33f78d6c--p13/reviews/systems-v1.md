# P13 Unspool VM · V1 独立工作流审查

审查人 `/root/systems_review`，未参与实现。以 `git archive 2e0f3776f09b1813c6c319fc9e847a8ca15db5f7` 导出。Linux、Python 3.12.14。审阅汇编、字节码、局部日志的生成与正反应用、控制台事件与源码解释器对照试验。目标是在同一次教学调试中看到变量、控制流与输出在每一步的值。GDB reverse-stepi 记录跳转前位置，CPython dis 将操作与原位置关联，pdb 支持现场检查；本项目的特殊能力是保留教学 VM 自有的可逆 I/O。 [GDB](https://sourceware.org/gdb/current/onlinedocs/gdb.html/Reverse-Execution.html) · [dis](https://docs.python.org/3.12/library/dis.html) · [pdb](https://docs.python.org/3.12/library/pdb.html)

5 组原始单测通过。倒数脚本九行 JSON 与交付实录逐字节相同；20 与 -7 的寄存器例输出 13。除零退出 2，停在 PC 2，栈仍是 [18, 0]。独立组装 65,536 条指令，从第一条跳到最后一条 HALT，运行、撤销两步、重放时 PC 分别为 65536、0、65536。第 65,537 条被拒绝并报告正确源行。

**S13-1　中途 HALT 后预告了其他分支。** 自编双分支源程序，输入 1 进入第一条分支，该分支 EMIT 并 HALT；随后源文件仍有另一分支。命令 `run`、`state` 和重放 HALT 的事件都同时报 `halted=true` 并预告另一分支的 `PUSH 0`。撤销后正确预告 HALT。关闭条件是数值 PC 保留而停止状态没有可执行的 next，四种操作均覆盖回归。

**S13-2　长历史中难以找到被覆盖的变量。** 输入 700 的倒数执行 6,305 步、产生 700 笔输出。现有后退只接受计数，调查某个变量的上一次写入或上一次输出时必须展开历史并手算步距。细化可让用户按内存名、输入或输出寻找已执行前缀，落在该事件前，重放后回到原状态；找不到时不改现场。超长会话的总日志仍随成功步骤增长。

复验命令为 `python -B /tmp/33f-reviews/systems/probe13.py`。交付例通过 `python -B -m unittest -v` 及 README 中原始 CLI 实际执行。
