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

## V3 独立复验

复验版本 0c3f30d6，2026-12-02，Python 3.12.14。现场 jug.py SHA-256 为 e67a89a0b7bdeaba30f7cd7df4d38e922a3d262934a4af2135c07e600e3b39ec，与项目 V3 清单相符。由原评审 /root/p11 实际执行。上述 V1 的两条命令在 V3 重跑，均以 3 退出。结果分别为 budget_exhausted / audit_optimality 及 budget_exhausted / audit_closed_set；第二份证书报告 3 个列出的状态。把真实题证书的一个水位 0 换为 false，设置同样的预算 1，仍得到 step 1: state mismatch 并以 2 退出。

在批次 reviews 目录执行两项独立程序。前一项复验最短性和预算标记，后一项通过 CLI 保存、重开、重放证书。路径程序把每一条候选完整水位历史显式保存，找到首个目标层后，按逆水位序列排序；它不调用求解器内部的排名和水量公式。

```sh
python3 -B p12_oracle.py
python3 -B p12_rank_oracle.py
```

[排名程序](p12_rank_oracle.py) 的实测结果如下。

| 情境 | 实测 |
| --- | --- |
| 具名四杯，每杯一单位 | 4 步，逐一核对 0–23 的完整轨迹。24 份均通过 verify 和 replay。把合法序号 23 的证书改为 22，退出 2。 |
| 三杯容量 2、3、4，三种动作，任意杯量出 1 | 2 步，2 条最短路结束在不同目标状态；两条序号和完整轨迹均与独立排序相符。 |
| UVa 571 公开的 3、5 量出 B=4 | 实际命令 solve --rank 0、verify、replay，结果 6 步 1 条，终态 [3,4]。 |
| 输入和篡改 | 三题的负序号和上界外序号均以 2 退出；伪造 rank 的字符串、布尔值、数值，重复 JSON 键和题目指纹不匹配均拒绝。 |
| 180 组随机小状态图 | 81 组可达、99 组不可达。V3 距离、路线数、正反证书和独立松弛结果一致。 |

项目目录另运行 `sha256sum -c evidence/v3.sha256`（4/4）、`python3 -B test_jug.py`（6/6）、`python3 -B evidence/v3-range.py`。13 个单位杯的测试在 6,227,020,800 条路线中提取第 0、3,141,592,653、6,227,020,799 条，三条均与阶乘编码的预期顺序吻合。

**结论**　V1 预算分类缺陷已修正并完成独立复验。V3 在所述离散整单位、具名无刻度杯和单位动作成本范围通过核心使用、输入、排序、篡改与交付检查。抽取了 13 杯大例的三个位置；对 24 路、两种末态及公开题则逐一比较了所有序号。
