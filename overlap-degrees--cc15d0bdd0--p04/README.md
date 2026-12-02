# 叠窗自由度 · Overlap Degrees

同一段白噪声分出 29 个重叠片段，能得到多少独立信息？在预定的 19 Hz 频点，按 29 个独立片段计算的 95% 区间覆盖了 4,096 条记录中的 3,505 条。按窗的重叠修正自由度后，区间覆盖 3,912 条，平均宽度从 0.01214 提高到 0.01770 V²/Hz。

![三幅实测覆盖率图，比较矩形窗、Hann 窗与有色噪声的两种真值](evidence/default/coverage.png)

## 运行

从本目录使用 Python 3.10+ 运行。用新的输出目录保留每次实验的数据。样例已附上。[实验摘要](evidence/default/study.json) · [覆盖率表](evidence/default/coverage.csv) · [主实验逐条区间](evidence/default/primary_trials.csv.gz)

```sh
python3 -m pip install -r requirements.txt
python3 -B welch_lab.py --out run
python3 -B welch_lab.py --out other-seed --seed 201 --trials 4096 --all-estimates
python3 -B -m unittest -v test_welch
python3 -B pilot.py
```

第一条实验命令复现预注册设置，输出图、CSV、压缩逐条结果和版本清单。第二条命令还输出 `all_estimates.npz`，每个方案的矩阵按记录编号排列，列依次为 0、1、19、64 Hz，NPZ 内的 `bins` 单独保存频点。两个数据模型使用同一批标准正态创新，所有方法在同一条记录上配对。复核默认主结论可直接重开逐条文件。

```python
import csv, gzip
with gzip.open("evidence/default/primary_trials.csv.gz", "rt") as f:
    rows = list(csv.DictReader(f))
for method in ("independent", "overlap"):
    print(method, sum(float(r[method+"_lower"]) <= 2/128 <= float(r[method+"_upper"]) for r in rows))
```

## 样本、估计量与比较对象

记录长度 N=1,024，段长 L=128，采样率 128 Hz，频率格宽 1 Hz。比较矩形窗和周期 Hann 窗，重叠率 0%、50%、75%、87.5%，对应 8、15、29、57 段。采用完整片段、单边密度、算术平均，保留已知零总体均值过程中的随机直流分量，关闭分段去均值。白噪声方差为 1 V²，内部格点真值 2/128 V²/Hz，DC 和 Nyquist 都是 1/128 V²/Hz。

设步长 H。相距 j 段的窗样本内积除以窗能量为 cⱼ，无交集时取零。计算 D = 1 + 2 ∑ⱼ (1−j/K)cⱼ²。内部频点独立法自由度为 2K，重叠法为 2K/D；DC 与 Nyquist 各减半。对谱估计值 P 使用 [νP/χ²₀.₉₇₅, νP/χ²₀.₀₂₅]。CSV 的 `mean_width` 是上下界之差的样本平均，单位 V²/Hz。`mc_low`、`mc_high` 是覆盖比例自身的 Wilson 95% 区间。一次试验的单位是一条完整记录，各方案的行间有关联。

`known_covariance` 提供模型已知时的诊断。把每段的加窗正弦、余弦投影写作矩阵 F。段对的投影协方差为 F Rⱼ Fᵀ，平方能量的协方差由该 2×2 矩阵的平方和乘二得到。按有限段数汇总得精确均值 μ 和方差 v，以 2μ²/v 替换 ν。矩是解析值，区间仍是卡方形状近似。这个诊断使用生成过程的真实自协方差。

有色过程为从平稳初值启动的高斯 AR(1)，φ=0.98，方差为 1。它的双边点谱为 (1−φ²)/[fs·|1−φ exp(−iω)|²]，再按端点规则变成单边谱。`target=point` 检验这个真实点谱；`target=window_mean` 用解析计算的窗平滑期望作真值。CSV 中相同区间对这两种真值各计数一次。

## 实测结论与边界

