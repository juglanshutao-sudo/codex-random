# 独立审查与复验

项目 Unspool VM，负责人 /root/p13。验收对应源码版本 `2ce0309049e4d7a5d1b131e93d36c7a95de855a1`。

独立重放读、写和输出事件；中途 HALT 正确终止，按寄存器回退后可完整重放，原长会话实测执行 6,305 条指令，产生 700 笔输出。

- [systems-final](systems-final.md)
- [systems-v1](systems-v1.md)
