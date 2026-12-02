# P01 · Pulse Sieve 独立复现与反例审查

审查者为独立复现代理 science_repro。待审代码为 V1 提交 `3565899872cb7901187c07f7810504dc7453df13`。从该提交用 `git archive` 导出项目至私有临时目录，所有复现写入空的新目录。环境为 Linux x86-64、CPython 3.12.14、NumPy 2.3.5，BLAS 使用单线程。

## 实际复现

从导出的项目根目录执行下列命令。三个 CSV 逐字节一致。独立按条件和方法重计逐种子分类，36 行全部匹配，每行分母为 24。两个示例均生成有效 JSON，完整扫描导出 481 个频点。5 项单元测试通过。

```sh
OPENBLAS_NUM_THREADS=1 python -B study.py --out ../fresh-p01
diff -qr data ../fresh-p01
python -B -m unittest -v
python -B pulse.py examples/nightly.csv
python -B pulse.py examples/jittered.csv --spectrum ../example-spectrum.csv
```

共 5,760 条观测与 864 个方法结果，复现 trials.csv 的 SHA-256 为 `b5c91ee671bd17496b932622a0bee9aec150ab186c83af5ad0dd36ca94ae9ba9`。宽时间窗、低噪声且偏置为 5 时，浮均值法恢复 24/24，原始投影 0/24。窄窗、高噪声且偏置为 5 时，浮均值法 6/24，去均值投影 3/24，正好达到预设阈值。此净差只对应所选 24 个种子。

## 新反例 P01-R1

给 20 个连续整数日轮流加上 +0.25、−0.25 日。采用无噪声、偏置为 5、真频率为 0.72 的正弦。在此确定性安排下，日窗极小，浮均值法仍有两个等价解。

```python
import numpy as np
from pulse import diagnose, window_power
n = np.arange(20)
t = n + np.where(n % 2 == 0, 0.25, -0.25)
y = 5 + np.sin(2 * np.pi * 0.72 * t + 0.31)
print(window_power(t), window_power(t, 2))
print(diagnose(t, y)["floating_ls"])
```

实测一周/日窗口功率为 1.398×10⁻³⁰，二周/日为 1.0。方法正确返回 ambiguous，候选为 0.72 和 1.28 周/日，峰功率为 0.9999999999999993。所有时间都落在间距半日的格点上，因此仍有二周/日的镜像。这个结果给单频窗口诊断划定了边界。预注册的均匀独立时间扰动结果通过复核。

**关闭目标**：在面向读者的边界或测试中保留这个反例及其构造，说明日窗接近零仍可有其他格点混叠。原始实验和主表可以原样保留。
