# P04 独立评审 · 仓型先例、配对检验与计时口径

评审人 `/root/review_sources`。注册文件在父阶段 `1c945ecfc159f3999ae33d23da0aeb3abad13467` 的 Git blob 为 `99c62368a6a57cb79c77baf1273c881358621ac9`，与评审时工作树相同。V1 的实际 `registration.md / aisle.py / experiment.py` SHA-256 分别是 `b115c8847bb1e48d18c83a94729b8fd1eca9b85646f13dc319cc9f633cd70a26`、`8eb098c64a30d367197291cea667523ce368a8ab8c991a8f558deffdd24f375c`、`d1dea8a6bdef385db8349c1e700294cb04b39bcd164602e0308eef3216dc2026`。原始 JSONL 为 `4f5ee07803978371cd28793724e7888a85cffc6c17688bc697e2a9e3e8d289fc`，README 为 `da49714676f8b7cc4d72a875aa8fa749047521b6a3190878e9a2bf56b390bedc`。

## 主要意见

1. **三个主检验得到重跑支持，计时结果对口径敏感。** 预注册明确规定地图、种子、嵌套取样、三法共用 BFS、2-opt 规则和三项判据。40 个十二点条件的平均配对下降 7.616509 个百分点，门槛为 3。两端横道 20 个十二点条件有 6 个停在次优，门槛为至少 1。精确/2-opt 的求解器 CPU 中位数比在原始归档为 1219.926，本次为 1197.637，均超过 10。对同一归档的每个实例先加共用 BFS 再取两种方法的组中位数，十二点比值降至 **16.169**，四点为 **1.016**，八点为 **1.543**。这仍不含逐格展开、解析和 I/O。README 已提醒读者会缩小，建议同时给出这个可重复计算的数值，用于回答单张新订单的计算代价。[注册和阈值](../registration.md) · [归档原始记录](../evidence/experiment/raw.jsonl)
2. **中间横道的配对数据说明，通行条件改善也会使贪心计划绕路。** 这是评审新增的事后比较。在同一 `(seed,n)` 的 60 对条件上，逐对比较 `middle.steps - ends.steps`。精确规划有 57 对缩短、3 对相等；最近邻有 49 对缩短、7 对相等、4 对变长。种子 210、8 个点的最近邻路线加开中道后多走 6 步。2-opt 的 60 对中有 57 对缩短、3 对相等。建议给出该可检查反例并标明其探索性质。20 个种子衍生三个嵌套订单和两张图，使这里的 60 个配对条件不能作为独立的真实仓库样本。[实验生成器](../experiment.py)
3. **最近的仓型研究和规划方法均已有明确先例。** Ratliff–Rosenthal 的两端横道矩形仓问题与本项目第一种布局接近，其专门算法没有纳入计时。Croes 的 TSP 巡回改进和 Held–Karp 的子集动态规划提供两种已有方法。可归于本项目的工作是统一障碍步行代价、同步保存启发式和精确的逐格轨迹、按同订单比较布局，以及可定位的局部最优反例。不宜把这里的通用 DP 计时解释为所有精确仓库规划法的成本。[Ratliff–Rosenthal 1983](https://pubsonline.informs.org/doi/10.1287/opre.31.3.507) · [Croes 1958](https://pubsonline.informs.org/doi/10.1287/opre.6.6.791) · [Held–Karp 1962](https://epubs.siam.org/doi/10.1137/0110015)

## 实际复核

```sh
sha256sum -c evidence/protocol.sha256
python -B -m unittest -v
python -B experiment.py /tmp/18dc73-source-review-p04
```

三个哈希检查均为 `OK`。单测为 `Ran 4 tests ... OK`，包含不经过距离闭包的“当前格 × 已访问集合”独立搜索。完整实验返回以下值。

```text
cases=120
H1.mean_paired_improvement_pp=7.6165093977981355
H2.median_cpu_ratio=1197.636621990796
H3.ends_12_suboptimal_count=6
worst=(ends,8,212)
```

用 Python 逐行比较原始和新 `raw.jsonl`，只排除每例 `build_cpu_ns` 和各方法的 `cpu_ns, median_cpu_ns`，120 例的全部其余字段（含起止库位、路线每个格、步数、循环计数及最优差距）相同。最大残差实例重算为最近邻 84、2-opt 84、精确 74 步，超额 13.5135%。对 40 个四点实例的全排列检查已随每次 `experiment.py` 执行。比值重算采用 `median(row.build + row.exact_median) / median(row.build + row.two_opt_median)`，各规模包含两张布局。
