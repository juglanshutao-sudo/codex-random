# P01 · V3 最终复验

独立评审人 `/root/review_repro`，未参与设计或实现。提交 `331dfdb2ffb93d98e7b905fae37b405854fce7fd`，项目树 `82388752b5b1c8115ed8433db8fa7711bcfc017e`，Linux x86_64，CPython 3.12.14。仅在冻结归档的独立副本执行。

**通过。** V1 的大初相幅度异常已经消除。登记数量得到澄清，匹配实际带宽的外部基线与过渡带扩展数据可以重建。

```sh
export OPENBLAS_NUM_THREADS=1 MPLCONFIGDIR=/tmp/p01-final-mpl XDG_CACHE_HOME=/tmp/p01-final-cache
python -B -m unittest -v
python -B bench.py run --out reviewed
python -B verify.py reviewed
diff -qr results reviewed
```

NumPy 2.3.5、SciPy 1.17.0、Matplotlib 3.10.8，11 项测试通过，以上命令退出 0。重建产物字节一致。144 项主矩阵的长核通带最坏偏差 0.00322226444 dB、阻带最小改善 62.40441341 dB。扩展矩阵 3,140 条读数和 24 行边缘统计，独立消费端校验通过。另从中央整秒 PCM 作 rFFT，440 Hz 幅度在线性/长核分别为 0.139999590/0.139999135，3 kHz 折返分别为 0.220000285/0.000001686。

重用初审末所附独立探针。整数抽取 48→16 kHz、440 Hz，phase=1e18 与其主值 −1.4521461422284583 都得到 −3.8573098662×10⁻¹⁵ dB；V1 前者曾为 −36.1169482 dB。

另从 NumPy Hann、np.sinc 独立构造长度 49、193 的核，SciPy freqz 与 brentq 求 −3 dB 点，分别为 6847.518382、7171.795188 Hz，落在扩展表的各自夹逼内。8.04 kHz 处长核的独立幅度为 −54.69539075 dB。外部 Kaiser 基线按长核边缘校准再单独时域测量；这些值只覆盖给定测点与相位，计算代价按系数槽计。代码和文档保持了这一口径。

对照另外两份 V1 评审，RESEARCH.md 现保留初稿两点设计，列明 V1 各组三个实际阻带频率、可追溯点与未知追加时点。0.25/40 dB 为原阈值，62.40 dB 只称冻结矩阵的结果。V3 协议另行规定网格、夹逼、删失和匹配方式，扩展结果未冒充原登记。
