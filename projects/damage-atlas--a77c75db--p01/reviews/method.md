# P01 重绘面积实验｜独立方法评审乙

评审者为 `/root/research_method`，未参与本项目的选题、实现或作者测试。初审版本为 `24d3793c3affd901839f9562e5f8dbc12ca9acc5`，执行日期为 2026-12-01 UTC。以下复验代码由评审者编写。

**评审结论：通过。** 原顺序下，贪心成本至少高出最优成本 5% 的条件有 7/320，预登记要求至少 32 个。7 个条件只涉及 5 帧。按固定规则改变平手顺序会改变频数，三个顺序都支持主假设未达阈值的结论。2fda9ab479b96b1b97dca4c03ba0ac5eeaca47dd 已补充这项敏感性，数字均经独立核实。

## 数据、基线与误差

同一批 64 个随机种子各给出六个互异像素，在 5 个设置成本下分别应用四种策略。六个人工诊断几何另列，主样本没有混入定向搜索得到的反例。单位是帧与设置成本组合，按帧计算只有 64 个独立生成的输入。同一帧在五个 λ 下重复使用，不能把 320 当作独立试验做二项检验。预登记以固定样本上的条件数作为描述性判据，对这个目的成立。

复跑实验生成 70 帧、1,400 行策略记录，三个原始文件逐字节相同。评审脚本从最细分区出发，不断合并任意两组并去重，独立枚举六元素的全部 203 种和八元素的全部 4,140 种分区。逐项用离散像素集合核对 dirty、clean、repeat、fill，核对所有输出框成员、成本、最少框数平手及贪心的每一步选择。四像素诊断例在 λ=24 下的最优和贪心成本分别为 68、79。

**发现及处理。** 倒置输入得到 5/320，按坐标排序得到 6/320，各有相同的几何、设置代价和精确最优值。两种变换合计有 7 个主条件的贪心总成本发生变化。修订说明点明输入索引参与平手选择。模型按矩形设置次数和像素填充数计费，用这个研究估计硬件耗时仍需单独测量每个区域的开销。

## 命令与原始输出

以下命令在 Bash 中执行，各段退出码均为 0。输出记录包含作者套件和另行构造的验证。复验使用 Python 3.12.14，涉及数组时使用 NumPy 2.3.5，稠密算子使用 SciPy 1.17.0。

### 固定提交的完整复跑

```bash
set -eu
cd /workspace/lab-review2/projects/*--p01
review_tmp=$(mktemp -d /workspace/lab-ops/reviews/P01/.method.XXXXXX)
trap 'rm -rf -- "$review_tmp"' EXIT
export PYTHONDONTWRITEBYTECODE=1 MPLCONFIGDIR="$review_tmp/mpl" OPENBLAS_NUM_THREADS=1
git rev-parse HEAD
python -VV
python -m unittest -v
python oracle.py
python experiment.py --out "$review_tmp/replay"
for f in frames.json conditions.csv summary.json; do cmp -- "evidence/$f" "$review_tmp/replay/$f" && sha256sum "evidence/$f"; done
```

```text
24d3793c3affd901839f9562e5f8dbc12ca9acc5
Python 3.12.14 (main, Aug 25 2026, 14:00:49) [Clang 22.1.3 ]
test_cli (test_damage.DamageTests.test_cli) ... ok
test_counterexample (test_damage.DamageTests.test_counterexample) ... ok
test_coverage_and_cost (test_damage.DamageTests.test_coverage_and_cost) ... ok
test_empty_duplicate_negative_and_big_coordinates (test_damage.DamageTests.test_empty_duplicate_negative_and_big_coordinates) ... ok
test_frontier_by_explicit_partition_enumeration (test_damage.DamageTests.test_frontier_by_explicit_partition_enumeration) ... ok
test_frontier_can_skip_a_region_count_at_fractional_break (test_damage.DamageTests.test_frontier_can_skip_a_region_count_at_fractional_break) ... ok
test_invalid_input (test_damage.DamageTests.test_invalid_input) ... ok
test_rational_intervals (test_damage.DamageTests.test_rational_intervals) ... ok
test_trajectory_and_stdin_error (test_damage.DamageTests.test_trajectory_and_stdin_error) ... ok
test_union_by_distinct_grid_pixels (test_damage.DamageTests.test_union_by_distinct_grid_pixels) ... ok

----------------------------------------------------------------------
Ran 10 tests in 0.189s

OK
Four unit rectangles; per-region penalty = 24
 68 AD/BC
 79 AB/CD
 81 AB/C/D
 82 AD/B/C
 86 A/BC/D
 88 ABCD
 97 ABC/D
 98 A/B/CD
100 A/B/C/D
105 ABD/C
113 A/BCD
113 ACD/B
122 AC/B/D
130 A/BD/C
152 AC/BD
70 frames, 1400 strategy rows, all fixed-count optima checked.
Main: 7/320 conditions at or above 5% gap; threshold 32; supported=False.
c94feec290e1b10c9a47c558853c16ead227ed7dab02c55ee7c3cae690686f70  evidence/frames.json
088b43ce0e5fe32eeffa0296aa429e397217133a836ba589d349f2ac149ca1da  evidence/conditions.csv
9bfb9239307cd1abed41909db0210a55982375b892ccc7f0c0a90b25f98eac1c  evidence/summary.json
```

### 独立基线与反例

```bash
cd /workspace/lab-review2/projects/*--p01 && PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 python /workspace/lab-ops/reviews/P01/method_check.py
```

```text
frames 70 rows 1400 partitions at n=6,8 203 4140
5% hits / 320 by tie ordering {'recorded': 7, 'reversed': 5, 'sorted_xy': 6}
main frame/penalty pairs with changed greedy cost under either reordering 7
distinct hit frames ['seed-08', 'seed-23', 'seed-28', 'seed-44', 'seed-62'] cases exactly at 5% 0
```

### 后续提交复查

```bash
set -eu
cd /workspace/lab-review2
git show 2fda9ab:projects/damage-atlas--a77c75db--p01/README.md | tail -3
git diff --exit-code 24d3793 2fda9ab -- projects/damage-atlas--a77c75db--p01/damage.py projects/damage-atlas--a77c75db--p01/evidence/conditions.csv
echo 'solver and conditions unchanged'
```

```text
### 等价合并如何打破平手

独立复核保留相同的 64 帧几何与五个成本取值，只改变六个输入矩形的排列。按原顺序超过 5% 的 7 个条件来自 5 个不同帧。颠倒输入顺序时满足者为 5/320，改按坐标排序时为 6/320。三种顺序均低于预设的 32 个条件；具体频数依赖贪心候选代价相等时的选择顺序。
solver and conditions unchanged
```
