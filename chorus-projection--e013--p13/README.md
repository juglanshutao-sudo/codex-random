# 合唱投影 · Chorus Projection

客户在柜台选择发货或取消，快递员只收柜台的消息。协议作者可以修改这段全局约定，让程序导出每一方真正看得见的收发动作，再拿一条具体日志逐行核对。示例中，柜台告诉快递员 `deliver` 或 `stop`。如果把选择藏起来却要求局外方主动执行两种不同动作，投影器会指出负责角色、冲突标签和协议行号。

## 运行与查看结果

目录为 `chorus-projection--e013--p13`。在该目录中用 Python 3 执行，开发和实测版本为 3.12.14。所有命令仅使用标准库。

```sh
python3 -B chorus.py project examples/dispatch.chor
python3 -B chorus.py replay examples/dispatch.chor examples/retry.trace
python3 -B chorus.py replay examples/dispatch.chor examples/cancel.trace
python3 -B chorus.py project examples/hidden.chor
python3 -B chorus.py replay examples/dispatch.chor examples/wrong-head.trace
python3 -B -m unittest -v
```

第一个命令输出 JSON，对应[完整局部自动机](evidence/dispatch-machines.json)。Client 有 4 个状态，Desk 有 6 个，Courier 有 4 个。`Courier.states[0]` 从 Desk 接收 `deliver` 或 `stop`，输出还保留第 5、6 行两个来源。每个角色的 `states` 数组下标是状态号，`on` 把消息标签映射到后继状态，`start` 指向入口。

重试样例包含 16 个收发动作，收到两次送达回执后客户结束。取消样例用 4 个动作结束。`steps` 记录事件、局部状态变化和执行后该通道深度，`cursors` 与 `queues` 给出最终截面。两条路径都到达全部角色结束、所有队列为空的状态。[重试日志](evidence/retry-replay.json) · [取消日志](evidence/cancel-replay.json)

最后两个协议检查示例应当退出 1。印刷方 Press 无法在 `print` 和 `shelve` 之间选定动作。另一条日志中 Desk 虽允许接收 `cancel`，已排在队首的实际标签却是 `pack`。成功退出 0，错误写到标准错误。命令行用法错误由 argparse 返回 2。[分支反例](evidence/hidden-error.txt) · [队列反例](evidence/fifo-error.txt)

## 描述协议与轨迹

每条声明或状态占一行，`#` 引出注释。角色、状态和标签名匹配 ASCII 标识符。`end` 是保留的目标状态。`roles` 声明至少两名不同的参与者，`start` 指定起点。

```text
roles Buyer Shop Shipper
start decide
decide: Buyer -> Shop { yes: packed, no: dropped }
packed: Shop -> Shipper { deliver: end }
dropped: Shop -> Shipper { stop: end }
```

`P -> Q { label: target, ... }` 表示 P 选择一个标签给 Q，再进入相应后继。跳回已有状态表达递归。`name: goto target` 是透明跳转，纯跳转环会在投影前报错，每个合法全局环至少跨过一次消息。协议文件可以通过 `-` 从标准输入读取，运行重放时协议与轨迹最多有一项使用标准输入。

轨迹的 `Buyer ! Shop yes` 由 Buyer 切换局部状态并将 `yes` 放入 Buyer→Shop 的 FIFO。`Shop ? Buyer yes` 由 Shop 核对队首并取走消息。每对有向角色拥有各自的队列。合法发送可以领先接收多步。`--prefix` 允许停在尚有待处理消息或动作的中间截面，严格重放要求结束且排空。[两次先发后收](evidence/ahead-replay.json)

```sh
printf 'Writer ! Reader red\n' | python3 -B chorus.py replay examples/ahead.chor - --prefix
```

## 投影规则与边界

