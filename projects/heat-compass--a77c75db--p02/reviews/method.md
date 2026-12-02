# P02 热场罗盘｜独立方法评审乙

评审者为 `/root/research_method`，未参与本项目的选题、实现或作者测试。初审版本为 `24d3793c3affd901839f9562e5f8dbc12ca9acc5`，执行日期为 2026-12-01 UTC。以下复验代码由评审者编写。

**评审结论：数值研究通过，验收器缺口已修正并独立复验。** 固定提交的 76 个已填报收敛阶均正确。原检查器会接受虚假的隐式法阶数。修订提交 504c94970d97f205a1e3d0f11ab842ce50a6b3ae 能拒绝逐一修改的 116 个阶数单元，包括应留空的最粗网格。接受窗记录的归档时间在 aadfa7b 的迭代记录中已单独交代。

## 算子、对照与误差

108 个主条件比较同格点、同终时、同初值、同精度的四个推进器，等终时换网格时步数乘四。五点显式法在二维数组上实际推进。谱后向、五点后向、五点半离散指数允许分别检查时间和空间误差。整场 RMS 的分母排除常量背景。初始相同波长 (5,0) 与 (4,3) 的交换调谐对照控制了连续衰减率；主研究单模态、混合模态和高频稳定性分别回答不同问题。精度排名限于这些网格、步数和边界，未比较相同计算时间。

在 7×7 和 8×8 宽频随机场上，评审另建稠密周期邻接矩阵，用矩阵幂、线性求解、矩阵指数和显式 DFT 矩阵独立计算 7 步结果。包含奇偶网格及 r=0.26 的稳定界外条件，16 项末态的最大逐格误差为 1.45×10⁻¹⁵。重算 76 个相邻 RMS 比值得来的阶数，最大差为零。作者预期的轴向 r=1/6、对角 r=1/12 四阶，以及方向交换后退至二阶，得到整场实算与符号两个渠道支持。同一波长的附加对照每个配置只有两层网格，只提供一个阶数比，适宜用作对主实验的独立控制。

**发现及处理。** 原版 verify.py 对所有主条件检查相对 RMS，却只检查部分显式法阶数。把临时副本中轴向 fd-backward 的 N=48 阶数设为 99，验收仍返回 PASS。修订版对完整分组的相邻层重新计算阶数，正确报出应为 1.9967334897356328，退出码为 1；分别破坏主数据和旋转数据每一行均能被检出。原文件在破坏前、恢复后均通过。Git 中早期标量预测可独立追溯至 937eae9，四阶/二阶接受窗全文直到主实验后才入 Git；接受窗的事前时间仍依作者笔记，自身可复核的关系来自解析预测和二维实测。

## 命令与原始输出

以下命令在 Bash 中执行，各段退出码均为 0。输出记录包含作者套件和另行构造的验证。复验使用 Python 3.12.14，涉及数组时使用 NumPy 2.3.5，稠密算子使用 SciPy 1.17.0。

### 固定提交的完整复跑

```bash
set -eu
cd /workspace/lab-review2/projects/*--p02
review_tmp=$(mktemp -d /workspace/lab-ops/reviews/P02/.method.XXXXXX)
trap 'rm -rf -- "$review_tmp"' EXIT
export PYTHONDONTWRITEBYTECODE=1 MPLCONFIGDIR="$review_tmp/mpl" XDG_CACHE_HOME="$review_tmp/cache" OPENBLAS_NUM_THREADS=1
git rev-parse HEAD
python -VV
python -m unittest -v
python heat_compass.py study --output "$review_tmp/replay"
python verify.py "$review_tmp/replay"
for f in convergence.csv equal_radius.csv stability.csv; do cmp -- "results/$f" "$review_tmp/replay/$f" && sha256sum "results/$f"; done
```

