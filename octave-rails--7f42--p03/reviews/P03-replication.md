# P03 独立复现与反例审查

审查任务为 `/root/review_replication`，批次 20261201-7f42d6a9。首审版本 `9580ca95ecbbea14958a8a00cf356567782d260e`，复验版本 `4fcbc20f260cc8779c1b478985745b947cb1b69e`。Linux x86_64 6.18.64、Python 3.12.14、NumPy 2.3.5、SciPy 1.17.0。所有命令均在冻结副本的私有临时目录执行。审查者未参与项目实现。

## 实验及独立计算

```sh
python -m unittest -v
python octave.py study --out repro
python boundaries.py --out repro
python octave.py case --pair 4 --audio demo.wav --pairs pairs.csv
python measure_audio.py demo.wav pairs.csv --pair 4
```

3,024 行逐方法数据、36 行条件、汇总、指数扫描、过渡区间以及三段音频的 WAV 均与归档逐字节一致。重新从 PCM 测得 5.781089、5.251694、0.133296 Hz，与 CSV 符合。九个刚度组合给出的指数转折均在报告的 1.4215 至 1.5366 范围。

另按登记的实测第一分音归一频率式直接构造数组，在 [0.8,1.2] 用 SciPy 有界数值极小化求调音比例，避开项目内的闭式求解。所有 36 组留出 RMS 与表格一致（相对容差 1e−9，绝对容差 1e−10）。奇数组训练、p=0.65 的降幅为 41.592%–46.781%，p=2 仅为 7.941%–9.403%；预设条件达到 9/18，低于 12/18。交换训练分组使陡降谱的收益降为 −54.236% 至 −54.078%。第一对调法始终观察第一对，故偶数组训练的参照具有此项结构优势。刚度配比为 4 时各对可同时精确配准，与理论控制一致。测试关注模拟谱与 Hz 指标；未对真实钢琴录音、听感或参考论文的实验独立复现。

## 波形验证的假阳性（中等，已关闭）

首审版在以下实验中错误验证静音。验证带宽下限为 .05 Hz，绝对允许误差为 .125 Hz。生成一个预期拍频 .066279 Hz 的第三段，然后将之静音。

```sh
python octave.py case --b-low .0001 --b-upper .0002 --pair 4 --audio small.wav --pairs small.csv
python - <<'PY'
from scipy.io import wavfile
rate,x=wavfile.read('small.wav')
x[17*rate:]=0
wavfile.write('silent-third.wav',rate,x)
PY
python measure_audio.py silent-third.wav small.csv --pair 4
```

首审版报告测量值 0 Hz、R²=1、状态 pass，整体退出码 0。要求对没有可测包络调制的片段报告无法估计，并让校验失败。修正版以同一份畸变 WAV 复验，前两段通过，第三段给出 “no measurable modulation” 并以 1 退出。再运行原始 WAV 校验，三个频率仍通过。修正版 5 项测试通过，主实验全量逐行数据与存档一致。

**结论：通过复现审查。** 原定网格上的否定结果成立；其他音域、真实击弦谱形和听者偏好仍属于外推范围。