对每个角色，从入口沿不可见交流和透明跳转求出首个可见动作集合。集合保留角色仅凭自己的历史仍然不能区分的全局位置。对同一角色、同一通信方向、同一对端，收到的标签可以取并集。同一个标签可能来自多个分支，其后继必须再次合并。发送者对看不见的分支必须具备相同的可选标签集合，否则报出未知情的输出分歧。方向、对端、终止条件冲突也会报错。广度优先按标签建有限局部状态，已经看到的集合直接形成回边。

纯旁观循环意味着该角色可以永远没有下一步。本工具保守地把这个可能性纳入本地终止。若同一个观察位置既允许永远不参与，又要求另一条路径执行收发，则拒绝投影。全局不可达的命名状态、未声明目标和重复标签会报错。此片段只处理静态角色、消息标签和单一会话。队列语义可靠、按有向通道保序。`retry` 是协议里显式的业务标签。

算法可能生成指数多个局部状态。`--max-states N` 限制每个角色的状态总数，默认 4096。超限会把资源边界作为错误报告。轨迹是给定事件序列上的验证，外部实现的所有调度和分布式系统的活性仍需单独检验。

## 立项、三项参照和验收

目标用户是协议作者和学习多方会话类型的读者。手写端点的困难在于，全局图的作者知道分支结果，分布式参与者通常只知道自己收过的消息。本项目的验收以角色得到的局部选择、协议错误定位和异步事件语义为准。重点风险是相同接收标签之后仍应区分的行为，以及与角色无关的无穷循环。立项和实现者为本批 P13 负责人。

