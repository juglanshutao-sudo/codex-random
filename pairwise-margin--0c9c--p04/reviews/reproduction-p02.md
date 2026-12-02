# P02 独立复现与反例审查

审查人 P02，未参与 P04 开发。冻结 V1 由批次标记 ac398af 指定；我实际读取 /tmp/0c9-p04/frozen-v1 并校验其中 evidence/v1.sha256 的九个文件。CPython 3.12.14，Linux。只在 reviews 中新增审查资料。

## 独立复跑

```sh
cd /tmp/0c9-p04/frozen-v1
sha256sum -c evidence/v1.sha256
python -B experiment.py /tmp/0c9-p02/p04-replay
cmp evidence/census.csv /tmp/0c9-p02/p04-replay/census.csv
cmp evidence/summary.json /tmp/0c9-p02/p04-replay/summary.json
python -B run.py examples/desk.json --audit > /tmp/0c9-p02/p04-demo.json
cmp evidence/demo.json /tmp/0c9-p02/p04-demo.json
```

九项哈希一致；三个 cmp 退出值皆为 0。独立复跑得到 3,003 张表、784 对边际、7,056 候选；625 对不唯一，225 对可用一次查询唯一确定。原方案范围内严格优于基线的组数为零。

## 独立挑战

从项目目录运行 `python -B reviews/reproduce_p02.py .`。该审查脚本以带重复组合生成表，独立于作者的递归分配枚举。它覆盖 N=4、K=3、六个边际分量均正且任一格被限为零的全部 **81** 组。端点、见证、729 个候选宽度全部与枚举相符。另造两个行节点同时只连同一列的 Hall 容量障碍，正确报剩余流量 1；单标签 N=7 正确返回 κ=null。

**重要范围反例（研究深化，中优先级）**。真实与预测边际均 (1,1,2)，限制 A→C=0，四张可行表。最大对角基线为 C→C，其最坏宽度为 2；唯一最优候选 B→B 的最坏宽度为 1。V1 对既有结论的限定准确，但是使用者还缺一份可直接运行的、说明“何时最优选格有额外价值”的输入及其可读见证。建议 P04 在深化中加入这个实际反例或同等例，保留原预定普查和结论，分别展示基线与最优在其最坏回答下能达到的两个正确数；复验用命令同上。当前数值实现与预定结论通过本次复现，深化后的额外覆盖待复验。

## V3 独立复验

2026-12-02，37435e3。二十项 v3.sha256 均一致。用 V3 重新运行上文的审查枚举，81 组 729 个候选再次吻合；用 `python -B run.py examples/structural-counterexample.json --audit` 得到的输出与 evidence/counterexample.json 逐字节一致，四张表直接验证 CC=2 可达 {2,4}、BB=0 可达 {1,2}、BB=1 只可达 4。基线最坏宽度 2，唯一最优 BB 最坏宽度 1。重新运行 experiment.py，预定 784 对结果一致；执行 structural.py 后两个新产物与保存结果逐字节一致。原结论与结果揭晓后拓展的结构零研究已明确区分。本次复现与反例审查的改进项关闭，通过。
