# P02 研究初审 · 问题、文献与结论

独立评审甲，2026-12-02。基线 `f8637cbe2dc1930c0a4065cb5dd2dfa02cf599bc`，项目树 `64ebc3090a18e693256b1773ffeb3e3f7e25f418`。/tmp/c42-lit-a 中核对 Git blob 后运行，Python 3.12.14、NumPy 2.3.5、SciPy 1.17.0、单 BLAS 线程。

Gallet 与 Julien 的出版社摘要及方法摘录确认了 128 点 Hann、0/50/75% 重叠和独立高斯白噪声，还以分布检验评估阈值。本项目 L=64、单频 α=.05 明确，采用不同问题和指标。Welch 的周期图协方差支持谱均值的方差计算，无法直接推出相干比值的全部尾分布。SciPy 的 MSC 定义和显式窗、detrend 参数能校验数值估计量。文中将 Beta(1,K−1) 限于独立、同分布、圆对称复高斯样本，作用域正确。实值通道的窗化系数在边缘频格可能偏离圆对称；同一通道无重叠分段也可能因 AR 依赖而相关。[Gallet & Julien](https://www.sciencedirect.com/science/article/pii/S1746809410000881) · [Welch, pp. 70–73](https://blog.ioces.com/matt/posts/colouring-noise/welch-1967.pdf) · [SciPy](https://docs.scipy.org/doc/scipy/reference/generated/scipy.signal.coherence.html)

## 独立种子与缺少的因子对照

V1 同时改变噪声颜色及部分频格，AR 第 1 格的偏离不能归于单一机制。用以下完整设置补足 2×2×2 交叉，所有试验保持 N=256、L=64、周期 Hann、每条件 4096；相同 n 共享基础随机数，行间相关。

```python
from study import run_condition
from spectral import Setup
class Sink:
    def writerow(self, values): pass
for p in (0,.98):
    for h in (16,64):
        for b in (1,8):
            r=run_condition(('review',Setup(hop=h,bin=b),p,0.),Sink(),4096,73021)
            print(p,h,b,r['baseline_count'],r['effective_count'])
```

|φ|步长|频格|原规则超限|校正超限|
|---:|---:|---:|---:|---:|
|0|16|1|849|173|
|0|16|8|861|176|
|0|64|1|207|207|
|0|64|8|203|203|
|.98|16|1|1493|586|
|.98|16|8|876|177|
|.98|64|1|285|285|
|.98|64|8|205|205|

第 1 格无重叠 AR 的超限率 6.96%，逐条件 Wilson 95% 区间 6.22%–7.78%，跨预设上限 6.5%。75% 重叠时升至 14.31% [13.27%,15.41%]。不能将 285 次计作“区间完全越界”。白噪声第 8 格重复得到 4.30% [3.72%,4.96%]。输入直流格经命令行拒绝，原始输出 `error: select an interior positive Fourier bin`。正文所述主要结论获独立种子支持。

## 修订与验收

V2 建议同图或同表补全上述对照，逐条件注明区间类别和配对复用；将“近直流功率”“跨段依赖”“非圆对称”等保留为待区分的解释。V3 可用时间独立的校准记录估计经验 95% 阈值，在另一个种子的独立记录验证尺寸并在相同误报率下比较检出率，保留训练条数、验证条数和两个种子。或按理论窗核计算每格系数的协方差/伪协方差，并用无重叠内点对照。V1 的主要误报比较通过，机制归因和等误报率的灵敏度比较尚无结论。
