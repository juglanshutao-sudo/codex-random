# P03 正反读数台｜独立方法评审乙

评审者为 `/root/research_method`，未参与本项目的选题、实现或作者测试。初审版本为 `24d3793c3affd901839f9562e5f8dbc12ca9acc5`，执行日期为 2026-12-01 UTC。以下复验代码由评审者编写。

**评审结论：通过。** 9 个条件的 27 个方法结果均重现。以最小范数 SVD 独立求解三项线性约束并重建配对样本，162 个理论与样本指标的最大偏离为 1.33×10⁻¹⁴。2fda9ab479b96b1b97dca4c03ba0ac5eeaca47dd 已将两个斜率分界限定于 q=0 的线性漂移，并补充可复算的顺序反转例。

## 分配、比较与外推

预登记先于主要采样，规定种子 4107、每个有噪条件一万组、每组四次独立高斯读数，无噪条件只需一次。三方法在同一条件使用相同记录时刻、相同噪声向量，但 ABAB 和 ABBA 的极性不同，模拟器为二者分别构造反事实测量。两次换向、三次换向带来的硬件开关时间及过渡响应并未建模；四读数预算可公平比较指定模型的误差。配对噪声也跨条件复用，27 行通过不能解作 27 个独立的重复确认。

评审独立从预设种子复原噪声矩阵，直接解 Σws=1、Σw=0、Σwt=0 的最小范数约束，另算均值、无偏样本方差和以 V=10 为目标的 MSE。按理论标准误标准化，有噪条件最大均值偏差 1.8999，最大方差偏差 1.8824，均小于预设 4。固定首尾 3 秒的 19 点扫描与闭式关系最大差 7.43×10⁻¹⁴；这项对照排除了把末点延后时总观察窗同时变长的混杂。条件表、原始摘录、扫描表与汇总均逐字节复现。

**发现及处理。** 末次迟到且 q=0 时，有漂移斜率 1 的经验 MSE 为等权 0.31743、校正 0.25722 µV²；斜率为零时为 0.25018、0.25722 µV²。原文的单一斜率阈值若推广到二次项，排序可以逆转。对 a=1、q=−1/11、σ=1 的修订反例，SVD 结果为等权偏差 0、MSE 0.25，校正偏差 −0.1604278、MSE 0.283090022591。修订后从给定时间、模型和噪声推导的结论与模拟一致。

## 命令与原始输出

以下命令在 Bash 中执行，各段退出码均为 0。输出记录包含作者套件和另行构造的验证。复验使用 Python 3.12.14，涉及数组时使用 NumPy 2.3.5，稠密算子使用 SciPy 1.17.0。

### 固定提交的完整复跑

```bash
set -eu
cd /workspace/lab-review2/projects/*--p03
review_tmp=$(mktemp -d /workspace/lab-ops/reviews/P03/.method.XXXXXX)
trap 'rm -rf -- "$review_tmp"' EXIT
export PYTHONDONTWRITEBYTECODE=1 MPLCONFIGDIR="$review_tmp/mpl" XDG_CACHE_HOME="$review_tmp/cache" OPENBLAS_NUM_THREADS=1
git rev-parse HEAD
python -VV
python -m unittest -v
python exact_check.py
python drift.py experiment --out "$review_tmp/replay"
for f in conditions.csv readings.csv timing-sweep.csv summary.json; do cmp -- "evidence/$f" "$review_tmp/replay/$f" && sha256sum "evidence/$f"; done
```

