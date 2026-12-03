# P01 独立终审 · 复现与反例

结论为通过。/root/p08，2026-12-03。审查根指定冻结版本 df8264754a14d818ad4d17712ed814972b225e06；Linux、Python 3.12.14、NumPy 2.3.5。项目目录只读，关闭字节码缓存，全部新结果写入 /tmp/cc15-p08-review/p01。

```sh
python -B -m unittest -q
python -B boundary.py --archive results/period-means.csv.gz --output /tmp/cc15-p08-review/p01/final
python -B mechanisms.py --output /tmp/cc15-p08-review/p01/final
diff -qr diagnostics /tmp/cc15-p08-review/p01/final
python -B study.py --output /tmp/cc15-p08-review/p01/final-study
diff -qr results /tmp/cc15-p08-review/p01/final-study
```

11 项通过，诊断与原始主研究均逐文件相同；21 格复现。上次意见的等风险未分辨点已成为正式结果。N=96、δ=1.354006 的四标准误区间为 [−0.042163, 0.025852]；前后 0.02 仍跨零，前后 0.1 已分别完全位于零两侧。新输出将理论界限与可观察的模拟分辨率分开。

固定 δ=1.3，100000 次逐人模拟重建的 MSE 差分别为 −0.039484（ρ=0）、+0.023155（ρ=−0.75）、−0.101646（ρ=+0.75），各自四标准误半宽 0.010807、0.011367、0.010084。与我在 V1 无共享代码的组均值模拟方向一致。另实跑 `python -B crossover.py scenario --ab 48 --ba 48 --delta 1.3 --error-corr -1 --seed 1908 --repetitions 30000`，并替换为 +1；两端点理论差 +0.04750、−0.11917，模拟 +0.05174 ±0.00512、−0.10676 ±0.00432（一个 MCSE），均在四标准误内。

新机制表中 AB/BA 的两种生成设定给出同一两期均值，加入 AA/BB 时第二期均值为 51 对 55 和 57 对 53，设计矩阵秩 2→3。结论限于已写明的加性模型。实际研究的残差相关需要额外估计，模拟值不代表特定设备或操作者。上次收集的两项实质意见均得到可重演的处理，无需再复验。
