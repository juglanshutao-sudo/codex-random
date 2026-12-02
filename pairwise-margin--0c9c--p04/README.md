# Pairwise Margin · 缺失配对时，应该查哪一格？

有六份工单。复核员分别把 3、2、1 份归为常规、紧急、转介，系统预测的三类各有 2 份。逐条配对已遗失，但已查实系统从未把常规工单判为转介。能给准确率划出多窄的界？如果能再问一格确切计数，问哪格最稳妥？

本项目为这种同一批记录、共同标签、整数边际的情形给出两个可达端点。例中准确率可以低至 1/6，也可以高至 2/3，两张端点表都满足已知约束。每个分数都能追到一张具体表。区间只描述部分识别；不包含抽样置信水平。某些端点之间的整数命中数可能无法达到。

![同一批六条记录的两种配对，准确率分别为 1/6 与 2/3。](evidence/witnesses.png)

## 运行

需要 Python 3.10+，仅使用标准库。已在 CPython 3.12.14 Linux 运行。于本目录执行：

```sh
python -B run.py examples/desk.json --audit
python -B experiment.py /tmp/pairwise-reproduce
diff evidence/census.csv /tmp/pairwise-reproduce/census.csv
```

第一条输出 JSON，包括行=真实、列=预测的两张整数见证表，准确率、未加权 Cohen κ，以及每个候选格在最不利回答下仍可能相差的正确数。比较所有回答都可接受的候选，工具保留全部并列最优项。去掉 `--audit` 可只求端点。输入样本参见 [desk.json](examples/desk.json)，输出参见 [demo.json](evidence/demo.json)。

`labels` 是行列共同采用的有序唯一标签，`actual` 与 `predicted` 是相同正总数、长度匹配的非负整数向量。可选 `cells` 列表按标签限制某一格的 `min` 或 `max`，两者相等表示已核实的计数，同一格的多条限制取交集。违反边际或全局容量约束会返回退出码 2。独立配对下的机会一致度为 Σ rᵢcᵢ/N²，仅作参照；在附加约束下它未必可达。κ 的分母为零时输出 null。

## 预设研究与结果

[方案](PROTOCOL.md) 固定总数 6、三类、有序标签，穷举 3,003 张非负整数表，对应 784 对行列边际。真实配对不提供给求界算法。独立枚举逐边际核对两端点与见证、再对 7,056 个可查格逐一核对最坏剩余宽度。全部一致。625 对边际允许一个以上正确数，最优单次查格可使其中 225 对唯一确定。

“最坏情形选格在无附加约束的这组边际中能严格超过最大对角格基线”被数据反驳。以 min(真实边际, 预测边际) 最大的对角格为基线，同分选最早标签。784 对的最坏剩余宽度均与最优相等。这是有限完整普查；对更大表、结构零或真实生产事件的推广仍需依据。[逐边际原始数据](evidence/census.csv) · [计数汇总](evidence/summary.json)

## 机制与参照

先扣除已知格下界，再把各行视作供给、各列视作需求，格剩余容量作为运输边。用整数残量网络的最短增广路分别最小化对角数与非对角数，得到最少、最多正确数。残量反向边可撤回先前分配。机会一致度由边际确定，所以准确率两端也给出 κ 两端。无额外格约束时最大命中数为 Σ min(rᵢ,cᵢ)，最小为 max(0,maxᵢ(rᵢ+cᵢ−N))。实验另用这两个闭式交叉核查。基线与候选选格都只使用已经披露的边际和约束。

- Dobra 与 Fienberg 的工作从已公布的边际求单元整数锐界。本项目关心全表对角线之和，并比较再看一个格能带来的最坏情形收益。[Bounds for Cell Entries](https://www.stat.cmu.edu/tr/tr734/tr734.html)
- OR-Tools 的最小费用流示例给出了供需、容量与单位费用如何共同决定可行流。本项目从约束到两张见证表均使用可检查的标准库实现。[Minimum Cost Flows](https://developers.google.com/optimization/flow/mincostflow)
- scikit-learn 定义了偶然一致的校正及 κ 的退化情形。其接口消费逐条配对标签；本项目对所有兼容配对分别求界。[cohen_kappa_score](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.cohen_kappa_score.html)

实验输入与示例均为自建合成数据，无外部语料。团队成员对统计问题做机制检索和纸面推导，再以 Python 穷举交叉核查。所引资料用作方法参照。仅处理未加权、单标签、同一批次且精确的整数边际。无法据端点推断哪张表更有可能，也无法恢复任何个人的归属。

## 做出查核决定

`action` 为 `query` 时，从 `recommended_cells` 中任取一格，向原始记录保管人索取准确计数，再将该格 `min` 和 `max` 设置为同一数值重新运行。若初始宽度为零，返回 `no_query_needed`；若查一格没有保证改进，返回 `no_guaranteed_gain`。后二者的推荐列表为空，数学上并列的选格仍可在 `best_cells` 查询。`guaranteed_reduction` 为相对初始区间减少的最少正确条数。

[四份记录的反例](examples/structural-counterexample.json) 采用真实和预测边际 (1,1,2)，已知 A→C=0。初始允许 1 到 4 次命中。若查对角格 CC，回答 2 时可达 {2,4}，最坏宽度为 2。若改查 BB，回答 0 时可达 {1,2}，回答 1 时只能为 4，最坏宽度降至 1。唯一最优选择是 BB。[完整输出](evidence/counterexample.json)

## 追加实验：已知一个结构零

正式普查完成后，另对原 784 对边际的每个单元分别指定一次零，共 7,056 种约束。1,134 种无解，3,087 个零格原已被边际确定，2,835 个零格实际缩小了可行表集合。2,835 种有效新增约束中，最优策略相对于最大对角格基线在 508 种中严格降低最坏宽度；用已知约束加强基线，改查实际可行计数跨度最大的对角格后，仍有 168 种严格改进。其余均同分。全部可行约束的见证、每格最坏风险、最左最坏回答及可行计数范围均与独立枚举逐项一致。[逐条件数据](evidence/structural.csv) · [计数汇总](evidence/structural_summary.json)

```sh
python -B structural.py /tmp/pairwise-structural
diff evidence/structural.csv /tmp/pairwise-structural/structural.csv
python -B run.py examples/large.json --audit
```

V3 将逐一枚举回答改为在凹宽度函数上二分查找，使每格对整数计数规模只需对数次取样。四亿份记录的合成示例给出确切结果，全部量均以整数或分数输出。[大计数输出](evidence/large.json) · [算法依据与解释边界](METHODS.md) · [版本和复验](STAGES.md)

批次 20261202-0c9c263bc407 · P04 · 项目负责人 /root/p04。
