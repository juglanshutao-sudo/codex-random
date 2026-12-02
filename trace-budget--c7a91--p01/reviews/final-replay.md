# P01 最终独立复现与反例审查

项目 `20261202-c7a91-P01`，审查任务 `/root/review_replay`，冻结提交 `9f7e528ae025ca710cda368110aab334dd8a01bf`。用 `git ls-tree -r` 及 `git hash-object` 逐项验证版本后，在新的独立临时目录从头运行。运行时为 Python 3.12.14、NumPy 2.3.5、Matplotlib 3.10.8；需要 SciPy 的项目使用 1.17.0。

```sh
python -m unittest -q
python run.py --out ../p1-main
python run.py --out ../p1-grid --seed 601193 --trials 768 --bootstrap 20000 --spikes 4 4.5 5 5.5 6 7 8 12 16
python grid_report.py ../p1-grid/summary.json
python run.py --out ../p1-budget96 --budget 96 --spikes 0.25 4 16 256 --trials 128 --bootstrap 1000
```

9 项测试通过。对照 `evidence/main/` 和 `evidence/crossover-grid/`，主表 3,072 行、新网格 6,912 行除计时字段全部逐值相同；两份汇总的非计时字段相同，两张图逐字节相同。`run.py` 在预注册条件下报告弱端点区间 [11.96938, 14.54540]、强端点 [0.011606, 0.014077]，再次满足 1.25 和 0.75 的冻结门槛。

另用 `OPENBLAS_NUM_THREADS=3` 预先载入 NumPy 并执行矩阵乘法，默认实验参数在外层探测到 OpenBLAS 3 线程，`run.registered(args)` 返回 False；在与 `write_run` 一致的 `threadpool_limits(limits=1,user_api="blas")` 范围内实测 1 线程并返回 True。96 次预算再跑 512 行，s=4 区间 [0.98657, 1.48887] 跨过 1，与审查要求的文字修订一致。

在新种子上，按 `docs/grid-plan.json` 以 20,000 次配对重抽及九个水平的 Bonferroni 调整，s=4 和 5.5 的同时区间分别为 [1.05674, 1.29915]、[0.77925, 0.95796]。4.5 和 5 无法区分排序。网格工具返回最近的异号已采样对 [4,5.5]，符合区间证据所允许的范围。对连续曲线的单调性与唯一交点仍无证据。

**验收：通过。** 限于项目给定的子空间分布、预算、采样强度与区间定义。
