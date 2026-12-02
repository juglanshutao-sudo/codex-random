# P01 QuietRail 独立复现与反例评审 V1

**结论：通过本项独立评审。** 4 个注册输入和既定频带内，H1–H4 全部复现。没有影响注册结论的重要问题。评审人 /root/reproduce，未参与实现。冻结代码 b34a5ce8c85129cf07f96d8a9094f3312a6ab1a3。源目录 quietrail--7f16ad890e--p01，已对提取的每个文件重新计算 Git blob ID，与冻结树逐项对照。环境为 Linux，CPython 3.12.14、NumPy 2.3.5、Matplotlib 3.10.8。

## 数据与复现

对照 PROTOCOL.md 和 README.md 阅读 quietrail.py 的 quantize、spectrum、measure、compare。由冻结副本在独立临时目录执行：

```sh
python -m unittest -v
python quietrail.py run --out /tmp/repro7f-v1/out01
python figure.py /tmp/repro7f-v1/out01/codes.npz /tmp/repro7f-v1/out01/spectra.png
diff -r results /tmp/repro7f-v1/out01
```

5 个测试通过。逐项字节比较，NPZ、runs.csv、summary.json、spectra.png 全部相同。另用 NPZ 中原始输出减去激励，用双边 numpy.fft.fft 除以 16384，在绝对频率 20–4000 Hz 累加模平方，全带用时域均方，1500 Hz 用正频点 512 的模平方乘二。按种子先算比值再取中位，H1 频带 −10.34466317 dB，全带 +3.04595360 dB；H2 −34.31945665 dB；H3 的 8 个静音 TPDF 时域功率均值 0.2512969970703125 LSB²，直接舍入为零。runs.csv 的 H4 越界中位率分别为约 7.17% 和 28.34%，进而要求检查钳位前的申请值。

## 反例与适用范围

在项目目录执行以下探针，两种激励都在轨内且不加抖动，保留相同的反馈实现。

```python
import numpy as np
from quietrail import quantize
for q in (32, 16):
    x = np.full(16384, 1/q)
    y = quantize(x, np.zeros(len(x)), True)[0]
    power = 2 * abs(np.fft.fft(y-x)/len(x))**2
    print(q, np.count_nonzero(y), power[512], power[1024])
```

1/32 LSB 有 512 个非零码，1500 Hz 与 3000 Hz 各为 0.001953125 LSB²。1/16 LSB 有 1024 个非零码，1500 Hz 无功率，3000 Hz 为 0.0078125 LSB²。固定频点确实只检验该激励，注册结论和正文的限定与结果一致。可选深化为在附图覆盖数种直流电平，以区分消除谱线和移动谱线。当前数据支持的是量化误差功率，听觉表现仍没有观测值。
