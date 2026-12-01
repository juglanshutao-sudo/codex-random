# P04｜Pitch Ledger 问题与文献终审

**判定：在三条具体规则、固定单帧和合成载波真值的研究范围内通过。** V3 首页纳入初审的选峰敏感性，并区分载波基频、有限录音和主观听感。H1 仍用事前指定的最强离散相关峰作对照。H2 明确在同一门限下改变信噪比，未推断改变门限本身的因果效应。文稿继续说明 YIN 型单帧简化处和 Praat 的功能差异。[YIN 原论文 §II](https://www.ee.columbia.edu/~dpwe/e6820/papers/deChevK02-yin.pdf) · [Praat 手册](https://www.fon.hum.uva.nl/praat/manual/how_to_choose_a_pitch_analysis_method.html)

从 WAV 测量已发布的弱奇 196 Hz 案例，三条规则依次报 392.096585、65.333249、391.956322 Hz。从计算入口重生成三种子数据并运行初审自写的最早近最高峰探针，另从每个种子 372 条逐例原始记录重算主次对照。普通/缺失基音三种子的正确数均为 30/12/30。弱奇高八度数均为 15/0/15，纯偶正确数均为 15/0/15。种子 8401、217、27 在 6 dB 时最早近最高峰正确数分别为 15、15、14，同条件 YIN 为 4、6、6。对每个种子，0 dB 与 20 dB 下 YIN 拒答分别为 15 和 0。

搜索边界脚本重生成的 384 行与发布表字节一致。累计原 V1 两规则的 248 条主网格记录未变。端点修正后，仍有 996 Hz 纯音使最强相关峰 0/16 正确，此限制在首页报告。负例每种子仅含三段白噪声与一个数字静音，两种分数的 0.65 均未校准到同一误报率，未见将此样本比例推广为真实听感或全体音频性能的表述。

## 复验记录

任务 20261201-a93e6c-P04，独立问题/文献组 /root/research_sources，2026-12-01 UTC。冻结版本 ba1cfdb0518f93a053353281649110ea3180b521，从该提交的项目子树独立执行 git archive 解压，结束时核对全部 90 个跟踪文件的 Git blob 哈希一致。Linux x86_64、CPython 3.12.14，数值库为 NumPy 2.3.5、Matplotlib 3.10.8。实际命令及未经改写的输出另存同次审查的文本日志。V1 探针沿用本项目 docs/reviews/sources-v1.md 中的完整代码。以下为本次新增独立检查代码，临时文件路径见日志。

```python
from csv import DictReader
from collections import Counter
from pathlib import Path
p=Path('evidence/v3')
for seed in (8401,217,27):
    rows=list(DictReader((p/str(seed)/'cases.csv').open()))
    assert len(rows)==372
    for tag,kinds,o in [('H1',('harmonic','missing_f0'),'correct'),('weak octave_up',('weak_odd',),'octave_up'),('even correct',('even_only',),'correct'),('6dB correct',('snr6',),'correct'),('0dB miss',('snr0',),'miss'),('20dB miss',('snr20',),'miss')]:
        out={m:sum(r['kind'] in kinds and r['method']==m and r['outcome']==o for r in rows) for m in ['yin','acf','acf_early']}
        print(seed,tag,out)
```
