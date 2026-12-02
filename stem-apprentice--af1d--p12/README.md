# Stem Apprentice · 从独奏录音学习鼓组分轨

手上有一条鼓组 loop 和同套音色的几次独奏敲击？把独奏按乐器放进文件夹，训练一次，就能把同套鼓的混音导出成时间对齐的 WAV。在 DAW 把所有分轨从第 0 个采样点一起播放，拉低踩镲或给军鼓单独加混响。

**先听成品。** 11 秒对照带的五段依次为原混音、底鼓、军鼓、踩镲、关闭踩镲后的合奏。每段 2 秒，间隔 0.25 秒，所有片段用同一电平。[对照带 WAV](evidence/audit/audition.wav) · [完整混音](evidence/session/kit/mix.wav) · [底鼓](evidence/session/kit/stems/kick.wav) · [军鼓](evidence/session/kit/stems/snare.wav) · [踩镲](evidence/session/kit/stems/hat.wav)

## 用自己的录音

使用 Python 3.10+、NumPy 和 SciPy。运行阶段全程在本地，模型经独奏录音生成。以下命令从本目录执行。

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt

# 可直接使用随附样例试跑，输出位置须为新路径
python stem.py train evidence/session/kit/solo my-kit.npz --templates 3
python stem.py inspect my-kit.npz
python stem.py split my-kit.npz evidence/session/kit/mix.wav my-stems
```

1. 准备类似 `solo/kick/soft.wav`、`solo/kick/loud.wav`、`solo/snare/rim.wav` 的目录，每个子目录放同一件乐器。建议录齐不同力度、起音和尾声。2–32 个类别可自行命名，首字符是字母或数字，也可在其后使用下划线和短横线。支持单声道或双声道 PCM / IEEE 浮点 WAV，采样率在 8–192 kHz，同次训练及推理须一致。
2. 以自己的 `solo` 路径替换示例路径。`--templates` 是每件乐器的模板数，可取 1–12。一个模型可在多条 loop 上复用，只需保留 NPZ。
3. 将混合鼓录音送入 `split`。导出目录内每个标签对应一个 PCM16 WAV，保留输入采样率、声道和长度。`report.json` 给出公共导出增益、幅度谱相对误差和实际回读 WAV 的重混峰值误差。若 `common_output_gain` 小于 1，所有分轨都做了同样的衰减，逆增益可还原原混音电平。每次使用新的输出目录或模型名可保留先前版本。

## 分离原理

每类独奏按约 32 ms 的正弦窗分析，步长为窗长的四分之一。过滤近静音帧后将谱归一化，在差异较大的实测谱上初始化模板，交替更新非负模板与激活 50 轮。推理固定全部模板，仅更新混音的非负激活（默认 60 轮，可用 `--iterations` 更改）。每类重建幅度的平方占总和的比例成为软掩码。掩码保留混音的相位，逆变换、加窗叠加、校正窗平方和，得到可播放的分轨。立体声用两声道谱的均方根拟合、共享同一套掩码，各自保留相位。

适用范围是短的、只包含已知类别的打击乐 loop。模型按频谱区分声音；强混响、另一个鼓组、同音色复制层和完整歌曲里的其他乐器都会造成串音。所有频点必须分给已有类别。谱拟合误差反映模型对幅度谱的解释程度；即使分轨相加精确，标签归属仍可能完全错误。算法按块推理，内存仍随整段音频和分轨数量增长。

## 留出录音与失败案例

训练集含每种鼓 4 个独奏样本。4 秒测试段使用独立随机种子重合成敲击，包含一起落下的底鼓与踩镲、力度变化和 16 分音符。跟随附干声比较，SI-SDR 衡量去均值后估计波形中目标投影相对剩余误差的能量比，越高越好。基线是直接把原始混音当作每件乐器的分轨。[测试混音及真值](evidence/session/kit/) · [完整数据](evidence/session/metrics.json)

| 乐器 | 原混音 SI-SDR (dB) | 导出 SI-SDR (dB) | 提升 (dB) | 目标静音段串音相对混音 (dB) |
|---|---:|---:|---:|---:|
| 底鼓 | 6.82 | 30.34 | 23.52 | −26.48 |
| 军鼓 | −9.30 | 16.14 | 25.44 | −42.17 |
| 踩镲 | −11.49 | 14.53 | 26.01 | −39.98 |

串音指标仅在目标源均方根低于其峰值帧 45 dB、混音仍活跃的 10 ms 帧上计算。底鼓、军鼓、踩镲各有 81、194、53 帧符合条件。三轨回读后均无满幅采样，重混最大误差为 1 个 PCM16 量化单位。该测试覆盖同一合成器族的新敲击；没有真人录音室鼓组盲听成绩。[波形质量记录](evidence/audit/quality.json)

**反例。** 让两个不同节奏都演奏相同音色的军鼓，再给两个标签完全相同的独奏训练样本。两组谱模板重合，两个估计都趋向混音的一半。两路 SI-SDR 提升均为 0.00 dB，而重混峰值误差仍仅为一个量化单位。[失败混音](evidence/session/identical-timbre/mix.wav) · [估计](evidence/session/identical-timbre/stems/left_drum.wav) · [相应真值](evidence/session/identical-timbre/truth/left_drum.wav)

## 加入未知噪声后还能用吗？

在另外五条新节奏上，以同样独奏学习的固定频率掩码为对照。无附加噪声时，逐帧模型的配对 SI-SDR 提升中位数为 8.84 dB；混音与背景噪声等能量时，提升只剩 0.60 dB，军鼓的绝对中位分数降至 −6.40 dB。两种方法的分轨仍能在一个量化单位以内重建输入。应分别试听各轨，尤其是想静音时容易留下的噪声。[五档曲线与方法](evidence/V2-V3.md) · [6 dB 混音](evidence/noise/mix-6dB.wav) · [模型提取的踩镲](evidence/noise/hat-nmf.wav)

## 复现与核查

```sh
python -m unittest -v
python stem.py demo fresh-session
python audit.py fresh-session fresh-audit
python robustness.py fresh-noise
ffmpeg -v error -i fresh-audit/audition.wav -f null -
```

前四条命令只需项目依赖；最后一条用可选的 FFmpeg 独立解码听段。重新生成的目录包含训练、模型、混音、参考干声、输出分轨以及按标签计分的 JSON。[预先确定的验收要求](evidence/acceptance.md) · [V1 交付记录](evidence/V1.md)

## 需求与参考

- **需求实录。** 有 MPC 用户想偶尔静音音频 loop 的踩镲或底鼓，并明确反馈逐段切片难以单独取出每一件乐器。由此设计了对齐分轨和去踩镲演示。用户是否拥有同套独奏录音是本项目的使用前提，原帖没有证实这一点。[原始需求讨论](https://www.reddit.com/r/beatmakers/comments/1puxplh/how_to_separate_drum_tracks/)
- **Dittmar 与 Gärtner，DAFx 2014。** 作者用 NMF 对复音鼓录音做转录与分离，并修改更新规则以跟踪随时间变化的频谱。这里用多个固定模板表示起音与尾声，优先提供可保存、可重跑的离线 WAV 工作流。[论文与摘要](https://www.dafx.de/paper-archive/details/pyk5GMCs81VoCRSlDz28kw)
- **Müller，FMP 音频分解。** 示例将乐谱导引的激活按左右手分组，用分组后的谱估计做音频重建。本工具的分组来自训练文件夹名，输入混音无需乐谱或击打时间标注。[NMF-Based Audio Decomposition](https://www.audiolabs-erlangen.de/resources/MIR/FMP/C8/C8S3_NMFAudioDecomp.html)
- **Le Roux 等，ICASSP 2019。** 作者说明一些 SDR 变体会产生误导，提出以比例不变的目标投影计分。这里同时报告直接混音的分数和提升，并用回读峰值误差检查 SI-SDR 忽略的绝对电平。[SDR – Half-Baked or Well Done?](https://research.google/pubs/sdr-half-baked-or-well-done/)
- **鼓分轨工具对照。** inagoy/drumsep 发布了将鼓轨分成底鼓、军鼓、镲片、通鼓的 Hybrid Demucs 模型。它印证了“一轨进入、多轨导出”的工作方式；这里的类别由用户提供，各项目使用不同数据，分数不能直接横比。[drumsep](https://github.com/inagoy/drumsep)

代码、原创合成的 WAV 和由其训练的模型随项目采用 MIT 许可证。依赖独立发行，NumPy 和 SciPy 主体均采用 BSD-3-Clause，附带组件的许可证随各发行包提供。[项目许可证](LICENSE)

[独立复验](../_lab/batches/20261201-af1d1e5384/reviews/P12-final.md) · [本批运行验证](../_lab/batches/20261201-af1d1e5384/verification.md) · [批次交付报告](../_lab/batches/20261201-af1d1e5384/report.md)
