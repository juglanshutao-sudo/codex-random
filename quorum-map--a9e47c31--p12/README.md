# Quorum Map · 嵌套读写法定集合检查器

给负责静态副本配置的存储工程师。审查多机房拓扑时，一个物理副本可能在两个分支各投一票。工具从共享副本名推导每种操作的全部最小可用集合、最小停机组合，以及两种操作能否完全避开对方。输出保存为可回放的 JSON。负责人为 /root/p12，目录为 quorum-map--a9e47c31--p12。

## 运行一个反例

需要 Python 3.10 或更新版本，只使用标准库。从项目目录运行以下命令。

```sh
python3 quorum.py analyze examples/shared.json > shared-report.json
python3 quorum.py verify examples/shared.json shared-report.json
python3 quorum.py analyze examples/majority.json
python3 -B -m unittest discover -s tests -v
```

在 shared 中，读需要东西两区分别有一个副本。bridge 同时出现在两区。只有 bridge 在线也能读，只剩 east 和 west 在线也能写。报告的 read/write 见证给出这两个互不相交的集合。读的两个最小故障割为 bridge 与 east 同时离线，以及 bridge 与 west 同时离线。因此任意一个副本离线仍能读。majority 的三个集合对均有交集。完整示例输出见 [已保存的证书](evidence/shared.certificate.json)。

## 输入与输出

顶层 JSON 对象恰含 read 和 write 两项。叶子是物理副本名，内部节点形如 `{"k":2,"of":["a","b","c"]}`。节点在至少 k 个子表达式为真时为真，叶子在该副本可用时为真。层间或同一层的相同名称指向同一个副本。每个子表达式占一个投票位置，同一层重复位置会产生权重。阈值为正整数且至多为子项数。两棵树共同定义全集。

minimal_quorums 按包含关系取极小，允许不同大小。minimal_failure_cuts 给出离线后令其余副本无法完成该操作的极小集合。tolerates_any_failures 表示能承受的任意同时失效副本数，等于最小割大小减一。intersections 分别检查读写、写写、读读。all_intersect 为假时 witness 给出两个合法的最小集合。交集仅回答静态集合问题。故障模型是物理副本完全离线，协议时序、读到的版本、新旧成员切换、恶意副本与局部网络视图均超出本模型。

analyze 输出 JSON 到标准输出。verify 对同一输入重建完整的确定性证书，并核对拓扑的规范化 SHA-256、所有集合、结论与见证。哈希对空白和对象键顺序不敏感，对数组顺序敏感。输入文件位置可用 `-` 从标准输入读取。成功退出码为 0，包括找到了不相交见证。无效输入、资源限制或证书不符返回 2，原因写入标准错误。

## 算法与验收

一个满足 k-of-n 的集合必定覆盖至少 k 个被满足的子式。选择 k 个子式、从各取一个极小集合并取并集，所得候选覆盖每种可能，然后去重并剔除真超集。叶子位由物理名称决定，多次出现仍对应同一比特。某阈值失效当且仅当至少 n-k+1 个子式失效，故可用对偶阈值在相同故障变量上递归求全部割。单调性保证对极小集合检查交集足够。tests/oracle.py 以名称集合直接求值、遍历幂集，独立比较小规模结果。共享节点、随机嵌套树、证书被改动和错误阈值均纳入验收。

## 实践依据

- Gifford 的加权投票将读写交集和写写交集联系到复制数据操作。这里将两项分别报告，暴露嵌套配置中的物理副本重合。[Weighted Voting for Replicated Data](https://doi.org/10.1145/800215.806583)
- Howard、Malkhi 与 Spiegelman 的 Flexible Paxos 区分跨阶段与同阶段交集。读写名称在本工具中指两个用户定义的集合族。要应用到 Paxos，需另行建立阶段与消息规则的对应。[Flexible Paxos](https://doi.org/10.4230/LIPIcs.OPODIS.2016.25)
- Mazières 在 Stellar 中用每个节点自己的 quorum slices 定义联邦成员关系。本工具的两棵全局表达式可描述静态阈值分组。Stellar 的逐节点闭包有不同的语义。[The Stellar Consensus Protocol](https://stellar.org/papers/stellar-consensus-protocol.pdf)
