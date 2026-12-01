# P04｜Pitch Ledger 问题与文献独立评审

问题是同一批单音在不同谐波、噪声条件下，两种规定的单帧选峰规则何时误报、拒答或选错八度。检查 README、docs/protocol.md、docs/iterations.md、estimators.py、signals.py、study.py、逐例/汇总 CSV 和 hypotheses.json。早期候选稿与正式参数协议的 Git blob 同为 041f8b26，已包括 V0、两项主假设和备选敏感性规则。

**结论。** 使用五个标称频率、三组相位的普通音/缺失基音对，默认种子得到 YIN 型规则 30/30、最大离散相关峰 12/30。0、20 dB 两端该 YIN 型规则分别拒答 15/15、0/15。两个数值判断在登记条件内成立。仅有偶次谐波时，未加包络的连续载波最低公有基频为 2f，保留微弱的奇次谐波可使它成为 f；项目的标称振荡器、标签与估计值分列有教学价值。该真值定义来自合成载波。有限时长、淡入淡出、采样量化及加噪的整个文件只近似周期，主观听感也未测量。

- **中等且影响读者判断，规则敏感性。** 按协议列出的次分析，保留相同 PCM、归一化相关曲线、合法峰、0.65 清浊门限和插值，只选最早的“峰值距最大值不超过 0.02”的候选。主组正确率从 12/30 上升为 30/30，与 YIN 持平。弱奇组高八度由 0/15 变为 15/15，纯偶组正确由 0/15 变为 15/15。另换种子 217 这三行均再现。此结果给两条具体选峰策略划出适用范围；主实验不足以支持 YIN 类对自相关类方法总体优越，或把差距都归因于平方差归一化。
- **轻微，表述和统计范围。** 首页直接称“YIN 会报”，后文已披露为固定 64 ms 帧、仅按整数位置的强度选候选并只做单帧决定的简化实现。五音三相位的配对有利于控制输入；它们以及三噪声一静音均不能给自然乐音或语音的总体误报率。两个门限数值都为 0.65，分数经过不同归一化，不能解读为相同置信概率。登记 H2 比较噪声水平下同一门限的拒答率，该比较也未单独干预门限大小。

**原文核验。** YIN 原文第 II.C–E 节用式 (8) 累积均值归一化差、优先第一个低于阈值的谷、回退到最深谷，并用抛物拟合。原文说明严格周期与实际声音的差距，另有邻时刻改进。Praat 官方手册给出弱低次谐波的合成反例，同时讨论原始和滤波自相关；其实现与本项目固定最大峰不同。mir_eval 的 melody 文档界定了有声参考上的半音一半容差、八度折叠及清浊误报口径。项目另行细分正负八度误差及拒答。[YIN 原论文](https://www.ee.columbia.edu/~dpwe/e6820/papers/deChevK02-yin.pdf) · [Praat 分析手册](https://www.fon.hum.uva.nl/praat/manual/how_to_choose_a_pitch_analysis_method.html) · [mir_eval 文档](https://mir-eval.readthedocs.io/latest/api/melody.html)

## 审核轨迹与原始结果

标识 20261201-a93e6c-P04，独立问题/文献评审 /root/research_sources，2026-12-01 UTC。快照 6bea2cf2572bace04bc3250d494e32b59d97679e。在 Linux x86_64、CPython 3.12.14，NumPy 2.3.5 上执行。审阅时按指定快照的 Git blob SHA-1 逐个验证并复制了本项目 28 个文件，测试后重新核对均一致。

在项目目录，将下面的独立探针保存为 probe.py，运行 `PYTHONPATH=. python -B probe.py`。

```python
from collections import Counter
from math import ceil
from estimators import FRAME, LOW_HZ, estimate, curves, candidates
from signals import DEFAULT_SEED, RATE, cases, central, synthesize
from study import classify
import numpy as np
for seed in (DEFAULT_SEED, 217):
    counts = Counter()
    for case in cases():
        x=central(synthesize(case,seed)[0],FRAME)
        base=estimate(x,RATE)
        rho=curves(x,ceil(RATE/LOW_HZ)+1)[1]
        peaks=candidates(-rho,RATE)
        early=None
        if peaks and np.std(x)>=0.0001:
            greatest=max(rho[k] for k,lag in peaks)
            k,lag=next((k,lag) for k,lag in peaks if rho[k]>=greatest-0.02)
            if rho[k]>=0.65:
                early=RATE/lag
        group='H1' if case.kind in ('harmonic','missing_f0') else case.kind
        for method,hz in [('yin',base['yin'].hz),('acf',base['acf'].hz),('acf earliest within 0.02',early)]:
            counts[group,method,classify(case.reference,hz)[0]]+=1
    for group,condition in [('H1','correct'),('weak_odd','octave_up'),('even_only','correct'),('snr0','miss'),('snr20','miss')]:
        print(seed,group,condition,*(f'{m}={counts[group,m,condition]}' for m in ['yin','acf','acf earliest within 0.02']))
```

本次实际终端输出，退出码 0。

```text
8401 H1 correct yin=30 acf=12 acf earliest within 0.02=30
8401 weak_odd octave_up yin=15 acf=0 acf earliest within 0.02=15
8401 even_only correct yin=15 acf=0 acf earliest within 0.02=15
8401 snr0 miss yin=15 acf=15 acf earliest within 0.02=15
8401 snr20 miss yin=0 acf=0 acf earliest within 0.02=0
217 H1 correct yin=30 acf=12 acf earliest within 0.02=30
217 weak_odd octave_up yin=15 acf=0 acf earliest within 0.02=15
217 even_only correct yin=15 acf=0 acf earliest within 0.02=15
217 snr0 miss yin=15 acf=15 acf earliest within 0.02=15
217 snr20 miss yin=0 acf=0 acf earliest within 0.02=0
```
