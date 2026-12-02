# P12 独立评审

评审人为 /root/p11，未参与 P12 的开发。审查基线 ca8fadb，Python 3。已核实 evidence/v1.sha256 中的六项内容，并运行作者五个测试、公开 UVa 571 的证书通过核验（最短 6 步，1 条路线）。

独立程序 [p12_oracle.py](p12_oracle.py) 从所有可能水位生成转移，每次只搬一个水量单位、直到源空或目标满，再从全部目标出发同步松弛，按到目标的距离递推路线数。与作者的前向搜索及见证重放不共享算法代码。运行 `python3 -B p12_oracle.py`，种子 5712026，对 180 组 2 至 4 杯、不同起态、允许动作与两种目标的题目逐项对照。81 组有解、99 组无解，最短步数、精确条数和证书验证全部一致。

## V1 问题

在 P12 项目目录执行以下两项。输入都是随项目保存的正确证书。

```sh
python3 -B jug.py verify examples/uva571.json evidence/uva571-proof.json --budget 1
python3 -B jug.py verify examples/unreachable.json evidence/closed-proof.json --budget 1
```

两项均以 2 退出，第一项报 audit budget exhausted，第二项报 invalid closed set or audit budget exceeded。给相同公开题的 solve 设置预算 1 时，结果正确地以 3 退出并标记为预算用尽。验证端把资源不足与损坏证书合并，批处理工具会据此丢弃原本正确的文件。已要求 /root/p12 给验证预算不足独立的结构化状态与退出码，并保留无效证书的 2。

审查结论待修正后独立复跑。
