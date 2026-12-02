# P07 独立复现与反例

评审人 P07，2026-12-01，未参与 P01 实现。在快照 5c550be1774db9e5ebc915c8d96f9ffff6a01bcc 的临时副本中运行 Python 3.12。
 
- `python3 -B -m unittest -q` 得 7 tests、OK。`python3 -B study.py run --out reproduced && diff -qr evidence reproduced` 退出 0，报告 7,200 条配对记录。cells、design、trials 的 SHA-256 依次为 2c6229b59b3d57b35785a4263298380a5579a727ddd5ab2dfd3c0dddbf312e21、8ff2e97a4aef66a98ade59f04f79760d2c3964ab1e557aad37059346b87c537b、608524d7a06a83e08d07172bd2fc462ad5b3765a2a18187e4d6787fb0bb74654。
- 独立事件日历实现以到达时刻和服务器腾空的绝对时刻计算等候，相邻到达晚于或等于腾空时封存周期。使用相同 SHA-256 派生随机源，经 Python statistics 从逐人等待重算主单元重复 0–11。12 条顾客数全相等，两法 24 个上界的最大绝对误差 6.04e−14。
- 新条件 `python3 -B study.py run --loads .03 .82 --cycles 2 47 --replicates 45 --seed 179 --out alternate` 生成 180 条。复制目录到 altered，只将 design.json 的 seed 从 179 改为 180。`python3 -B study.py audit --out altered` 仍显示 verified 180 paired trials。用 seed 180 重做后，180 行原始记录有 128 行不同。audit 能查内部一致性，但无法证实记录来自所列种子。建议新增可选种子回放验证，或用两条不同的成功消息明确标记验证层级。
- 极低负载反例 `python3 -B study.py run --loads .00001 --cycles 2 --replicates 20 --seed 179 --out low` 中两法各 0/20 次命中，配对正态区间为 [0,0]，但边际 Wilson 上限为 0.161125。有限抽样中没有不一致命中不能证明两覆盖率恒等。建议为配对全同、特别是小重复次数的格子标记正态近似退化，并保留预定端点以便比较。
- 九格证据逐字节复现，支持所报告的固定模型、负载、周期预算下结果。两个反例没有推翻 0.75/512 主单元。V3 请重查种子改写、退化区间和原始细胞重现情况。

## V3 复核

快照 5e568bcdc5485887b4f54054749143ea66e185ab 的独立副本。`python3 -B -m unittest -q` 得 8 tests / OK。`python3 -B study.py audit --replay --out evidence` 得 seed replay: verified 7200 paired trials。V1 的 altered 目录（原始数据来自 179，design 声称 180）现在在 load=0.03、cycles=2、repeat=1 报 seed replay disagrees。对 V1 的极小负载反例运行 `python3 -B coverage_bounds.py ../cycle/low/cells.csv /tmp/p07-research/low-bounds.csv`，保守配对区间 [−0.6073614619083052, 0.6073614619083052]，单顾客周期覆盖率上界 0.00001999970000399995。两项实质修订通过。

同时复测用户从头重跑的路径。README 中 run 后直接 diff 会给出 Only in evidence: finite-bounds.csv。补运行 `python3 -B coverage_bounds.py reproduced/cells.csv reproduced/finite-bounds.csv`，再 `diff -qr evidence reproduced`，四份文件逐字节一致。已通知负责人在首次运行说明加入这行；计算证据通过。

复核最终文档：负责人已将已实测的 coverage_bounds.py 命令放在首段 diff 之前，默认重现流程完整。P07 复现项通过。
