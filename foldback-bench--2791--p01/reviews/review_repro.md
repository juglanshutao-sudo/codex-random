# P01 · 复现、音频实读与初相边界

独立评审者 `/root/review_repro`，未参加项目实现。冻结代码 `ddcf113df921458ec79301fa17d0c0a4565892e8`。在 Linux x86_64、CPython 3.12.14 上把冻结树单独复制到临时目录，从副本执行以下命令。判定仅适用于这个提交。

## 从输入到试听文件

运行 `python -B -m unittest -v`、`python -B bench.py run --out reviewed`、`python -B verify.py reviewed`、`diff -qr results reviewed` 均退出 0。NumPy 2.3.5、SciPy 1.17.0、Matplotlib 3.10.8。七项测试通过，重新产生的 CSV、JSON、PNG 与八个 PCM 文件逐字节一致。144 行中，18 个通带样本的最大主音偏差为 0.0032222644420397146 dB，18 个阻带样本的最小总能量优势为 62.4044134069132 dB。Fontconfig 在只读家目录打印缓存提示，图像比对仍一致。

我另用 wave 读有符号小端 PCM，在双音文件中央切取整一秒，用 rFFT 直接读幅度。满幅归一到 1，三条输出 440 Hz 分别为 0.139999590、0.140016401、0.139999135。源的 13 kHz 为 0.220000377。折返到 3 kHz 后，线性为 0.220000285、短核为 0.000030510、长核为 0.000001686。量化后的极小残留不宜解释为浮点滤波器的准确极限。

## 可复现的反例

在两个等价初相运行 `python -B bench.py probe --source 48000 --target 16000 --hz 440 --phase 1e18` 和 `python -B bench.py probe --source 48000 --target 16000 --hz 440 --phase=-1.4521461422284583`。后者来自 atan2(sin(1e18),cos(1e18))。按整比线性抽取应保留 440 Hz 振幅。实际两个线性 tone_db 为 −36.1169482246 和 −3.86×10⁻¹⁵ dB。输入 1e18 可用二进制双精度精确表示，但直接把逐样点小相位加到大初相会丢失变化。建议生成样点前归约初相，测试大初相和等价主值的振幅与 RMS。

判定：固定网格、试听与图片可复现，研究结果在报告范围内成立。自定义有限初相的数值缺陷需修正。V3 可在非整比及不同输入初相下扫描连续频带，在转折处报告极值及对应输入频率，避免把抽样最坏值看作全频带最坏值。

## 独立核验程序

在项目根目录把下列内容存为 `review_probe.py` 后运行 `python -B review_probe.py`。

```python
import math
import wave
from pathlib import Path
import numpy as np
from foldback import tone_probe

for fn in sorted(Path("reviewed").glob("two-tone-*.wav")):
    with wave.open(str(fn)) as reader:
        fs=reader.getframerate()
        samples=np.frombuffer(reader.readframes(reader.getnframes()),dtype="<i2").astype(float)/32767
    section=samples[fs//2:3*fs//2]
    spec=2*abs(np.fft.rfft(section))/len(section)
    upper=13000 if fs==48000 else 3000
    print(fn.name,fs,f"440Hz={spec[440]:.9f} {upper}Hz={spec[upper]:.9f}")

for p in (1e18, math.atan2(math.sin(1e18),math.cos(1e18))):
    print("phase",p,"linear projection",tone_probe(48000,16000,440,p,"linear")["tone_db"])

```