| 实际查阅的参照 | 采用的可核对能力 | 本版覆盖与差距 |
| --- | --- | --- |
| [Honda、Yoshida、Carbone，Multiparty Asynchronous Session Types](https://www.doc.ic.ac.uk/~yoshida/multiparty/multiparty.pdf)（作者论文 PDF） | 从全局约定导出端点并使用异步语义 | 输出可循环的局部机和可执行的标签轨迹。论文的进程演算、会话委托超出本版片段。 |
| [Scribble 语言指南](https://github.com/scribble/scribble-language-guide)（官方说明及其使用流程） | 协议作者编写全局文档，局部监视器检查消息 | 自包含文本入口和离线日志核验。Scribble 源文件和外部语言绑定需使用其工具链。 |
| [Deniélou、Yoshida，Multiparty Compatibility in Communicating Automata](https://www.doc.ic.ac.uk/research/technicalreports/2013/DTR13-5.pdf)（作者报告 PDF） | 单向 FIFO 上的局部自动机、标签选择与通信兼容 | 逐事件检查每个角色和队首，保留来源。研究中的从独立机器反向合成全局协议超出本版范围。 |

这些对照来自阅读论文及官方文档。三方派单、印刷反例、发送领先样例与源码均为本项目编写。运行只依赖 Python 标准库，没有复制第三方实现或素材。参照文献和 Scribble 指南保留原作者许可。本项目未附加单独的再许可声明。

## 阶段证据

| 阶段 | 目标、实现与实测结果 | 当时剩余事项 |
| --- | --- | --- |
| V0 | 先隔离局部观察合并，可辨标签、未知情输出、对端冲突三例。`python3 -B -m unittest -v test_projection` 通过 3 例。[原始结果](evidence/v0.txt) | 解析、受卫递归、局部机生成和轨迹回放。 |
| V1 | 接通文本至 JSON 机器和日志的完整入口。`python3 -B -m unittest -v` 通过 11 项检查，含两个消息四个动作全部 24 种排列的手算答案，只有两种完整合法序列。[原始结果](evidence/v1-tests.txt) | 批次独立审查及后续工作由协调者安排。 |

核心实现见 [chorus.py](chorus.py)。验算入口见 [局部规则](test_projection.py) 与 [端到端检查](test_workflow.py)。

### V2 · 语法和终止诊断

初审提供的六组同构协议中，V1 把冒号前有空白的两个状态名当成重复声明。V2 先识别状态定义，再解析顶层声明，六项都成功。重复声明与保留名 `end` 仍指明错误行。对看不见的无限循环，投影器保留实际闭合回边的状态名和行号；显式终止则指出通往 `end` 的源状态。原探针的结果从 `end/silent loop` 改为 `silent cycle spin (line 4) -> spin (line 4)`。纯旁观循环仍能成功投影。

独立探针中的 720 种事件排列仍有 6 种合法，与偏序答案的差异为 0。运行 `python3 -B -m unittest -v` 可复验 15 项（含本轮四项），专门回归用 `python3 -B -m unittest -v test_revisions`。原探针可从项目目录运行 `python3 -B ../_lab/batches/20261202-e013739f2ac3/reviews/P13/probe.py`。[修前探针](evidence/v2-before.txt) · [修后探针](evidence/v2-after.txt) · [V2 测试](evidence/v2-tests.txt) · [V2 核心源码 SHA256](evidence/v2-core.sha256)

当时尚待深化的能力是自动寻找消息缓冲中的运行证人。V2 只重放作者已经写出的轨迹。

### V3 · 自动寻找最短积压轨迹

运行 `python3 -B witness.py examples/handoff.chor Desk Courier 2`，可以回答“快递员来取件前，柜台能否已经放入两张单据”。V2 需要作者事先写出完整候选事件；V3 直接从各端点自动机探索合法调度，返回具体的最短事件前缀。这使 Deniélou 与 Yoshida 所用的通信自动机配置和缓冲通道可直接探索，用途限于一条指定通道的积压可达性。

```sh
python3 -B witness.py examples/handoff.chor Desk Courier 2
python3 -B witness.py examples/handoff.chor Desk Courier 2 --format trace | python3 -B chorus.py replay examples/handoff.chor - --prefix
python3 -B witness.py examples/receipt-gate.chor Writer Reader 2
python3 -B witness.py examples/handoff.chor Desk Courier 2 --max-configs 2
python3 -B -m unittest -v test_witness
```

每个配置保存所有角色的位置，以及所有有向通道中消息的内容和次序。发送、接收各耗一个事件。广度优先搜索保留首次发现的前驱，同一配置的不同调度可以合并。找到目标后，普通重放器再逐行核对证人与目标队列深度。`--capacity` 限制每条通道的容量，默认为 2。该界只用于搜索；普通重放仍采用无界队列。`--max-configs` 默认 100000，控制可保存的不同配置数。每角色投影状态数另由 `--max-states` 控制。

| 本次实测 | 结果与解释 |
| --- | --- |
| 柜台连续发两张单据 | 容量 2，发现 5 个配置，最短 4 步。柜台收到客户下单后先发 `ticket` 再发 `route`，快递员尚未取件。[搜索结果](evidence/v3-found.json) · [纯文本证人](evidence/v3-shortest.trace) · [独立入口重放](evidence/v3-replayed.json) |
| 第二次发送前必须收到回执 | 遍历全部 7 个有界配置，目标深度 2 不可达，退出 1。结论一般只适用于所给容量。[穷尽结果](evidence/v3-unreachable.json) |
| 原柜台例的配置预算改为 2 | 仅发现 2 个配置就用完预算，返回 `budget_exhausted`，退出 3。这个结果保留结论为未知。[受限结果](evidence/v3-inconclusive.json) |

返回 `found` 的退出码是 0。输入无效（含目标深度超过容量）返回 2。最短性按给定容量下的事件数计算。零深度由空轨迹满足；递归和多队列导致的状态增长受容量、每角色状态预算和总配置预算约束。

新测试直接让普通重放器检查由六种可能事件组成、长度 0 到 4 的全部 1555 个字符串，恰有一个达到双单据目标，与搜索返回的四步证人一致。整套 21 项验证通过。[V3 测试](evidence/v3-tests.txt) · [搜索器源码](witness.py) · [穷举及界限验证](test_witness.py)