```text
24d3793c3affd901839f9562e5f8dbc12ca9acc5
Python 3.12.14 (main, Aug 25 2026, 14:00:49) [Clang 22.1.3 ]
test_csv_and_cli (test_drift.DesignTests.test_csv_and_cli) ... ok
test_independent_exact_regression (test_drift.DesignTests.test_independent_exact_regression) ... ok
test_invalid_inputs (test_drift.DesignTests.test_invalid_inputs) ... ok
test_irregular_balanced_time_centroids (test_drift.DesignTests.test_irregular_balanced_time_centroids) ... ok
test_malformed_csv_rejected (test_drift.DesignTests.test_malformed_csv_rejected) ... ok
test_registered_linear_curvature_and_noise (test_drift.DesignTests.test_registered_linear_curvature_and_noise) ... ok
test_time_unit_and_origin (test_drift.DesignTests.test_time_unit_and_origin) ... ok
test_exact_scenario_correction_fails_on_curvature (test_study.StudyTests.test_exact_scenario_correction_fails_on_curvature) ... ok
test_example_trace_uses_same_innovations_for_all_methods (test_study.StudyTests.test_example_trace_uses_same_innovations_for_all_methods) ... ok
test_fixed_clock_window_and_crossover (test_study.StudyTests.test_fixed_clock_window_and_crossover) ... ok

----------------------------------------------------------------------
Ran 10 tests in 0.040s

OK
t = (0, 1, 2, 3) weights = 1/4, -1/4, -1/4, 1/4
linear moment = 0 quadratic moment = 1 variance factor = 1/4
t = (0, 1, 2, 4) weights = 21/68, -4/17, -9/34, 13/68
linear moment = 0 quadratic moment = 30/17 variance factor = 35/136
{
  "seed": 4107,
  "stochastic_repeats": 10000,
  "independent_readings_per_cycle": 4,
  "conditions": 9,
  "method_condition_rows": 27,
  "accepted_rows": 27,
  "generating_voltage_uv": 10.0,
  "offset_uv": 12.0,
  "noise_distribution": "independent standard Gaussian per reading; paired across methods",
  "reading_excerpt": "all four readings of first three trials (one for noiseless rows)"
}
8c9a48f0bdf00812c107ed8d43c688980684b12f7c84f1f80a503a7939e3513d  evidence/conditions.csv
6fad8459bd0d5ac873a3a96ee568bac31893f8810a7941e26a576d77c2d6ff01  evidence/readings.csv
fbd6bc067d1dfa831ca7dbff09bcb617f58ae05c9f6064d8ac19b89ac0422b99  evidence/timing-sweep.csv
f68a4dad31c1d95cf60071ee56d2472ef422938c1b216ada12aba1e4bb4d5ae1  evidence/summary.json
```

### 独立基线与反例

```bash
cd /workspace/lab-review2/projects/*--p03 && PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 python /workspace/lab-ops/reviews/P03/method_check.py
```

```text
reconstructed 27 x 6 metrics; max abs deviation 1.33e-14
max |z| of mean / sample variance on noisy conditions 1.8999 / 1.8824
19-point fixed-span analytic sweep max abs deviation 7.43e-14
late_linear_noise [('two_AB', 0.8245), ('ABBA', 0.31743), ('ABBA_clock', 0.25722)]
late_noise [('two_AB', 0.25664), ('ABBA', 0.25018), ('ABBA_clock', 0.25722)]
q=-1/11,slope=1,sigma=1 equal bias=0 MSE=0.25
q=-1/11,slope=1,sigma=1 clock bias=-0.160427807487 MSE=0.283090022591
```

### 后续提交复查

```bash
set -eu
cd /workspace/lab-review2
git show 2fda9ab:projects/drift-chopper--a77c75db--p03/README.md | tail -3
git diff --exit-code 24d3793 2fda9ab -- projects/drift-chopper--a77c75db--p03/drift.py projects/drift-chopper--a77c75db--p03/evidence/conditions.csv
echo 'estimator and conditions unchanged'
```

```text
### 曲率改变两法排序

在迟到布局中取 a=1 µV/s、q=−1/11 µV/s²、σ=1 µV。等权估计器的线性与二次泄漏恰好抵消，均方误差为 0.25 µV²。校正估计器的均方误差约为 0.28309002 µV²。比较任意曲率时，应分别计算两法的偏差平方与方差再相加。以上两个单一斜率阈值均以 q=0 为前提。
estimator and conditions unchanged
```
