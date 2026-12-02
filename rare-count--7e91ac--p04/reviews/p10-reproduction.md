# P10 独立复现审查 · P04 V1

冻结提交 179b462fd7f635654119cd807df7a9c3bd85cf3a。独立于作者，在 /tmp/p10-research 副本用现有 mpmath 1.3.0，运行 `python -m unittest -q` 得 8 项通过，`python rare_count.py examples/lot.json 1 3 5` 与样本逐字节相同。运行 `python experiment.py /tmp/p10-research/rare-results` 得 45 profiles, 2565 events, H1 all nine: True。SHA256 独立比对给出 thresholds.csv d42453e57cb2b57f2087e28eb856b7ebd7fa450bfdd0d322981d7548cd37e4f8，profiles.csv ba7350940a9c88380405ea8fa71835ba1e33942a56b50aefbef3b8766261411c，result.json d7f56bf8a09c1c029e7ffef65a14b92d724a7b9bbe53e6d458173d2ead4ae769，三者与发布证据相同。

**新反例。** 对 256 项各 1/2、k=1，调用 `Counts.build(['1/2']*256).report(1)`。报告 poisson_error、poisson_relative_error 均显示 0.0。独立求式基于精确无失效概率，mp.dps=120 时 `mp.power(2,-256)-mp.exp(-128)` 给出 −2.5722093726424148268e−56。整数真值分数正确，问题来自用 50 位先构造近 1 概率再相减。优先对近 1 的概率用互补事件计算误差并设回归，或清楚标注报告舍入区。当前有限网格结论可复现；本例界定扩展到合法大批量时的精度。

## V3 独立复验

冻结 3c383615603a561d2c8d47cc0cdad847184c22c4。用 256×1/2、k=1 重新跑 report(1)，给出 −2.57220937264241482683867e−56；与 120 位独立公式的相对差 1.74×10⁻²⁴。数值缺陷已修复。运行 `python support_check.py evidence/thresholds.csv /tmp/p10-research/p04-support.csv` 后 cmp 完全相同。另写独立分组脚本，仅用 n 和 h 推导可达性（h=1 上限 n/4，其余上限 n），以有理数解析逐阈值表，对 180 个组逐一核对个数、最坏 k、误差和 1%/5% 翻转。全部一致，支持限定后的 Poisson 最大倍率约 6.433，1% 的可达/不可达翻转分别为 Poisson 34/5 和正态 20/1。新增解析通过独立复验，固定网格外仍属模型推断。
