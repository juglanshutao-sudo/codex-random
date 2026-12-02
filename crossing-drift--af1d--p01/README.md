# Crossing Drift

When an oscillator reaches a threshold, a simulation estimates the event time from neighboring states. At the eighth upward crossing in this experiment, cubic interpolation reduced median timing error by more than four orders of magnitude on exact states. On a velocity-Verlet trajectory it changed the median error by less than 2% at both predeclared step sizes.

![Median timing error versus step size for three trajectories, and event detection near the oscillation peak](evidence/crossing-drift.png)

## Reproduce the experiment

From this directory, using Python 3.10 or later, run:

```sh
python3 crossing.py run --output /tmp/crossing-drift-results
python3 crossing.py trace --source verlet --phase-id 0 --step 0.0625
python3 -m unittest -v
```

The sweep, CSV trace and six core tests use the standard library. An additional root-solver comparison runs when SciPy is present. To regenerate the figure with Matplotlib, run:

```sh
python3 figure.py /tmp/crossing-drift-results/summary.csv /tmp/crossing-drift.png
```

The reference run used CPython 3.12.14 on Linux x86-64, SciPy 1.17.0 for the independent polynomial-root check and Matplotlib 3.10.8 for rendering. Repeated sweeps on the same runtime produce byte-identical tables. Floating-point results in their last few digits can vary across platforms.

## Read the results

Each row below compares event-time errors on the same 32 phases at the eighth crossing of position 0.35. The ratio divides the linear median absolute error by the cubic Hermite median absolute error.

| State source | Step | Linear / Hermite | Predeclared pass range |
| --- | ---: | ---: | ---: |
| Exact endpoints | 1/16 | 15,444 | ≥16 |
| Exact endpoints | 1/32 | 63,022 | ≥16 |
| Velocity Verlet | 1/16 | 0.986 | 0.5–2 |
| Velocity Verlet | 1/32 | 0.992 | 0.5–2 |

All 2,048 primary expected crossings (two trajectories × four steps × 32 phases × eight events) had exactly one bracket per locator. At step 1/16 on Verlet, the linear and Hermite mean signed errors were −0.00764 and −0.00776 time units, respectively. Both reported the event early. For RK4 at the same step, the median absolute errors were 0.000148 and 0.00000610. Least-squares slopes of log median absolute error against log step over the four steps were 1.98 and 3.93 for exact states, 2.00 and 2.00 for Verlet, and 2.06 and 4.01 for RK4 (linear then Hermite). These slopes describe this sweep. [Grouped results](evidence/results/summary.csv) · [Frozen primary criteria](PROTOCOL.md) · [Machine-readable verdict](evidence/results/verdict.json)

The Verlet recurrence advances its numerical phase by `2 asin(h/2)` per step while the physical phase advances by `h`. The difference accumulates over eight crossings. Improving the interpolation of that trajectory leaves its phase error in place. On exact samples, Hermite also uses the endpoint velocities, so its cubic interpolant has much smaller error at this transverse crossing. Velocities are already state components in all three trajectories. The experiment measures accuracy at a fixed step size and makes no runtime-speed comparison.

For the stress case, the oscillator crosses level 0.9999 twice close to the top of each cycle. Only 45% of upward crossings were bracketed at step 1/16. At 1/64 all 256 were detected. A more accurate solver inside a bracket cannot recover a missing bracket. These figures describe this deterministic phase grid on a smooth scalar event. The phase sample is a finite census and supports no probabilistic confidence interval.

## Inspect an individual event

The compressed [observations table](evidence/results/observations.csv.gz) contains one record per expected event and locator in the reference run. Each matched record includes phase, analytic time, estimate, signed error, left bracket time, step, and both endpoint positions and velocities. Missing events retain their analytic time and carry empty estimate fields. A duplicate produces one flagged row per detected event. The summary reports duplicate rows separately. The signed error is estimate minus analytic time. Time units use angular frequency one radian per unit.

The positive-time clock is derived from `asin(level) − phase + 2πk`. An upward bracket satisfies `q_left < level <= q_right` and is shared by both locators. The Hermite solver performs 52 bisections on the normalized step. Each estimate is matched to the nearest target within half a period; losing one event therefore leaves later event numbers intact. This matching policy assumes accumulated phase drift below half a cycle. Endpoint sign checks can miss within-step pairs and tangencies. The run covers nonstiff, unit-amplitude oscillation and known endpoint velocities. Exact-sample, RK4, and near-peak controls each address one assumption of the comparison.

Use `trace --source exact --level 0.9999` to inspect the missed crossings. The numerical methods, source capabilities and limitations of the comparison are recorded in the [protocol](PROTOCOL.md). The [V0 probe](evidence/v0.txt) isolates one bracket and the Verlet frequency shift. The [V1 test log](evidence/tests-v1.txt) records the analytic rotation, spline cross-check, endpoint ownership, and missing-event regression.

### 起点边界和相位归因

V2 对上升轨迹在初始采样值附近使用半角恒等式。初始值相等时，左开区间将下一整周期作为第一次事件；高一个可表示数时保留极小的正时刻。48 个相邻边界输入均有完整的八次事件，原始实验输出逐字节复现。V3 用 Verlet 离散旋转角 2 asin(h/2) 校正第八次事件的时钟，分离累计频率误差。四个步长的中位绝对误差缩小 48.14 至 49.27 倍，剩余误差仍包含初始相位与振幅误差。这一事后诊断只针对单位频率振子。运行 `python crossing.py phase-control`。[数值明细](evidence/phase-control.json)

[独立复验](../_lab/batches/20261201-af1d1e5384/reviews/P01-final.md) · [本批运行验证](../_lab/batches/20261201-af1d1e5384/verification.md) · [批次交付报告](../_lab/batches/20261201-af1d1e5384/report.md)
