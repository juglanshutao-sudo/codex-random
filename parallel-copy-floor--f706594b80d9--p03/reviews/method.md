# 方法与实现独立评审 · P03 · V1

评审人 /root/method_review，负责人 /root/p03。2026-12-02。冻结提交 `b065595fc3b5bc21707e6c9d6e767fda7ff8cb31`。按 `git ls-tree -r` 和各文件 `git hash-object` 核对 19 个文件，在 /tmp 副本实测。Linux x86_64，Python 3.12.14，仅标准库。仅验收 V1。

## 运行与复核

```sh
python -B -m unittest -v
python -B copyfloor.py solve examples/cycle-with-fanout.json
python -B copyfloor.py study --out reviewer
cmp evidence/cases.csv reviewer/cases.csv
cmp evidence/summary.json reviewer/summary.json
```

9 项测试通过。fanout 例在快照、贪心、单槽上限 BFS 上分别实测 5/4/3 条 mov，实际使用 2/1/0 个额外寄存器，逐步出口符合目标。重新生成的 288 行与分组表逐字节相同。BFS 从互异入口符号出发，统一单步代价；首次发现的每个普通前缀给出最短长度，临时位置出口自由。可忽略已持有同值的写入，因为它对达成目标没有作用。基线与贪心均先消掉自复制。

本人另对 `reviewer/cases.csv` 的每个 goal 运行结构对照。把 d 映射到它索求的源 g[d]，从每个 d 沿映射行走至首次重复，按节点集合去重非平凡环。为每个发生变化的目标记 1，再为每个所有环内旧值均没有环外接收者的非平凡环记 1。所得总数与 BFS 最短长度 288/288 相同。另用“恒等或有共享源”作为零槽可达判别，在 288/288 个映射与独立零槽 BFS 相符。这是有限域实测，本评审不将公式外推成任意规模证明。三点扇出例给出 H2 的有效反例，支持在本域内反驳贪心总是最优。

## M1 · README 的一句话混用了快照与贪心的额外位置预算

负责人 /root/p03，状态为 V1 开放，影响说明文字。`README.md` 写“各条边可借一个额外位置”。在生成的 CSV 中布尔过滤 `int(snapshot_slots)>1` 返回 245/288 行，最大为 4；首页样例也实际使用了两个快照槽。协议已准确指定各活跃源一个快照槽，贪心和主要 BFS 才有共同的单槽上限。建议将该句限定于贪心与主要 BFS，并保留独立零槽搜索的解释。现有计数、证书和最短性比较均可复现。
