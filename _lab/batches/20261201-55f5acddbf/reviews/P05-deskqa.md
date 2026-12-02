# P05 · LogStride · 独立交付审查

任务 20261201-55f5acddbf-P05。审查者 deskqa 独立于作者。在 Linux、CPython 3.12.14 上从提交 `af5126e7eea30f0f1869d3bb04a95d8fc14e407e` 单独解出项目树 `6a5ab19b34c253b20a67fa3f8338e844b19a0912`。审查未改动产品。结论为 V1 的顺序井段和空码定位通过实测，乱序井段的整行缺测结论须修订。

## 接收与回交实测

对下表每个文件执行 `python -B logstride.py INPUT --json --out NEW_DIRECTORY`，另用 Python 的 json、csv 和 hashlib 重开三个文件。标准输出 JSON 与落盘 JSON 完全一致，报告 SHA-256 与对应输入字节一致。执行 `python -B -m unittest -v` 得 8/8 通过。

| 输入 | 样本数 | 空读数 / 缺测段 | 深度事件 |
|---|---:|---:|---|
| 自制 intake.las | 8 | 6 / 4 | 101→102 ft，1 个步长位置 |
| 上游 lasio 折行教学例 | 2 | 8 / 4 | 末深 909.875 m 与表头不符 |
| KGS 实测井档摘录 1001178549 | 5 | 75 / 15 | 0 |
| 审查构造的交错序列 | 4 | 0 / 0 | 两次 depth_gap，一次 reversed_depth |

折行教学例的 missing.csv 第 2 列 DT 区间从 910 到 909.875 m，深度原行 60/66，读数原行 61/67。另行用 lasio 0.32 的 `lasio.read(path, null_policy="strict")` 对两份上游输入逐列求 NaN 数。教学例为 2×36，在一基列 2、13、14、16 各见两个空值。KGS 为 5×27，深度数组为 [1783.5,1783.75,1784,1784.25,1784.5]，列 2–14、26、27 各五个空值，共 75。两份哈希分别为 `4507d080833ef0447459202f7ab66dd6d14922bd79422c2cc308f81c2ad91da4`、`f4c364a7f7bd4b8429ef0961741efcd61402e2ef7267f6c2005dacb805d6527c`。KGS 原文含 1999-03-04 更新和第三方权利声明，以散列及统计复核。lasio 文档支持空码策略和同名曲线的独立解释；按列定位原始行是本工具额外提供的交付信息。[lasio 文档](https://lasio.readthedocs.io/en/latest/data-section.html) · [KGS 样本固定版本](https://github.com/kinverarity1/lasio/blob/fbbe9dd64e0168e4ad02166e4cf2485e3d705602/tests/examples/1001178549.las)

将 intake 第 14 行从三字段缩为两字段，返回 2 并打印原行、实际 2 和期望 3。重复写入上述已有输出目录返回 2，原始 JSON 仍能重开。

## 交错序列会产生两次看似缺失的整行

**中等，P05 数据核查负责人。** 复制 intake 的原表头，将 STOP 改为 101.5，保留 STRT=100 和 STEP=0.5。在原第 14 行起放入以下数据，命令同上。

```text
100   20 8
101   20 8
100.5 20 8
101.5 20 8
```

diagnostics.csv 第 15 行事件是 depth_gap(100→101, skipped_steps=1)，第 16 行是逆序，第 17 行是 depth_gap(100.5→101.5, skipped_steps=1)。lasio 读回全部四个规定深度。实际缺失深度数为零。当前算法在 logstride.py 的 depth_issue 中计算相邻行步差，数值作为局部跳步是准确的；单据缺少全文件核对，资料员据此向供应商追索 100.5 或 101 ft 会找错问题。建议保留原行顺序及逆序证据，给局部跨步和全文件缺位独立命名、计量。验收例还应保留原 intake 里真正缺失的 101.5 ft。未做大规模井库吞吐或人员耗时试验。

## V3 独立复验及判定

从提交 `93b5281a13d297ec10ce1d1dc149197dae000156` 重新解出树 `249582a38c22982ffdd1cb5c3623d1d05ff14586`。CPython 3.12.14 下 `python -B -m unittest -v` 得 11/11 通过。对 V1 原始交错深度文件执行 `python logstride.py interleaved.las --require 2 3 --json --out ticket`，原 15、17 行的两次局部跳步和第 16 行的逆序仍可定位。grid_coverage 给出 expected=4、observed=4、absent=0、absent_ranges=[]，联合可用段分成四个单点。**原缺失整行歧义已关闭。**

同一 CLI 对 intake.las 给出预期 9、实到 8，全文件仅缺 101.5 ft。重开 usable.csv，GR、CAL 同时可用的位置只有 103–104 ft，共 3 点，跨度 1 ft，对应 19–21 行。折行教学例有 5 个声明位置、实到 2，缺 909.75 至 909.5 m 的 3 个位置，所选两曲线的可用段为空。KGS 实测摘录有 5/5 个位置，所选两曲线可用段也为空。以上四次重开的 JSON 均与标准输出相等，散列与原件相等。将深度列 1 当作测量列传给 --require，CLI 退出 2 并指出允许列为 2–3。准予此树在固定网格、联合曲线以及已说明的变步长边界内交付。
