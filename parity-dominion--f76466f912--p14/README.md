# 胜区契约 · Parity Dominion

协议握手可以一直重试。控制器在什么位置能保证被确认，即使环境始终选择最不利的出边？本地工具读取一张有限全出边图，给出每个位置的赢家和一个可重复使用的动作。另一条命令单独读取局面和证书，发现输法时返回可以反复走的路径。

需要 Python 3.10 或更新版，使用标准库。进入本目录后运行：

```sh
python3 -B demo.py
python3 -B dominion.py solve examples/handshake.pg > my.sol
python3 -B dominion.py check examples/handshake.pg my.sol
python3 -B dominion.py check examples/handshake.pg examples/bad-policy.sol
```

原局中偶方赢 0–4，奇方赢 5、6。顶点 1 的正确动作是去 3。坏证书让它去 2。尽管高优先级 2 的顶点 4 可从此处到达，环境可以从 2 一直选 1。检查器给出前缀 `[0,1,2]` 及回路 `[2,1,2]`，循环最大优先级为 1，偶方的承诺因此失效。

## 改一个条件重算

```sh
python3 -B dominion.py edit examples/handshake.pg --priority 3 5 > changed.pg
python3 -B dominion.py solve changed.pg > changed.sol
python3 -B dominion.py check changed.pg changed.sol
python3 -B dominion.py edit examples/handshake.pg --edge 1 3 5 > rerouted.pg
python3 -B dominion.py solve rerouted.pg | python3 -B dominion.py check rerouted.pg -
```

第一次编辑让原先吸收于 3 的永久确认变成奇方胜，全图转为奇方胜。第二次编辑独立地从原图把 1 的确认出口从 3 改到超时点 5，只剩顶点 3 本身由偶方获胜。局面、策略在标准输出，输入错误在标准错误。检查通过返回 0，发现反例或不闭合的有效语法证书返回 1，输入错误或超出求解预算返回 2。编辑时使用不同的输出文件名。

## 交换格式与胜负

每行一条记录，编号覆盖 0 至 n−1。每个顶点至少一条不重复的合法出边。可用 `#` 开头的整行注释，标签可省略，支持 JSON 双引号字符串。标题可省略，导入兼容顶点数及最大编号两种标题值。只读取完整单策略证书。示例含标注节点名。

```text
parity 1;
0 8 0 1 "one-time peak";
1 3 1 1 "persistent";
```

字段依次为编号、非负优先级、控制方、逗号分隔的后继和可选名称。奇偶沿用最大反复出现的优先级，0 为偶方，1 为奇方。上述两点都由奇方获胜。证书首行可写 `paritysol 2;`，此例两条记录为 `0 1;`、`1 1 1;`。每条记录含顶点与赢家；赢家控制该点时还必须给出策略所选后继。

## 算法与资源

递归先取全体最高优先级点，按其奇偶为该玩家扩张吸引子，求解剩余子局。若对手仍有胜区，则为对手向这片胜区做第二次吸引，再求余局并恢复对手的种子策略。每个吸引步骤记录己方朝向已吸引区域的边。反向邻接和剩余边数使单次吸引按当前节点及搜索其原始出边的总数计费。递归可能呈指数增长。每次调用都计入预算，默认 100000，可通过 `solve --max-calls N` 调整。本教学版最多 400 个顶点，限制递归深度和复核规模。

检查器独立于求解器。它先验证策略完整性、后继合法性与胜区闭合性。在赢家控制点只保留选中边，在对手控制点保留全部边。若对手可胜，必有一个反方优先级 p，在只留优先级 ≤ p 的子图中，某个有环强连通分量包含优先级 p 的点；反过来，从这个点走回自身即可构成反例。逐个不同反方优先级用迭代 Kosaraju 检查，时间 O(d(V+E))，d 是不同优先级数，额外空间 O(V+E)。证书声明每个位置获胜，因此前缀可从胜区任一点出发；若其最小编号能到反例便从那里开始，否则从回路本身开始。结构错误会直接报告顶点或逃逸边。

## 验收与材料

```sh
python3 -B test_dominion.py
python3 -B evidence/v0.py
```

[立项与参照](CHARTER.md) · [阶段证据](STAGES.md) · [演示输出](evidence/demo.txt)
