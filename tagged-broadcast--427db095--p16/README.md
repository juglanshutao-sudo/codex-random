# 等候写回

同一寄存器有两个在途写者。第 2 条加法究竟会拿到哪一个值？运行这个 16 寄存器的整数乱序机，可以从发射拍追踪两个源操作数的生产者，直到相应值广播。每次运行同时调用独立顺序解释器，逐指令核对广播值，再检查全部寄存器的终值。

## 从四条指令开始

需要 Python 3.10+，实测 CPython 3.12.14，仅标准库。在本目录执行：

```sh
python3 -B replay.py examples/same-register.asm
python3 -B replay.py examples/same-register.asm --cycle 3
python3 -B replay.py examples/same-register.asm --cycle 8
python3 -B replay.py examples/same-register.asm --mul 2
```

第 3 拍末，寄存器所有者表 `owners.R1` 已是 I3，I2 的保留站仍存着 `["I1",4]`。第 5 拍 I3 把 9 写入 R1 并唤醒 I4。第 8 拍 I1 广播 6，表中 `skip R1 [I2.A]` 表示寄存器跳过写入，I2 接收第一个源操作数。最终 R1=9、R6=10、R7=7。把乘法缩至两拍，I1 第 4 拍广播，仍会跳过 R1，程序从 10 拍缩为 7 拍。[默认轨迹](evidence/same-register.txt) · [短乘法轨迹](evidence/short-multiply.txt) · [完整逐拍状态](evidence/same-register.json)

## 制造双完成

```sh
python3 -B replay.py examples/bus-duel.asm --mul 2
python3 -B replay.py examples/bus-duel.asm --mul 2 --buses 2
```

| 同一程序 | 第 3 拍完成 | 第 4 拍可仲裁 | 第 4 拍实际广播 | 最后一拍 |
|---|---|---|---|---:|
| 一条总线 | I1、I2 | I1、I2 | I1=6 | 5 |
| 两条总线 | I1、I2 | I1、I2 | I1=6，I2=5 | 4 |

少的一拍来自 I2 免去一次写回等待。这个例子没有下游长链掩盖等待。[单总线实测](evidence/one-bus.txt) · [双总线实测](evidence/two-bus.txt)

## 编写程序与读表

每行一条 `ADD dst, a, b`、`SUB dst, a, b` 或 `MUL dst, a, b`；支持大小写、空行和 `#` 行尾注释。R0 至 R15 初始为零，全部可写。程序前可用 `.init R2 -3` 指定有符号 32 位整数，每个寄存器至多声明一次。运算按 32 位补码回绕。空程序耗时零拍。没有存储器、分支、异常或提交队列。

默认 ADD/SUB 共用一台延迟 1 的非流水加法器，MUL 独占一台延迟 6 的非流水乘法器；每台各有 3 个保留站。用 `--add`、`--mul`、`--stations`、`--buses` 设置正整数。增加总线仅改变每拍的广播通道数。一拍最多顺序发射一条指令，站满时队首停顿。

1. 以拍初快照选出各空闲功能单元最老的、两个源均就绪的站。拍初已完成的站按指令序号竞争总线。
2. 胜者广播，等候该标签的所有源接收值，目的寄存器仅在当前所有者匹配时接收值。释放胜者保留站。
3. 入选的执行者开始本拍运算。运行中的每台单元扣一拍，剩余为零则完成。完成即释放单元，但结果占原保留站直至广播。刚完成的结果下一拍才能广播；刚被唤醒的指令下一拍才可开始。
4. 查看可用站，读两个源的值或标签，再用新标签重命名目的寄存器。新指令可见本拍广播和释放的站。永久指令号 I1、I2 等担任生产者标签，便于追踪。

普通输出显示 issue（发射或停顿）、start（占用单元）、finish（计算完成）、eligible（拍初候选）、bus（广播及接收者）。`--cycle N` 显示事件和拍末快照。`owners` 只显示有在途最新写者的寄存器；`regs` 是寄存器文件保留的值。站内字符串代表仍等候的标签，整数是已捕获的值。用 `--json` 导出所有周期和每条指令的四个时间戳。采集全部快照的内存随执行长度增长，适用于短教学片段。

## 复验与迭代

```sh
python3 -B evidence/v0.py
python3 -B test_replay.py
python3 -B replay.py examples/same-register.asm --json > /tmp/p16-replay.json
cmp /tmp/p16-replay.json evidence/same-register.json
```

V0 单独注入乱序返回，测试有无标签守卫时的寄存器值。V1 加入实际调度、站满阻塞、两种非流水单元、参数化仲裁和独立顺序基线。七项测试含 160 组固定种子随机程序及配置，覆盖 WAR、RAW、WAW、双源同标签、溢出、非法输入、周期查询边界与每拍仲裁。V1 的待核项是独立评审复跑，包括手工例子之外的相关路径。[事前假设](EXPERIMENT.md) · [V0 原始输出](evidence/v0.txt) · [V1 测试](evidence/tests.txt) · [参照与许可](SOURCES.md)
