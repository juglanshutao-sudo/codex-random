# P01 · 文献、问题与论证评审

评审人 `/root/review_sources`，独立代理，未参与实现。被审 V1 提交 `ddcf113df921458ec79301fa17d0c0a4565892e8`，项目树 `897d69a7ef74744238d68f8138df81bfe6ff034d`。快照复制到 `/tmp/review_sources_2791_qBaiW/p01` 后运行。Linux 6.18.64、CPython 3.12.14、NumPy 2.3.5、SciPy 1.17.0、Matplotlib 3.10.8。

## 原始来源与问题

Smith 给出降低采样率时必须调整低通带宽的重建背景。SciPy 文档明确列出上采样、零相位 FIR、下采样及默认零延拓。de Castro Lopo 的方法段以加窗正弦测 SNR，并用夹逼找 −3 dB 带宽。项目测量的总输出 RMS、投影幅度有独立定义。三者支持实验设计，均未证明项目所选 Hann 核的具体阈值。[Smith](https://www.dsprelated.com/freebooks/pasp/Windowed_Sinc_Interpolation.html) · [SciPy](https://docs.scipy.org/doc/scipy/reference/generated/scipy.signal.resample_poly.html) · [SRC Quality](https://libsndfile.github.io/libsamplerate/quality.html)

## 方法、实测及偏差

`python3 -B bench.py run --out recheck` 退出 0，输出 144 行、18 个通带和 18 个阻带长核样本，最大通带偏差 0.00322226444 dB、最小阻带改善 62.4044134 dB。`python3 -B verify.py recheck` 返回 PASS，确认八个 PCM 的时长、余量、440 Hz 和 3 kHz 投影。只读系统字体缓存发出提示，图及声音正常生成。源码 `tone_probe` 用解析防护段排除边缘瞬态，`measure` 分别求主频投影和全波形 RMS。

我用独立频域实现直接核对 48→16 kHz 整比分支，没有调用项目的核及测量函数。在 Python 中执行以下计算即可重跑。

```python
import numpy as np
from scipy.signal import freqz
from scipy.signal.windows import hann
from scipy.optimize import brentq
for width in (8, 32):
    n = np.arange(-3*width, 3*width+1)
    h = hann(len(n)) * (.91/3) * np.sinc(.91*n/3)
    h /= h.sum()
    def db(f):
        return 20*np.log10(abs(freqz(h, worN=[f], fs=48000)[1][0]))
    print(width, brentq(lambda f: db(f)+3, 6000, 7840))
    if width == 32:
        print([round(db(f), 6) for f in (6000, 7840, 8005, 10500, 13000)])
```

−3 dB 交点为短核 6847.5184 Hz、长核 7171.7952 Hz。长核五点为 −0.003222、−46.740919、−55.155759、−93.447843、−108.391277 dB。增大核宽意味着通带边缘更接近截止值；0.98 倍输出奈奎斯特的长核衰减可以独立重现。

**需修正的登记口径。** `RESEARCH.md` 的假设写每速率对“选择……两点”，未列出固定频率；`bench.py:experiment` 实际使用每组三个阻带点，故 3×3×2=18。最小复现为从 `results/measurements.csv` 筛选 `band=stop, method=long, phase_rad=0.19`，三组依次得到 9200/10500/13000、9200/10500/13000、22490/23040/23485 Hz。相邻间距满足 2%，现有数值结论仍成立。保留原登记，说明最终频率选择、扩充时点及哪些点可追溯到先前探查。缺乏时间证据时，应将逐点试验称为最终评估矩阵。

**判定。** 离散测点阈值与试听文件通过复核。将 62.40 dB 解读为这些测点的最小改善。V3 可分比率与核宽给出 −3 dB 交点，并在过渡带加密采样，单独呈现非整比的主频与总能量。