```text
24d3793c3affd901839f9562e5f8dbc12ca9acc5
Python 3.12.14 (main, Aug 25 2026, 14:00:49) [Clang 22.1.3 ]
test_ambiguous_cosine_superposition_is_rejected (test_heat.HeatTests.test_ambiguous_cosine_superposition_is_rejected) ... ok
test_each_method_preserves_random_mean (test_heat.HeatTests.test_each_method_preserves_random_mean) ... ok
test_independent_amplification_of_oblique_mode (test_heat.HeatTests.test_independent_amplification_of_oblique_mode) ... ok
test_mixed_field_detects_untuned_direction (test_heat.HeatTests.test_mixed_field_detects_untuned_direction) ... ok
test_nyquist_growth_at_and_beyond_boundary (test_heat.HeatTests.test_nyquist_growth_at_and_beyond_boundary) ... ok
test_one_stencil_step_wraps_both_axes (test_heat.HeatTests.test_one_stencil_step_wraps_both_axes) ... ok
test_ratio_and_rotations (test_heat.HeatTests.test_ratio_and_rotations) ... ok
test_zero_mode_ratio_and_aliased_mode_rejected (test_heat.HeatTests.test_zero_mode_ratio_and_aliased_mode_rejected) ... ok

----------------------------------------------------------------------
Ran 8 tests in 0.046s

OK
108 convergence cases, 8 rotation cases, 1458 stability observations
PASS: 108 matched Fourier references, 8 rotation cases, 1458 signed stability records
242dc8de1f4308613e073d1ebdbf9aa0fa3ca41044baae1c315dd480ccd2e8f3  results/convergence.csv
da64ee4b9418c1e059b76d21d1570636f20ccb64c36012c4901615e28e5de34c  results/equal_radius.csv
0fd4b77dd925f0410bb3e3eb0d3c11e0ca2b3ebc49747f482680bacfbb5aae7f  results/stability.csv
```

### 独立基线与反例

```bash
cd /workspace/lab-review2/projects/*--p02 && PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 python /workspace/lab-ops/reviews/P02/method_check.py
```

```text
dense operator comparisons 16 maximum pointwise errors {'fd-forward': 2.7755575615628914e-16, 'spectral-backward': 1.4432899320127035e-15, 'fd-backward': 1.2212453270876722e-15, 'fd-exact-time': 5.551115123125783e-16}
adjacent-grid orders independently re-derived 76 max discrepancy 0
PASS: 108 matched Fourier references, 8 rotation cases, 1458 signed stability records
validator accepted intentionally corrupted fd-backward N=48 order=99
```

### 后续提交复查

```bash
set -eu
cd /workspace/lab-review2
revision=504c94970d97f205a1e3d0f11ab842ce50a6b3ae
review_tmp=$(mktemp -d /workspace/lab-ops/reviews/P02/.revision.XXXXXX)
trap 'rm -rf -- "$review_tmp"' EXIT
git archive "$revision" projects/heat-compass--a77c75db--p02 | tar -x -C "$review_tmp"
cd "$review_tmp"/projects/*--p02
PYTHONDONTWRITEBYTECODE=1 python /workspace/lab-ops/reviews/P02/method_orders.py
git -C /workspace/lab-review2 show aadfa7b:projects/heat-compass--a77c75db--p02/ITERATIONS.md | tail -4
```

```text
PASS: 108 matched Fourier references, 8 rotation cases, 1458 signed stability records
mutated fd-backward N=48 CLI exit code 1
FAIL: axis/fd-backward/0.041666666666666664/N=48 fitted order: got 99, expected 1.9967334897356328
rejected all 116 separate one-cell order corruptions, including blank coarsest cells
PASS: 108 matched Fourier references, 8 rotation cases, 1458 signed stability records

### 预检记录的归档时间

负责人在选题预研时保存了方向交换、四阶/二阶接受窗与标量预测的原始笔记。为便于读者核对现将本地原文件归档到 [preflight.md](../results/preflight.md)。Git 中可独立核实 937eae9 的标量程序与结果早于 7f59b56 的二维数组实验。含完整接受窗的这份文字在主实验后才加入 Git，无法从 Git 历史单独证明文字的预先冻结时刻。独立复验以实际数组、解析误差和方向互换为依据。
```
