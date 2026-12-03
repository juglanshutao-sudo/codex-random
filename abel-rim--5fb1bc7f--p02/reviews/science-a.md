# 独立科学评审 A · Abel Rim

## V1 · 2026-12-03

评审人 science_a。版本 `fc129f15212868cc8a62c14478cbcb747a62968f`。H1、H2 的登记指标得到支持。README 开头对 H2 的形态解释需要修订。

**已有工作与适用范围。** Dasch 对等距采样的逆变换权重及噪声响应作了直接比较。Daun 等已经用受噪投影比较 Tikhonov 与逐层剥离，并研究过采样间距对稳定性的影响。PyAbel 的 transform 源码实际分派到 daun、onion_peeling 等方法。这里的增量是公开已知位置的双高斯、配对噪声、固定参数和 20% 谷深判据下的失辨区。它能检验指定位置一个双峰结构能否按规则辨认，不能据此推断未知数目、未知位置壳层在仪器上的检出概率。1,828 份其他本地登记按 Abel inversion/transform、阿贝尔反演/变换、洋葱剥离过滤，无同名机制命中。[Dasch，1992](https://doi.org/10.1364/AO.31.001146) · [Daun 等，2006](https://pubmed.ncbi.nlm.nih.gov/16799677/) · [PyAbel 源码](https://github.com/PyAbel/PyAbel/blob/master/abel/transform.py)

**实际核验。** 将 `git archive fc129f15212868cc8a62c14478cbcb747a62968f:abel-rim--5fb1bc7f--p02` 解入独立空目录，在其中运行 `OPENBLAS_NUM_THREADS=1 python rim.py invert examples/double.csv ../a-invert.csv --lambda 1`，得到 32 格、残差 RMS 0.05044252084、噪声增益 0.6682214306。阅读 `protocol.json`、`abel.resolved`、`study.write_study` 和随附 H1/H2 数据。为检查 H2 文字是否可从判据推出，逐样本独立枚举真位置 ±1 格的严格局部峰。环境 Python 3.12.14、NumPy 2.3.5。

```sh
OPENBLAS_NUM_THREADS=1 python - <<'PY'
import numpy as np
from abel import Inversion, make_shell, noise_vector
from collections import Counter
for n in (32,64):
    s=make_shell(n,.65,4)
    m=Inversion(n,1,[1])
    counts=Counter()
    for seed in range(20):
        x=m.solve(s.clean+.01*max(s.clean)*noise_vector(n,seed),1)
        peaks=np.flatnonzero((x[1:-1]>x[:-2])&(x[1:-1]>x[2:]))+1
        p=[i for i in peaks if min(abs(i-j) for j in s.locations)<=1]
        counts[len(p)]+=1
        if len(p)==2:
            print(n,seed,p,1-min(x[p[0]:p[1]+1])/min(x[p[0]],x[p[1]]))
    print(n,counts)
PY
```

独立按 (格数、种子、λ) 从 4,800 行 trials.csv.gz 配对计算。32/64 格 H1 平均 RMSE 差分别为 −0.08295904155、−0.10931320202，均为 20/20 次改善。两格数的 H2 在 λ=0 均为 20/20，在 λ=1 均为 0/20。

**需改 A1。** 32 格中，种子 1、2、3、12、18 各在格 15、17 保留两个严格局部峰。谷深为 0.2031%、0.5377%、0.0338%、0.3620%、0.1358%，五者都未到协议的 20%。余 15 个在两窗内仅一个峰。64 格有 11 个在双窗内仅一个峰，9 个两窗内均无峰。V1 中的 `resolved=0` 可以表示多种失辨原因，README 所称全部“合并”把谷深不足也判成了单峰。验收应把主结论准确写为强正则化下 0/20 达到预注册可辨阈值，保留原 H2；若声称某些剖面两峰合成单峰，须给出形态分类并用上述五个种子检查。后续可把峰数、候选峰位置、相对谷深及失败原因导出，使自己的窄噪声双壳也能得到可解释的判读。

**前向数据的交叉核对。** 独立将连续高斯沿半弦直接积分，令 `z∈[0,sqrt(1-b²)]`、`r=hypot(b,z)`，以 `scipy.integrate.quad(epsabs=1e-12)` 计算两倍正半弦积分。针对 H2 的两种格数，细环带前向与该积分的最大绝对差除峰值分别为 0.06697%、0.06541%。这项检查支持本组无噪投影的生成精度；不同仪器模糊、视轴偏移及恒物理宽度下的网格效应仍需另测。

## V3 最终复验 · 2026-12-03

**判定通过，A1 已关闭。** 最终指纹 `65b2d1e79a074bc9c7a95bbf8e51911f43ba3830`。单独解包 `git archive 65b2d1e79a074bc9c7a95bbf8e51911f43ba3830:abel-rim--5fb1bc7f--p02`。在解包工作目录运行以下公开流程，环境 Python 3.12.14、NumPy 2.3.5：

```sh
export OPENBLAS_NUM_THREADS=1
python rim.py study ../indstudy
for seed in 1 2 3 12 18; do
  python rim.py synth ../sample.csv --seed "$seed"
  python rim.py invert ../sample.csv ../profile.csv --lambda 1
  python rim.py diagnose ../profile.csv 14 18
done
```

每次分别读取 profile.csv，用三相邻样点的严格大小关系查找极大值，再以谷至较低峰的相对距离复算。五个种子都独立读到 [15,17] 和 `shallow_valley`，实际谷深依序 0.203063%、0.537741%、0.033790%、0.361983%、0.135825%。最终 3,600 行双壳诊断中，主点 32 格有 15 个 `one_window_peak`、5 个 `shallow_valley`，64 格有 11 个 `one_window_peak`、9 个 `no_window_peak`。预注册汇总与条件 CSV、两份原始观测/试次压缩 CSV 和 V1 归档逐字节一致。README 正确使用 0/20 达到预注册阈值，并保留浅双峰例外。

本次复读 Daun 等的原论文摘要，作者比较正则化、逐层剥离和三点反演的抗噪性。当前 README 对既有工作及本项目双壳判读增量的归属一致。用户可用自己有独立先验位置的径向剖面重做诊断；若目标是从单次未知结构测量推断峰数、定位未知壳或估计仪器分辨率，仍须有独立检测与校准数据。[Daun 等，Applied Optics 2006](https://pubmed.ncbi.nlm.nih.gov/16799677/)
