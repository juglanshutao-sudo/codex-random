# 逆页机 · Reverse Leaf

Go 实现的交互式栈机。逐条执行程序，回退刚才执行的指令，然后给历史上的输入换一个值。原来走过的未来可单独导出并重新播放。

## 使用

需要 Go 1.23 或更新版本。没有第三方依赖。

```sh
go build -o reverse-leaf .
./reverse-leaf program examples/fork.json
```

输入 `step 9` 后连续输入五次 `step`，输出为 12。回退六次并输入 `step 0`，新支路跳过加法。用 `branches` 查看已封存支路，用 `branch 1 old.json` 导出旧支路。用 `save current.json` 保存当前游标、仍可重播的未来和全部封存分支。

```sh
./reverse-leaf log old.json
go test -v ./...
go vet ./...
```

`step` 在历史中会重用原输入，`step INTEGER` 在输入值有差异时创建分支。用 `state` 看 PC、栈、程序输出和历史游标。支持整数压入、读入、复制、加减、出栈输出、跳转、零值条件跳转和停止。所有跳转使用零基索引，条件跳转弹出条件。没有系统调用。栈下溢、溢出和缺少输入不改变状态。文本输出是内存里的数据，可以逆转。

## 机制与范围

每条历史记录保存旧 PC、旧栈及输出长度，以及最多两个被丢弃的整数。在回退时恢复丢弃值，重播时通过 SHA-256 检查状态与记录一致。新建会话使用 V2 日志，栈与输出维护各自的前缀摘要。常数个栈元素变化时只重算相应的尾段。旧版日志保留原有整态摘要算法，可正常重开。日志包含程序、历史输入、状态摘要和自含分支前缀。校验用于完整性检查，任何持有日志的人都可重新构造另一段有效历史。最多 4096 条程序指令、4096 个当前历史步骤及 16 个封存分支。命令行保存避免覆盖已有文件。命令一行一个，错误会输出到当前会话并继续接受输入。

实读参照：

- GDB 的记录区间支持前后执行，日志外的历史不能凭空恢复。逆页机将此交互应用到可受控的字节码语义。[GDB manual](https://sourceware.org/gdb/current/onlinedocs/gdb.html/Process-Record-and-Replay.html)
- rr 的确定性重放覆盖进程级活动。逆页机限定外源输入为显式整数，避开进程调度与实际 I/O 的确定性问题。[rr](https://rr-project.org/)
- Crafting Interpreters 以指令指针和栈驱动 VM，逆页机为同类抽象增加逆向操作和留存分支。[A Virtual Machine](https://craftinginterpreters.com/a-virtual-machine.html)

## 验证

V0 用固定种子生成 80 个算术程序，每个 81 条指令。检查独立计算的输出、每步逆转和向前回放。V1 实际构建 CLI，运行包含条件跳转的示例与输入分支。证据在 [evidence](evidence/)，V2 对缺失或空游标拒绝导入，并保留旧版合法日志的兼容性。V3 用固定增长栈基准实测前缀摘要。[设计与证据](DESIGN.md) 记录了边界及性能。V2/V3 等待独立复验。
