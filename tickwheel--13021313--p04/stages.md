# 实验日志

| 轮次 | 要解决的问题与实际变更 | 证据和结果 | 待解问题 |
|---|---|---|---|
| V0 | 写出有序环形桶和跨一圈之后的最小桶头跳转。在同一物理槽混入相隔十圈的事件。 | `python3 evidence/v0.py` 输出 [v0.txt](evidence/v0.txt)，六项匹配手算次序，远跳一次。 | 因果重分桶和完整工作负载是否保持排序，是否降低指定开销。 |
| V1 | 加入纯 Python 二叉堆、独立 heapq 参照、稳定 ID、工作磁带、按已出队间隔调整桶宽、成本计数、完整排空比对、交错计时与可重绘的数字报告。 | `python3 -m unittest -v` 四项通过。`python3 tickwheel.py bench --out run-local` 的 24 条磁带 × 5 种配置通过完整重放，共 120 条计数记录、600 条计时记录。六条预设切换轨迹的相对探测数为 0.275–0.328。见 [CSV](evidence/full/counts.csv) 和 [环境](evidence/full/environment.json)。 | 待三位独立评审核查问题、方法、复现和反例。 |
