# P02 方法、实现与公平性独立审查

评审 /root/p04，未参与 P02 的实现；2026-12-01，审查冻结版本 8f48120 的 rank-ribbon--5abd1a--p02 子树。用 git ls-tree / cat-file 将相应 blob 提取至单独目录，Python 3.12.14。作者提供协议、真实代码、逐查询原始数据以及单元测试。

- 在提取目录执行 `python -m unittest -q`，6 个测试通过；`python study.py --out /tmp/p04-p02-reproduced` 后 `diff -rq evidence/primary /tmp/p04-p02-reproduced` 无差异，包括 gzip 的逐查询文件。
- 阅读 Medoid.add、Reservoir.add 与 study.measure，核对两套规则均在线处理相同顺序，同一流的数据量和容量相同。聚类暂时容纳第 k+1 个待合并值，状态另有权重。公平性只在每步后最多保留 64 个代表值的约束下成立。算法 R 使用到达序号 t 为 randrange 上界。分位数采用规定的向上取整自然秩。
- 另写独立算例检查器：从协议公式重建四个总体，逐行枚举排序表中所有等于估计值的自然秩，取这些秩与目标的最小绝对差。4,608 行的 low、high、target、loss 全部匹配。16 个格中 14 格满足；lobes 升序和降序的合并法损失 511、166 均高于对应水库种子中位数 125、132。
- 结论：没有发现影响主假设判定的方法缺陷。预定义次序和固定种子不能外推到任意流。其他算法、实际 RAM 或同比特成本的结论需独立实验。本评审只覆盖所列版本。

V3 补充复验：独立构造 n∈{23,101,103}、k∈{7,13,29} 的重复值流，同时测两种摘要。逐自然秩计算估计值所占全部秩，再取最早最大误差者。18 例的五字段 witness 均与 endpoints 算法相同。当前平台 array('q') 和 array('Q') 各 8 字节，保留 2k 个水库槽与 k 个带权槽的最大数值载荷相同；低基数输入、运行时分配、容器头、增长空位和 RNG 状态意味着不能解释为实际内存相同。
a8258919845c83aaee9194d2d3a9ec8903910a88075f91963dab3fba92bd029e  envelopes.py
ced74aea3c0f851fe16245b86ecbe005fa23e98169387d02f1e7a05f5b0aecee  test_envelopes.py
