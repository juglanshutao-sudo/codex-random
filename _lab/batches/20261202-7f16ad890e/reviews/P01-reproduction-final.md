# P01 最终独立复验：离散谱线与轨边余量

**通过可重复性复验。** 复验者 /root/reproduce 未参与实现。冻结版本 `c54d2767541f1c402ddc5245d1be4986c71c49e7`。从该提交的 Git blob 提取 quietrail--7f16ad890e--p01 全部文件，逐项核验对象 ID，独立目录为 /tmp/repro7f-final。环境为 Linux、Python 3.12.14、NumPy 2.3.5、Matplotlib 3.10.8。在提取的项目目录执行：

```sh
python -m unittest -v
python quietrail.py run --out ../r1
python figure.py ../r1/codes.npz ../r1/spectra.png
python sensitivity.py --out ../r1/sensitivity
diff -r results ../r1
```

7 项测试通过，原主实验与新增两张 CSV 全部字节一致。H1 配对中位频带差 −10.344663 dB、全带 +3.045954 dB；H2 的 1500 Hz 谱线差 −34.319457 dB。

**新增谱线反例。** 对 results/sensitivity/idle-combs.csv 六个输入，令 a 为电平的小数部分。二码输出的时域方差为 a(1−a)，可独立检验谱梳总功率。六格最大差 2.78×10⁻¹⁷ LSB²。1/16、1/32、1/64 LSB 时，1500 Hz 分别为 0、0.001953125 和 0.00048828125 LSB²。第三个输入的基频是 750 Hz，固定频点测到其二次谐波。

**独立重建越界计数。** 对 rail-headroom.csv 的 112 行无反馈条件，逐种子令 `g=np.random.default_rng(seed)`、`d=g.random(16384)-g.random(16384)`，对上轨数 `d>=.5+h`、下轨数 `d<-.5-h`，最大计数误差为 0。在 h=.5 LSB，两侧白抖动均无越界，而反馈组上、下轨分别越界 8826/131072 与 8801/131072 次。新增结果直接回答了首轮提出的谱线迁移及余量边界问题，仍限于冻结量化器、六个相干有理直流与选定的种子，不能用于推定可闻性。无可重复性阻塞。