预注册指定 Hann、75%、19 Hz，种子 24681。目标是修正后覆盖率落在 93%–97%，且比独立段估计至少高 3 个百分点。实测为 **95.51%**（MC 区间 94.83%–96.10%），独立法 **85.57%**（84.46%–86.61%），差 9.94 个百分点。两者自由度分别为 30.67 和 58。预先指定范围内的预测获得支持。种子 201、202、203 各用 4,096 条新记录，修正后命中分别为 3,894、3,897、3,898 条。[预注册与参照](CHARTER.md) · [复跑计数](evidence/replications.csv)

| 检查，均用 Hann 窗与 75% 重叠 | 覆盖率 | 可核对的原因 |
| --- | ---: | --- |
| 白噪声 DC，端点修正 | 95.24% | 实值投影只提供一个分量 |
| 白噪声 DC，误用内部点自由度 | 83.91% | ν 由 15.34 提高到 30.67，区间收窄 |
| AR(1) DC，窗重叠法，目标为点谱 | 62.60% | 真实峰值 0.77344，估计量期望 0.41815 V²/Hz |
| 相同区间改测窗平滑期望 | 88.43% | 过程相关性同时改变方差 |
| AR(1) DC，已知协方差，目标为窗平滑期望 | 95.92% | 精确矩把自由度从 15.34 降至 9.41 |
| 同一已知协方差区间测点谱 | 82.67% | 峰值平滑偏差依然存在 |

这些数值来自已知零均值、平稳实高斯模拟的逐点实验。整段频谱同时覆盖、未知噪声模型、非平稳数据和实物仪器需要各自的验证。0% 重叠的两种基线在每个频点上完全重合。更高重叠可以合理利用同一记录中的额外信息，同时把每段都计为独立会明显低估不确定性。

## 研发与核对

本项目由批次 20261202-cc15d0bdd0 的 P04 负责人开发，正式目录为 `overlap-degrees--cc15d0bdd0--p04`。交付目标是可复算的区间、覆盖率、宽度和反例。主要难点是同记录配对、端点倍数与偏差/方差的区分。类别 F，价值依据为对有限段谱估计的可证伪研究。

| 阶段 | 实际改变与验证 | 当时待解决 |
| --- | --- | --- |
| V0 | 以 SciPy Welch 和 512 条独立预试记录检验风险。独立法 432/512、重叠修正 484/512。[脚本](pilot.py) · [输出](evidence/pilot.txt) | 端点、有色噪声和保存端到端证据 |
| V1 | 自建分段 FFT，加入同样本窗/重叠扫参、解析矩、两种真值、Wilson 区间与图版。默认跑满 4,096 条，解压主记录重新得到 3,912 次命中，另用两条记录重开 NPZ 验证边界。7 个作者测试通过，包括与 SciPy 对拍、单边能量、端点与解析有色均值。[源码](welch_lab.py) · [测试输出](evidence/checks.txt) | 供独立人员检查公式、反例和复现；高价值深化是验证有限样本分布的两条尾部 |

三个参照均实读文档或论文，访问日期 2026-12-02。Welch 原文给出的方差公式和端点条件已实现并延伸到实测覆盖率。Johnson 与 Long 对高斯二次型给出完整分布，本版复核其均值和方差思路，尚未实现加权卡方完整分布分位数。SciPy 的 Welch 函数已用作独立数值基准，八种分段方案与其 PSD 对拍通过。[Welch 原文，第 70–72 页](https://blog.ioces.com/matt/posts/colouring-noise/welch-1967.pdf) · [Johnson 与 Long，§II](https://www.scp.byu.edu/long/papers/TSP1999MayJohnson.pdf) · [SciPy Welch 文档](https://docs.scipy.org/doc/scipy/reference/generated/scipy.signal.welch.html)

源码、模拟数据与图版为本项目生成。外部论文与文档仅链接引用；NumPy、SciPy 和 Matplotlib 由用户环境按各自的开源许可安装，依赖包未随本目录重新分发。
