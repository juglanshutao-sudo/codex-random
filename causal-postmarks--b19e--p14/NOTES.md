# 立项与迭代

使用者持有多个进程的有序记录，希望回答在日志允许的所有调度中两步是否有固定顺序。Lamport 的模型确立基础问题，GoVector 的实际 API 提供记录进程间通信的实践依据，Riak 的因果版本比较提醒比较者处理“等于自己”的边界。本项目提供离线、封闭轨迹的可复查教学证明；未做生产采集器部署或用户访谈。

| 实际阅读的参照 | 对实现与验收的影响 | 适用边界 |
|---|---|---|
| Lamport, *Time, Clocks, and the Ordering of Events in a Distributed System*，读原论文“Partial Ordering”及 Clock Condition | 只允许进程内和发送到接收两种直接边。公开有向证据链和反因果输入。 | 论文提出的标量逻辑时钟不能单独判断并发，本实现用向量。 [论文](https://lamport.azurewebsites.net/pubs/time-clocks.pdf) |
| GoVector 的 `Tick/Merge/Compare`，读 Go 源码 | 分量取大，再递增当前参与者；测试两方向的不等式。教学导出带具名列。 | GoVector 利用运行时打点，本工具读入离线 JSONL 并重建。 [vclock.go](https://github.com/DistributedClocks/GoVector/blob/master/govec/vclock/vclock.go) |
| Riak Core 的 `descends/2`、`dominates/2` 与比较测试，读 Erlang 源码 | 区分同一节点和严格祖先；用跨进程独立递增与合并作负例。 | Riak 还记录时间戳、点和时钟裁剪；这里为封闭轨迹保留完整向量。 [vclock.erl](https://github.com/basho/riak_core/blob/develop/src/vclock.erl) |

## V0 · 核心次序

先实现本地链、消息边、拓扑传递与向量比较。在四条反序提交记录上实际运行，断言得到 draft=[1,0]、inspect=[0,1]、receive=[2,2] 以及一个并发对与一个先后对。此阶段仅在内存工作。[执行输出](evidence/v0.json)

## V1 · 独立可重放的查询

加入文件解析、多文件合并、闭环矛盾及消息端点诊断、最短证据链、双分量并发证书、单点并发邻域和完整 JSON 导出。审计直接从原始事件的进程序号与投递标识搜索可达节点，独立于传播构造的边。测试在 48 个种子下生成并打乱封闭记录，含跨进程/本进程投递，穷举各图有序对并对抽取的证据逐边检查。示例运行记录、命令和局限见 README。[七项测试的运行输出](evidence/tests-v1.txt) · [九事件枚举](evidence/audit.json)

V2 根据独立故障注入案例修复 audit。分别从原始事件索引求正向和反向可达集合，逐有序对验证 before、after、concurrent、same，反向分类错误现在给出具体事件及期望。原七项和新增故障注入核查通过。[V2 证据](evidence/tests-v2.txt)

V3 将事件对查询扩展到分布式快照切口，列举在途消息及孤立接收见证。对含两个通道的三进程样本遍历 18 种切口，与手工时间约束和独立集合相减核对；另测重复端点和仓内实例。[V3 证据](evidence/tests-v3.txt)
