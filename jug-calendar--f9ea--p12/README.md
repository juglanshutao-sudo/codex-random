# 容器量取证明器 · Jug Calendar

给离散算法课的教师与学生。输入几个具名、无刻度量杯的容量和起始水量，求到达目标的最少动作数，得到最短操作序列的精确条数、逐步见证或不可达证明。可另行输入自己的操作，检查错在第几步。分类 G，项目号 20261201-f9ea0616-P12，负责人 /root/p12，目录 jug-calendar--f9ea--p12。

## 跑一道题

Python 3.10+，仅用标准库。在本目录运行下列命令。第一条把证书存为 JSON，第二条用独立的倒水计算公式重开、复核最优性与条数，第三条输出每步移水量与各杯余量。

```sh
python3 jug.py solve examples/uva571.json > plan.json
python3 jug.py verify examples/uva571.json plan.json
python3 jug.py replay examples/uva571.json plan.json
```

3、5 加仑量杯从空开始，使 B 杯有 4 加仑。最短共 6 步，只有 1 条。依次为灌满 B、B→A、倒空 A、B→A、灌满 B、B→A，末态为 [3,4]。试自己的操作，在终端输入下例即可看到头两步的变化。有效前缀允许尚未达成目标。

```sh
echo '[["fill","B"],["pour","B","A"]]' | python3 jug.py replay examples/uva571.json -
python3 jug.py solve examples/divide-eight.json
python3 jug.py solve examples/many-routes.json
python3 jug.py solve examples/unreachable.json
python3 jug.py solve examples/uva571.json --budget 2
```

## 自定义题目与规则

```json
{
  "jugs": [
    {"name": "A", "capacity": 3, "start": 0},
    {"name": "B", "capacity": 5, "start": 0}
  ],
  "operations": ["fill", "empty", "pour"],
  "goal": {"volumes": {"B": 4}}
}
```

容量为正整数，起态在零与容量之间。杯名各异，输出状态按输入顺序排列。同容量的不同杯保留独立身份。水量单位自定，所有杯共用同一单位。三个操作可任意组合，空列表也有效。每次灌满一杯、倒空一杯，或从指定源杯向指定目标杯倒到源空或目标满。这三个操作各算一步。禁止不改变状态的动作。供水、排水无额外限制。仅开启 pour 时系统封闭。每个容器可重复使用。

`{"any":4}` 表示任意一杯恰有 4 单位。也可用 `{"volumes":{"A":1,"B":0}}` 同时约束具名杯，省略的杯任意。超过容量的合法目标会进入不可达判定。输入与证书可分别使用 `-` 读取标准输入。两个输入只能有一个来自标准输入。

## 输出如何审阅

| 结论 | 含义 | 退出码 |
| --- | --- | --- |
| solved | distance 为最小动作数，shortest_routes 为十进制字符串，可保留任意精度。route 含动作、移动量、动作后全部水位。初态满足目标时距离 0，空路线计 1。 | 0 |
| unreachable | 给出含初态的封闭状态集，无一满足目标。复核器对每个状态逐一检查所有合法后继都在集合内。归纳即可排除任意长度的目标路线。 | 0 |
| budget_exhausted | 已保留指定数量的不同状态，扩展还需新状态。excluded_goal_through_depth 给出已能排除目标的完整深度。验证阶段也会返回该状态，phase 区分最短性与封闭集核验资源不足。提高 --budget 可重试。 | 3 |
| 无效输入或证书 | 标准错误给出字段、步号或证明失败原因。 | 2 |

证书绑定题目 SHA-256。replay 只检验动作的物理可行性，并列出所到状态。verify 还检查最短性、精确条数或不可达证明。默认最多保留 100,000 个不同状态，可在 solve、verify 分别调节。状态预算不约束动作总数或文件字节数。

## 原理与证据

相邻水位状态之间每条有向边对应一次带杯名的操作。广度优先搜索按动作数逐层扩展。到新层同一状态的所有边均累加前层路径数，整层完成后才汇总当层全部目标。归纳得每条最短操作序列恰计一次。首次访问的父动作给出代表路线。求解时按供水/排水/两个水位的最小值转移，独立复核器按两杯总水量与目标杯容量求新的两个水位。小图测试另外枚举所有状态对，以差量、守恒和满空端点判边，逐次乘邻接关系计数每种长度的游走。首次正计数应等于最短路数。

```sh
python3 -B evidence/v0.py
python3 -B test_jug.py
```

| 阶段 | 目标及变化 | 可复核结果 | 后续差距 |
| --- | --- | --- | --- |
| V0 | 先穷举具名单位杯的灌满排列，查并行最短路是否会合并丢失。 | 2 至 6 杯分别得到 2、6、24、120、720 条，见 [原始输出](evidence/v0.txt)。 | 任意初态、合法转移、环路及多目标尚需实现。 |
| V1 | 实现任意杯数及起态、三种可配置动作、两种目标、精确计数、代表路线、独立回放与证书检查。 | 公开 3/5→B4 题 6 步，封闭 8/5/3 平分题 7 步，4 个具名单位杯全满 24 条，封闭不可达例由 3 个状态证明，预算 2 的公开题返回未知。共 1,448 个小图查询与逐长度游走计数一致。见 [测试记录](evidence/v1-tests.txt) 及 [已保存的公开题证书](evidence/uva571-proof.json)。 | 多解题仅展示一条路线，状态空间上界随容量乘积增长。 |
| V2 | 评审复现两份正确证书在预算 1 下被误报为无效。将最短性和封闭集核验的资源不足分别标明阶段，统一以 3 退出。 | 两份正确证书在同一预算下均得到结构化未知，篡改单个水位为布尔值仍以 2 退出。[预算复验](evidence/v2-audit.txt)。 | 多解题仍只可查看默认见证。 |

## 教学来源与适用范围

于 2026-12-02 阅读以下公开材料。这里的教学使用情境来自实际公开讲义、题面及样例。除 UVa 数值样例外，本仓库例题及测试均为手工构造的数学实例。实现与测试为本项目原创，未分发第三方文档、插图或源码。

- UVa 571 的题面给出公开的 3/5→4 和 5/7→3 案例，明确倒至源空或目标满，提供可逐项比对的动作。这项工具把动作建模为单位成本，还接受自定义多杯、无解问题与非空起态；文件使用本项目 JSON 格式。 [UVa Online Judge, Jugs](https://onlinejudge.org/external/5/571.pdf)
- CMU 15-281 的搜索讲义明确区分起态、目标测试、合法动作和转移模型，并讨论图搜索、层次与内存成本。输入模型显式区分这些条件；完整状态层给出可复核的最短性论证。指数级空间仍是大题的限制。 [CMU, Search](https://www.cs.cmu.edu/~15281/coursenotes/search/)
- NetworkX 的 all_shortest_paths 文档说明单位边权与生成全部最短简单路径的行为。这里使用生成式后继及整数动态计数，覆盖多个同时最早的目标状态。限定每步等价、离散整水量，未实现带权图或连续量杯。 [NetworkX, all_shortest_paths](https://networkx.org/documentation/stable/reference/algorithms/generated/networkx.algorithms.shortest_paths.generic.all_shortest_paths.html)
