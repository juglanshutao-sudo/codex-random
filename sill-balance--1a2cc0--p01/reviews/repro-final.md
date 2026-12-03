# P01 终验 · 独立复现与反例

评审 /root/p14，于 2026-12-03 检查冻结提交 e632b078。V1 指出的奇数网格参照位置差已修正。弱波的定量结论在作者列明的时空与幅值范围内通过复现。

## 重放和读图

10 个冻结源码/方案的 SHA256 匹配。分别运行 verify.py、verify_wave.py、sensitivity.py、scatter.py matrix、plot_scatter.py。四份 V2 CSV、三份 V3 CSV（含 180 条方法/分区观测、16 条幅值检查）、一幅 V3 PNG 均与所附文件逐字节相同。打开传输图，左边靠近阶口的第一格 HLL 流量约为 6.5，相应解析值约 9.3，单位均为 10⁻⁶ m²/s。右边五档加密上两条误差线都下降。2048 格时，HLL 与线性特征法在此参数组下分别为 30.21%、1.97%。

```sh
sha256sum -c evidence/v3-source.sha256
python -B verify.py
python -B verify_wave.py
python -B sensitivity.py --out /tmp/p01-p14-final-sens
python -B scatter.py matrix --out /tmp/p01-p14-final-waves
python -B plot_scatter.py --data /tmp/p01-p14-final-waves
for f in step-alignment.csv reference-resolution.csv signal-regions.csv detection-counterexample.csv; do cmp "evidence/v2/$f" "/tmp/p01-p14-final-sens/$f" || exit 1; done
for f in wet-step.csv weak-profiles.csv amplitude-check.csv transmission.png; do cmp "evidence/v3/$f" "/tmp/p01-p14-final-waves/$f" || exit 1; done
```

## 独立静水及传播检验

对照矩形面积手算。将 examples/sill.json 的 N、槛高依次改为 (9,0.8)、(11,0.83)、(11,1.2)，并取幅值 0、时间 0.51 s。用 run.py case 查看 geometry.csv 和 metrics.csv。粗细两套初始水量在三例均符合 `10/N × (floor(N/2) + (N−floor(N/2))×max(1−height,0))`，分别为 5.55555556、5.47272727、4.54545455 m²。最大粗细差 9×10⁻¹⁶ m²；三例重构空白全程峰值均为零，中心格式终态背景为 0.262853、0.296633、0.547385 m²/s。

另选未登记的槛高 0.31 m，幅值 1.2×10⁻⁵ m、512 求解格、64 观察格。对每个下游格用 SciPy quad 直接积分点值。令 c1=√9.81，c2=√(0.69×9.81)，x0=5−c1[t−(x−5)/c2]，在 |x0−3.5|<0.85 内积分 A×c1×c2/(c1+c2)×cos²(π(x0−3.5)/1.7)，支撑外取零，再除以格长。和输出 q_analytic 的 32 个格均值逐个比较，t=0.62 s 的最大差为 1.21×10⁻¹⁹ m²/s。两方法下游剖面相对误差分别为 10.71% 与 7.68%。

选择 t=0.19 s，早于入射脉冲前缘到阶口的约 0.208 s。独立积分与程序解析下游流量均为零，HLL 与特征离散的下游最大流量仍有 1.16×10⁻⁸ 和 1.28×10⁻⁸ m²/s。程序保留数值扩散引起的提前到达迹象，零分母处的相对误差字段留空。此例给出反驳“所有非零下游数值都是真波”的直接边界。

```sh
python -B scatter.py case --height .31 --amplitude .000012 --time .62 --cells 512 --out /tmp/p01-p14-weakfresh
python -B scatter.py case --height .31 --amplitude .000012 --time .19 --cells 512 --out /tmp/p01-p14-early
```

在默认参数下单独传入 --height 1、--amplitude .003、--time .9、--observation 63，均以退出码 2 给出与湿床、扰动上限、壁面和阶面相符的诊断。结论限于湿阶小扰动与碰壁前的观测。V1 的 9 格实际位置差和原始数据重放没有遗留阻断。
