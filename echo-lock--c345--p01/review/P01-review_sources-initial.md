# P01 首轮独立评审 · 研究问题与文献

评审任务 `/root/review_sources`，未参与 P01 实现。审查提交 `d1f130cea1751b0107352161ba558cde0cabe5e5`，由独立归档目录 `/tmp/p01-review-se_3xe2g/echo-lock--c345--p01` 运行，Python 3.12.14。对照较早的研究记录 `4164ab8:_lab/batches/20261201-c345d13252/discovery/lab-p01-discovery.md`，所定 8 dB、AR(1)、回声比 0.8、准确率差 +5 个百分点、每格 128 次与本轮一致。

## 原理和独立检查

- Knapp–Carter 所讨论的频率加权相关峰估计与两法的比较设计吻合。SciPy 明确给出输入及共轭顺序。我用 `scipy.signal.correlate(obs-obs.mean(),ref-ref.mean(),method="direct")` 对收到的演示 CSV 重新计算，±20 点内峰在 +3，和交付一致。ReSpeaker 示例按互谱幅度归一后对绝对峰取最大，本作选择有符号最大峰，适用条件为同极性。建议参考表也写明峰选择的这项差别。[原论文](https://doi.org/10.1109/TASSP.1976.1162830) · [SciPy](https://docs.scipy.org/doc/scipy/reference/generated/scipy.signal.correlate.html) · [ReSpeaker 源码](https://raw.githubusercontent.com/respeaker/mic_array/master/gcc_phat.py)
- `python3 verify.py` 通过 41 个已知延迟与 2304 条试验。独立用 `csv.DictReader` 对主条件按“均中、仅普通中、仅 PHAT 中、均未中”交叉计数为 84、14、20、10。差 (20−14)/128=4.6875 个百分点，低于预设目标。置信区间跨过零和 5，README 对本次点估计未达和总体差异不确定的区分准确。
- 研究问题可在给定生成模型内反驳。PHAT 在该格有更多直接路径命中和更多反射附近估计，绝对误差也更大，几者可以同时发生。演示错例来自格 17，展示强反射，不影响格 16 的主终点。

## 需修改

1. `README.md` 首段将“估计距反射位置 ≤1”直接等同于“把反射当成直达”的频率。实际指标是邻域中落点的频率，弱信噪条件有偶然邻近。复现步骤是对每个 `evidence/trials.csv` 的有回声种子另调用 `synth(shape,snr,0,seed)`，保留其随机源、噪声和虚拟反射位置，调用 `estimate`，再数预测离虚拟反射 ≤1。在 AR95、−6 dB、0.8 格，关闭回声后普通法仍有 5/128，PHAT 有 10/128；有回声时分别 19/128、20/128。主条件的对应计数为 0 和 0，对应有回声时 11 和 23。建议定义为反射邻域错估，注明个别路径归因需额外的对照，或补充上述同种子消融；不要把两种条件计数之差直接称为逐例因果归因。

判断为主实验与文献定位通过，低信噪结果的机制解释需收窄。建议保留本轮真实的未达标结果。
