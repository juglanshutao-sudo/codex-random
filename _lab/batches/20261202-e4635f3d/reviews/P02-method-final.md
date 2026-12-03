# P02 方法终验 · 通过

独立评审 `/root/method`。终验冻结 `8ae39c709dcd681615b0f52f3f6388aad7f0b200`，项目树 `3aad225416181025fc7de3ec667bddd65da79e40`，核对 35 个文件 blob，复制到 `/tmp/e463-method/final`，重新编译 C99 内核。使用 CPython 3.12.14、NumPy 2.3.5、SciPy 1.17.0、Linux x86_64。没有改动产品。

**两个分析入口反例均已关闭。** 运行 `python experiment.py run --sizes 4 --temperatures 4.5 --seeds 2 --warm 64 --blocks 1024 --seed 12 --out cal` 后执行 `python analyze.py cal --out result`，枚举偏差 z=−4.078688 的行仍在，Markdown 正确标出 1/4 项校准越界，分析命令退出 2。另跑同温度、3 链、`--warm 64 --blocks 512 --seed 30075` 并分析。半链只保留宽 32 的 8 批，全链保留宽 32 的 16 批与宽 64 的 8 批。六行两种观测的区间均有限，单批方差、NaN 与自由度警告均已消失。

**独立复核 V3 长链。** 重新执行 `python experiment.py run --sizes 24 --temperatures tc --seeds 12 --warm 8192 --blocks 32768 --seed 746419 --out long`。两方法的 24 条链，所有生产块中的七个整数字段与冻结档案逐项相等。直接读入新生成的 `blocks.npz`，由每链的 `sum_absM`、`sum_M2`、实际槽位数计算每批均值、边际方差和槽位/ESS，用独立的 SciPy `ttest_ind(equal_var=False).confidence_interval()` 在 log 成本上计算跨链 Welch 区间后取指数。

| 批宽 | 独立重算 Wolff/Metropolis ESS 效率比 | 逐格近似 95% 区间 |
|---:|---:|---:|
| 512 | 55.03870 | 47.60286–63.63607 |
| 1024 | 64.63351 | 52.23077–79.98140 |
| 2048 | 60.45460 | 46.20498–79.09880 |

`python budget.py --size 24 --temperature tc --observable abs_m --budget 1000000` 正常选择长链与主批宽 1024。直接算出的两方法产率为每百万槽位 2.58512 和 167.08533，与界面取整值 2.59 和 167.09 相符。初审额外种子用跨链均值估得约 62.37 倍，方向与尺度均相容。新结果覆盖所测有限格点和生产阶段的槽位预算。不确定区间按固定批宽和有限种子计算，不能合并初态、剩余慢相关或硬件开销；README 已给出批宽敏感性并将预热单列。此范围内通过，初审没有遗留的阻断项。
