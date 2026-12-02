# Edge Echo · 短记录双向滤波的端点误差

同一段 32 点观测可以对应两个不同的滤波结果。最右端的参考值分别为 −0.329 和 −1.302，所以只读这段观测的算法，在两个示例中至少有一个的绝对误差达到 0.48679 或更大。Edge Echo 供信号分析学生和研究者复现这个反例，并逐点比较四种端点处理方法。所有振幅误差都以低频分量的单位振幅计量。

![The same 32 observed points, two reference curves, and their pointwise error lower bound](evidence/twins.png)

## 快速运行

在项目目录中运行。验证环境为 Python 3.12.14、NumPy 2.3.5、SciPy 1.17.0。可选的绘图脚本使用 Matplotlib 3.10.8。

```bash
python -m pip install -r requirements.txt
python edge_echo.py twins
python edge_echo.py inspect --length 64 --phase 0.25 --order 2 --cutoff 0.15 --history mirror
python edge_echo.py study --out my-results
python -m unittest -v
python draw_demo.py --study my-results --out my-twins.png
```

`inspect` 输出每种方法的端点最大误差、全段最大误差、两侧各需裁掉的最小点数与剩余点数。加 `--csv new.csv` 可输出逐点曲线。`twins` 支持相同的滤波参数和 CSV 导出。对已有数据的保护包括要求 CSV 文件是新文件，以及研究输出目录为空。频率参数是单次滤波截止频率相对于奈奎斯特频率的比例。

## What changed with the unseen samples?

The crop contains the same slow sinusoid and smaller, faster cosine in every history. The five histories continue those harmonics, hold the two endpoints, repeat the record by even reflection, or add a hidden unit step of either sign beyond both ends. The reference is the corresponding interior of that **known longer record** after filtering. An unknown real recording has no measured reference from this experiment.

- **Gustafsson beat odd padding in 13 of 54 harmonic cases.** This refuted the preregistered 60% threshold. Gustafsson chooses states to make the ordering of the two passes agree. A symmetric result can still disagree with known long-context output.
- **Even padding halved odd padding’s endpoint error in all 54 reflected histories.** The matching symmetry favors even padding. For the 64-point quickstart case it retained every sample within 0.01, while odd padding needed 11 samples removed from each end and Gustafsson needed 7.
- **Every configuration had an endpoint whose upper/lower reference half-gap exceeded 0.20.** The smallest such bound was 0.3196. For two admissible references u and l at one index, max(|z−u|,|z−l|) ≥ |u−l|/2 for every shared prediction z. Extending the result to a particular physical instrument requires knowing whether both histories are plausible.
- **The error can rise after an early threshold crossing.** The lower panel shows the bound almost reaching zero around sample 9 and then increasing toward the center. The reported margin tests every retained sample. Among 270 history/configuration pairs per method, no nonempty symmetric interval met the tolerance in 51 odd, 44 even, 44 constant and 49 Gustafsson cases.

Median of the larger absolute endpoint error across the 54 configurations within each history:

| Unseen history | Odd | Even | Constant | Gustafsson |
|---|---:|---:|---:|---:|
| Harmonic | 0.2629 | 0.2888 | 0.2167 | 0.2936 |
| Held | 0.1397 | 0.1437 | 0.0004 | 0.1380 |
| Repeated reflection | 0.3139 | 0.0157 | 0.1646 | 0.0672 |
| Hidden +1 | 0.4382 | 0.5094 | 0.4217 | 0.4976 |
| Hidden −1 | 0.5170 | 0.4232 | 0.4213 | 0.4065 |

Counts are deterministic design-cell counts. The upper/lower divergence repeats across phases because the filter is linear and the hidden input difference is fixed. There are 18 distinct length/filter combinations for the bound. No observation noise, empirical prior over histories, or performance claim about other filters is included.

## Data and verification

[Protocol and three sources](PROTOCOL.md) contains the registered scope, complete hypotheses, acceptance criteria and limitations. [Decisions](evidence/study/decisions.json) records the results from 1,080 runs. The maximum reference change on doubling context was 5.17×10⁻¹⁵ and the largest discrepancy from analytic harmonic attenuation was 5.45×10⁻¹⁵ (both rounded upward). In the fixed panel the reference uses 512 and 1,024 samples on each side. Custom cutoffs below 0.06 proportionately increase those contexts before validation.

| Output | How to read it |
|---|---|
| [cases.csv](evidence/study/cases.csv) | One row per length, phase, order, cutoff, history and method. A blank trim means no nonempty interior meets the 0.01 tolerance. Blank oracle delta means the harmonic closed form does not apply. |
| [samples.csv.gz](evidence/study/samples.csv.gz) | 20,160 rows with input, long reference, four estimates and each signed estimate-minus-reference error. Both edge distances are in samples, starting at zero. |
| [twins.csv.gz](evidence/study/twins.csv.gz) | 4,032 pointwise upper/lower pairs and half-gaps. |
| [twin-demo.csv](evidence/twin-demo.csv) | Uncompressed 32-point example used for the illustrated lower bound. |
| [V0 probe](evidence/v0_probe.py) and [output](evidence/v0.json) | Standalone first test of the indistinguishable-history mechanism before scaling to the panel. |

V1 added the full factorial sweep, analytical harmonic cross-check, custom-case inspection, validated margins and reproducible figure. The six tests include exhaustive small-array margin checks and an independent harmonic gain calculation. Rebuilding the fixed study in a clean temporary directory reproduced each output byte for byte. The next comparison to investigate is how changing the finite padding length alters the margin on the same histories, retaining the frozen default-length study.

The code, generated fixtures and figures are released under the [MIT license](LICENSE). Packages are used as installed and carry their own licenses: [NumPy](https://numpy.org/doc/stable/license.html), [SciPy](https://docs.scipy.org/doc/scipy/reference/index.html#license-information), and [Matplotlib](https://matplotlib.org/stable/project/license.html). No recordings or externally sourced figure assets are used.

### V2 独立审查修正

将端点下界向下截取到 0.48679，保留严格的不等式。绘图命令在输出前逐条核对两种延拓的 32 个不同采样点，并拒绝缺行、重行及非有限值，避免把空数据绘成有效示例。数值面板及假设判定未改变。

### V3 · 延拓多长才合适

`python edge_echo.py inspect --length 32 --order 4 --cutoff .06 --pad-length 31` 可单独改变延拓长度。Gustafsson 方法不使用此参数。运行 `python padding_sweep.py` 可重算 810 组配对比较。相同输入和长历史参考下，奇反射把默认延拓加到观测长度减一，在 270 例中改善 119 例、恶化 151 例。偶反射改善 157 例、恶化 113 例（差异阈值为 10⁻¹²）。增加延拓长度没有一致地减少端点误差。此敏感性分析独立于原有三项假设。[逐例数据](evidence/padding.csv)

## 独立复验

[问题与文献](reviews/literature.md) · [方法与实现](reviews/method.md) · [独立复现](reviews/replication.md) · [最终复验](reviews/final.md)
