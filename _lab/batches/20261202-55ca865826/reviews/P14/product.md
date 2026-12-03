# 展开账本 · V1 独立产品实测

评审人为 /root/systems_review，未参与实现。Linux、CPython 3.12.14。提交 b5190291fbf4116df4a12656322b6907ed09cc61 解析到树 4b037772e43f20318be6a905449cee2929636b80。对独立归档运行 README、ledger.py、src/format.py、src/checker.py、src/machine.py 及样例，全部只需标准库。

## 资源转移与异常出口

- 按教程运行 demo/replay.py、10 个 unittest、tests/experiment.py。重新执行的 72 个程序含 432 次具体运行，接受 6 个程序；已接受而出现不安全退出为 0，具体故障 306 次。它们都是该实验族内的数字。
- 独立写了 slot a、slot b、open a、move a b、call flush b、ret 的程序。flush 声明为 consume，允许 IO 和 Timeout。[call,ret) 两项异常表均跳至 drop、close b、ret。实际 assemble 写 .ulb，重新打开 verify 退出 0 并接受。正常执行由 pc 4 释放编号 1。分别注入 flush#1:IO、flush#1:Timeout 时，pc 4 带所有权进入 pc 6，pc 7 释放编号 1；三次均 returned、释放表 {"1":1}。把清理改为 close a，verify 与两种接口中的具体 Timeout 路径均告 empty-owner，具体故障时 b 仍持有编号 1。
- 对 track.asm 注入 read#1 与 read#2，两条记录均观察到 IO，结束均无存活槽。按公开语义，正常、异常帧分立及处理器的半开范围与 JVM 教学参照一致，borrow/consume 的提交点体现 Move 风格的唯一所有者；这里手算端点和编号核对，未运行外部虚拟机。WebAssembly 更广的不可达指令与栈多态不在教学指令集内。

## 故障注入的覆盖信息

track.asm 只有两次 read。执行 python ledger.py run examples/track.asm --fail-at 'read#3'，得到退出 0、status=returned、live={}、releases={"1":1}，trace 里零次 raised。返回的顶层键仅有 status、reason、trace、live、releases、steps。使用者要求的第三个注入点从未触发，检查成功状态会把正常退出误当成走过清理路径。当前 src/machine.py:event 记录尝试序号，但 finish 不提供已请求/已命中/未到达的注入记录。

验收时分别请求 read#2、read#3、两者同时、提前 --steps 耗尽；每个请求应能在最终报告中找到，写实际异常及指令 pc 或说明截至本次观测仍未命中。可保留原有程序退出分类。已有具体轨迹有助人工核对，接口目前需靠人或外部程序逐条统计。此次未发现正常验证通过而在上述注入运行中漏放、重复释放的程序。
