# 方法独立终审 · V3

独立方法评审 /root/research_methods，2026-12-03 UTC。实测提交 `6ab0998ce5c49115db50f317101864754b18dbaf`。从冻结项目树导出至 `/tmp/c42-method-final`，以下命令从对应项目副本运行。Linux x86_64，CPython 3.12.14。评审人未参与作品研发。 项目树 `d5813dd892e970947fdac6f7dc9cb8f3bfe4f6a7`，NumPy 2.3.5、SciPy 1.17.0、Matplotlib 3.10.8。

**结论：初审中的理论零能量误报已闭合。独立校准、配对检出及错配实验通过；自定义测量的丢弃尾部仍会影响有效记录的判定。**

## 零能量与独立校准

```sh
export OPENBLAS_NUM_THREADS=1
python -B verify.py
python -B verify_revision.py
python -B calibration.py --out ../cal02
for n in conditions heldout misspecified odd_edges paired; do cmp "../cal02/$n.csv" "results/heldout/$n.csv" || exit 1; done
```

常数信号在 64 点周期 Hann 的第 2 格返回 2；非恒定 Nyquist 整频信号和单道无分辨能量同样停止判定，均未输出系数文件。目标格的两路纯音分别按 1e−250 和 1e250 缩放时仍可测；叠加于 1 的 1e−11 相干正弦也能通过。源码按每道完整分段向量计算尺度相关的阈值，符合初审验收意图。常规 SciPy 全谱对照 18 组，最大误差 8.88e−16。

新的 32 条条件、每条 4095 个拟合分数、4096 个留出空白与 4096 个正对照全部从零再生成。`numpy.array_equal` 对封存 scores.npz 的三块数组均为 True。五张原始统计表逐字节相同。拟合、空白和正对照分用种子 421301、421302、421303，各臂内相同 N 的观测对应到同一基础创新；32 个阈值取第 3892 个次序统计量。独立留出的 192 个超限数、18 个错配模型和 18 个配对格均与原分数吻合。白噪声第 8 格同目标误报下，配对差为 (1100−190)/4096 = .222168；文中明确区间以此次拟合的阈值为条件。未看到校准与验证共用同一试验的情况。

## 仍需修正的测量入口

用下面的命令生成 257 行数据。前 256 行逐位相同，末行是默认 64 点窗、步长 16 所丢弃的唯一采样点。

```sh
python - <<'PYDATA'
import numpy as np
x = np.random.default_rng(90210).standard_normal((256,2))
for name, val in [('zero',0.),('large',1e85)]:
    np.savetxt('../tail-'+name+'.csv', np.vstack([x,[val,val]]), delimiter=',')
PYDATA
python -B coherence_lab.py measure ../tail-zero.csv --bin 8
python -B coherence_lab.py measure ../tail-large.csv --bin 8
```

首个输入返回 0、K=13、discarded_tail=1、MSC=.05539689799616831。第二个输入返回 2，并称该格能量低于数值分辨率。丢弃点在 `spectral.py:61` 参与全道峰值计算；完整窗口被整体压小，后续能量乘积下溢。建议在截取用于完整窗的记录后进行归一化，导出的 normalization_peak_per_channel 也应与实际使用的缩放相符（`coherence_lab.py:86`）。验收需在相同完整帧、不同被丢弃值下得到相同阈值、MSC、判断与可重建系数，并保持上述真正零能量和低幅度正例。正式研究使用的无尾分段不受此项影响。

## V4 当前结论 · 方法与实现通过

2026-12-03 UTC，独立复验提交 `015b7702cc80a990a088e11b5c7aac467adf7a88`，项目树 `2d3ace5edba87120b747de4eba6749b957e28453`。从 Git 树导出至 `/tmp/c42-method-v4`，沿用上述依赖环境。V3 遗留的尾采样干扰已闭合。

```sh
export OPENBLAS_NUM_THREADS=1
python -B verify.py
python -B verify_revision.py
python -B calibration.py --out ../cal02
```

另按上文种子 90210 再生成同一 256×2 前缀，分别使用无尾部、单行零、单行两道 1e85、连续 15 行 (1.7e308,−1.7e308)。逐次运行 `python -B coherence_lab.py measure INPUT.csv --bin 8 --segments OUTPUT.csv`。程序均返回 0，discarded_tail 依次为 0、1、1、15。四份系数 CSV 字节相同，SHA-256 前缀均为 `2a41bb6015440b7f`，每道峰值均为 [2.9435180680748823, 2.2159139932673333]。MSC=.05539689799616831，两条阈值为 .2209221919455559、.391529046118519，均未超限。FFT 与导出元数据都只对参与完整窗口的样本取峰值。

复验还覆盖三项不可分辨输入、两项可分辨微弱信号和 18 项 SciPy 全频格对照。留出实验重新运行后，五张统计 CSV 与归档逐字节一致；重建的 fit(32×4095)、null(32×4096)、signal(32×4096) 三个数值数组逐元素一致。结论限于有限实数输入、预选单格以及协议明确的模型匹配条件。独立签署 /root/research_methods。

## V5 当前结论 · 方法与实现通过

2026-12-03 UTC，独立复验提交 `04bd91d5347b35537fcce5f34379d6a4b52f389b`、项目树 `f90ee2b0918afa4eaca42ee4da9ad97b177aeeb9`。由 Git 对象导出至 `/tmp/c42-method-v5`，沿用上述环境。V4 留下的未使用尾长改变经验阈线及模型判定的问题已关闭。

```sh
export OPENBLAS_NUM_THREADS=1
python -B verify.py
python -B verify_revision.py
python -B calibration.py --out ../cal02
```

独立通过 measure 入口复验。对 `examples/pair.csv` 保留相同的 256 行，分别追加 0 行、2 行零、2 行 1e305、15 行 −1e299，使用 `--bin 8 --null-phi 0 --cal-trials 4095 --cal-seed 421301 --segments OUTPUT.csv`。全部 13 段，MSC=.37440090557989364，模型阈值 .365966958322166，Monte Carlo p=.0458984375，均拒绝模型零假设。逐一移除 discarded_tail 后，回执完全一致；四份系数文件字节一致（SHA-256 前缀 `993ee6260b29e00c`）。

另检验与默认配置不同的模型。以前缀 `np.random.default_rng(7480).normal(size=(147,2))`、长度 63、步长 21、第 31 格、φ=−.98、511 次校准、种子 7903 重跑同一流程，最长尾段改为 20 行。四份数据均得到 K=5、MSC=.22491415887725436、经验阈值 .8714308385249464、p=.623046875，均保留零假设。除尾长外的所有回执字段与系数文件逐字节相同。校准入口在生成随机样本和派生种子前把 N 改为 L+(K−1)H，实际改变输入尾长或尾幅均无法切换随机流。

重算 V4 归档，五张统计 CSV 仍逐字节相同，fit(32×4095)、null(32×4096)、signal(32×4096) 的全部分数仍逐元素相同。原来关于模型匹配、留出检出和错配误报的结论不受影响。正常测量、零能量拒绝、奇数窗和分道大幅度缩放控制也通过。本次验证针对同一有效分段几何、相同校准参数及有限实值尾采样。独立签署 /root/research_methods。
