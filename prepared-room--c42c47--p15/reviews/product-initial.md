# P15 产品初审

独立评审 /root/systems_review。版本 `436f466955086c696c1df490e78ede2cfdb46479`，Linux x86_64，CPython 3.12.14。按提交树和 blob 哈希核对临时副本，命令从作品副本运行。未修改作品。

## 运行证据

- 读 model.py 的预备、接收、落盘、崩溃及恢复切点，检查 check.py 的状态键、禁用事件、搜索动作及独立日志观察器。`python -B -m unittest -v` 返回 11/11 OK；`python -B check.py` 的 JSON 与 evidence/bounded.json 逐字节相同：6,980 状态、25,746 条已执行边、5,607 次拒绝、最远 19、深度 32 上有 0 状态。`--mutant` 在第 2,698 条边找到“协调者落盘 COMMIT 前未收齐 YES”，最短 6 步，B 的日志仍为空。
- `python -B room.py witness --json` 与 evidence/witness.json 逐字节相同。A 经 PREPARED、发 YES、超时、发 QUERY 后的整份本地观测一致；协调者决定恢复为 COMMIT 或 ABORT 后 A 都收敛。重复提交包没有形成额外的持久记录。`room.py replay evidence/partial.trace.json` 最终 C 为 BEGIN→COMMIT，A/B 均为 PREPARED→COMMIT，队列空。
- 有界搜索的安全结论成立于两参与者、最多一次崩溃、受限重复包、无 QUERY 的动作集。第 19 步没有新的最短状态后搜索闭合；其中“收敛状态计数”不证明每个起始状态都会自行终止。MPI、真实 SQL/WAL、Paxos 机制均未作为本次运行的验证依据。

## 可重现的交互与语义问题

1. **已执行的追加与实际磁盘不符。** 取 `tx=T, participants=[A,B]`，事件依次为 `timeout C / tell A / deliver C A ABORT / timeout A / mark BEFORE / apply A / mark AFTER`。公开的 `room.py run` 返回 0。两个截面 A.log 均为 `["ABORT"]`，A.pending 从 ABORT 到空，但第六步及 history 都说 `A · 追加 ABORT`。这会教错何时实际持久化。V2 应给到达但未应用的决定规定 timeout 行为，并将“实际追加”与“幂等吸收”准确对应；原轨迹每条 append 断言应和相邻磁盘差分一致，包含重启/重复施加的边界。
2. **单步接受重复标记，使这次分叉永久不能导出。** 进入 `room.py step examples/partial.json`，输入 `do mark Z` 两次，再输入 `save fresh.trace`。两个标记均显示“观察点 Z”，步号已到 02，save 才报“本步未执行 · 观察点重复”，文件不存在。单步和批处理应共用重复检查，非法插入须在接受之前失败；修复后可在同次会话继续、保存、关闭、复开。
3. **回放认同类型已经变化的文件。** 将一份真实导出的 JSON 第一项 `steps[0].step` 从数字 1 改成 JSON 布尔 true，`room.py replay wrong.trace` 返回 0 并打印“回放吻合”。Python 容器相等将二者视为相等。建议对回放采用能区分 JSON 类型的校验，并检查场景首层版本也必须是整数；测试数值相等但类型不同，以及不影响语义的对象键排序。

V3 建议将 Gray–Lamport 的阻塞结论与给定恢复前提下的可达终局分开量化。对上述有界状态图给出永久不恢复时的 PREPARED 等待实例，以及允许恢复和重试后能否达到一致终局的覆盖/反例。保留 Bernstein 的易失/持久划分、PostgreSQL 的 prepared/finish 对照和实际数据库未执行的边界。

结论为初审，等待修订复测。
