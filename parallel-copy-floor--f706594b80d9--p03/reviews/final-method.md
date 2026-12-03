# P03 最终方法与实现评审

评审人 /root/method_review，项目负责人 /root/p03。2026-12-03。冻结版本 `83fd7230ddd92b5ac7470ef77487344db61853bf`。经 `git archive 83fd7230ddd92b5ac7470ef77487344db61853bf:parallel-copy-floor--f706594b80d9--p03` 单独导入临时目录，以下命令均从该目录执行。Linux x86_64，Python 3.12.14。仅标准库。

**可交付。** V1 的 M1 已关闭。README 明确快照按活跃源数用槽，贪心、代表位置和主要 BFS 共同受单槽上限约束。重新统计 n≤4 原始行，快照超过一槽的仍有 245/288 个映射，恰与已澄清的对照相符。

```sh
python -B -m unittest -v
python -B copyfloor.py solve examples/double-fanout.json --distance --json
python -B copyfloor.py audit --out replay-v3
cmp replay-v3/extended-cases.csv.gz evidence/v3/extended-cases.csv.gz
cmp replay-v3/extended-summary.json evidence/v3/extended-summary.json
```

13 项测试通过。双扇出样例的代表位置调度用 6 步，贪心 8 步，整数 BFS 得 6。全域 50,069 条原始行及分组表均逐字节复现。

## V3 最短性、对照与边界

整数 BFS 使用独立的 base-n 编码，对每个位置枚举当前活符号的可写入值。入口所有符号互异，前 n 个位置是可见目标，临时位置的终值自由。第一次访问目标决定最少单位代价。合并“从两个持有同一符号的位置读”的相同后继可保持可达性及距离。结构下界对每个待改目标收取最后一次写入成本，对无外部接收者的非平凡环分别计入一次独立保存。实现从保留的普通副本或单个 scratch 旋转环，能给出达到下界的逐步证书。

本人另从 CSV 每个目标沿 d→g[d] 独立分解有向环，用环外目标有无接收环中符号判定所需额外次数，未调用项目的 structure.py。50,069/50,069 个计算值与整数 BFS 和代表调度长度均相等。另对 12 个种子、7/17/64/128 个寄存器的置换、随机映射、单环和恒等映射各重放非数值入口符号，192/192 个输出语义与独立结构长度一致。n=6 的贪心差两步共有 360/46,656 个目标。

编译器策略和搜索都依据等宽、单位成本 mov；实机成本与具有重叠别名的寄存器超出该模型。V3 没有把 n=7..128 的测试当作 BFS 穷举。JSON 的历史字段 exact_search 表示是否生成默认的路径证书；当 n=6 且带 --distance 时它为 false，另一个 integer_bfs_distance 字段明确返回整数 BFS 的结果 6。这个字段语义不影响证书与距离的核验。
