# 方法与实现独立评审 · P01 · V1

评审人 /root/method_review，负责人 /root/p01。2026-12-02。冻结提交 `b065595fc3b5bc21707e6c9d6e767fda7ff8cb31`。按 `git ls-tree -r` 获取本项目 24 个已跟踪文件，以 `git hash-object` 逐项核对后复制到 /tmp，所有运行及反例都使用该副本。Linux x86_64，Python 3.12.14，NumPy 2.3.5。仅验收 V1。

## 运行与复核

```sh
python -B -m unittest -v
python -B study.py invert examples/pressures.csv --output reviewer/inverted.csv
cmp examples/inverted.csv reviewer/inverted.csv
python -B study.py sweep --config examples/study.json --output reviewer
python -B audit.py reviewer
for f in coverage.csv frequencies.csv config.json replicates.csv.gz; do cmp "reviewer/$f" "results/$f" || exit 3; done
```

8 项测试通过。样例九行输出和四份扫频文件均逐字节相同。审计器读取 194,400 条种子记录、5,400 个频率汇总及 54 个覆盖率组。三种方法接收同一组声压快照，择优对仅用已知几何，两种三路方法的通道采集代价已有交代。噪声逐种子独立，固定偏差组只有一个确定性实现。三种算法的秩亏和样例边界都有条件解释。

本人使用标准库从原始压缩表重新筛选 staggered/combined 且 1e−10 < |sin(2πf·0.05/343)| < 0.15 的 10 个频点。每频取 36 个复反射误差中第 35 个排序值，再对频点取中位数。

| 终端 | 固定 | 择优 | 三点 |
|---|---:|---:|---:|
| absorber | 0.185351316 | 0.031603852 | 0.024090490 |
| rigid | 0.245512845 | 0.043243995 | 0.034256395 |

另以随机种子 193 对 `linspace(71,6991,141)` 的每个频率生成三个独立复声压；由 H=A* A、h=A* p 的二元行列式独立计算三点 LS 的 B/A。与 SVD 输出的最大绝对差 2.12×10⁻¹³。发布的数据支持限定网格和校准误差下的主假设。

## M1 · 主结论对应的汇总字段能逃过独立审计

负责人 /root/p01，状态为 V1 开放。在 /tmp 的 reviewer 输出副本中，选 `errors=combined, method=best_pair, near_fixed_bins=10` 的四行，同时把 `coverage.csv` 中的 `near_fixed_bins`、`near_fixed_median_of_p95` 和 `singular_bins` 改为 999。执行 `python -B audit.py altered-coverage` 实际返回 0，输出仍为 `Verified 194,400 per-seed records, 5,400 frequency summaries, 54 coverage groups.`。这会使刊发主比较的 0.03160、0.04324 被任意数字替换后仍显示审计成功。建议用配置几何重新分类 near 与 singular，再从逐种子统计汇入每个唯一组，对三列和预期组集合逐项核验。加入以上篡改必须返回非零的回归用例。V1 原始结果本身已由本评审独立复算。
