# 小字解码室

把一段单声部五音乐句变成候选谱面。打开逐帧记录，可以查到两个连续的 C 是在哪段空白处分开的。适合正在学习 CTC 的读者用自己的短 WAV 核对解码步骤。全部运算在本机完成，模型、乐句和参考时间都随项目提供。

## 听一遍，然后解码

使用 Python 3.12 和 NumPy，在支持普通文件硬链接的本地文件系统上保存输出。实测版本为 Python 3.12.14、NumPy 2.3.5。在本目录运行以下命令。已有 NumPy 的环境可以直接运行第二行。

```sh
python -m pip install -r requirements.txt
python ledger.py decode examples/frame-model.json examples/repeat.wav
```

[听示例 WAV](examples/repeat.wav) 的首选谱面是 `CCDAGE`。两次 C 之间有停顿。输出的 `alignment` 含所有空白区间，时间单位为秒，起点包含、终点排除。对照[参考边界](examples/repeat.truth.json)、[实际报告](examples/repeat.decode.json)和[逐帧表](examples/repeat.frames.csv)即可核查。

自己生成不同谱面，重新训练，退出进程后用磁盘上的模型解码。下例在当前目录创建输出文件。

```sh
python ledger.py train my-model.json --seed 18371 --phrases 48
python ledger.py synth "A G G E D C" my-score.wav --seed 83 --truth my-truth.json
python ledger.py decode my-model.json my-score.wav --beam 24 --top 5 --frames frames.csv --json result.json
```

所有命令默认新建文件。输出名已存在时，命令报错并保留原文件。需要替换已有普通文件时给相应命令加 `--force`。在 POSIX 本地文件系统上，替换会保留该文件原有的用户、组和其他用户的读写执行权限。新建文件的权限由当前进程的 umask 限定。一次导出的两项会先在各自目标目录暂存，遇到写入或发布错误时撤回本次已写的文件。输入、输出须取不同文件名，软链接、硬链接别名也会检查。多文件回滚覆盖命令收到的文件系统错误；断电或强行终止进程可能中断回滚。

`decode` 读取单声道、8 kHz、16 位无压缩 PCM WAV，长度须在 0 到 120 秒之间并含采样点。自己的录音可用音频编辑器导出成这一格式。试弹 C4、D4、E4、G4、A4，每音之间留出清晰短休止。训练只使用本项目的合成乐器。麦克风、真实乐器、复音以及人声均在验证范围之外。

## 读输出

- `greedy` 逐帧选最高后验，再合并连续同音、去掉空白。两次同音之间需要空白才会写两次。
- `candidates` 按保留下来的前缀对齐路径总质量排序，`retained_log_mass` 为其自然对数。束宽限制搜索，排序可能遗漏候选或低估其质量。`retained_mass` 汇总末帧整个束中保留的质量，未将显示出来的候选重新归一化。
- 每个候选的 `exact_log_mass` 对所有能折叠成该谱面的路径求和，包含被剪掉的路径。`retained_log_mass` 接近它时，说明搜索保留了这条谱面的大部分质量。候选仍按束搜索结果排列。
- `alignment` 是第一候选约束下得分最高的一条逐帧路径。单个音的 `start_frame` 和 `end_frame` 标出估计边界。`_` 表示空白。帧步长 20 ms，特征窗长 40 ms，末帧时间按真实录音长度截断。
- CSV 同时给出六个类别后验、帧级贪心结果和对齐标签。两种标签有时会不同。JSON 留下实际加载的模型 SHA-256，方便核对复现实验所用权重。
- `status=review` 提示复听。训练时按类别估计马氏距离平方的第 99.5 百分位，超过本类阈值的帧多于 20% 会出现 `outside_training_region`。空谱、前两名质量比低于 3、出现仅一帧的音以及束宽为 1 时也会提示。保留候选可用于检查失败。距离和分差都是启发式量，失谐测试中存在误放行。

## 核对没有出现在候选中的谱面

[听高噪乐句](examples/noisy-dd.wav)。这段录音的参考谱为 `DDAGDE`，首选谱在两个 D 之间多听出了一个 G。先把束宽设为 1，再放宽为 2。两次都用 `--check-notes` 单独核对六音参考谱。

```sh
python ledger.py decode examples/frame-model.json examples/noisy-dd.wav --beam 1 --top 1 --check-notes DDAGDE
python ledger.py decode examples/frame-model.json examples/noisy-dd.wav --beam 2 --top 2 --check-notes DDAGDE
```

|束宽|显示候选|末帧束保留质量|手动参考谱的完整对数质量|
|---:|---|---:|---:|
|1|DGDAGDE|0.643994|−1.042463|
|2|DGDAGDE、DDAGDE|0.996579|−1.042463|

`checked_score.alignment` 给出指定谱面下得分最高的逐帧路径。两个 D 分别位于第 3–10 帧和第 14–28 帧（终点排除），与合成器给出的边界一致。首选谱、其对齐和导出 CSV 仍可用于对照。单独核对的输入接受大小写和空格。要检查全空白路径，传 `--check-notes ""`。若帧数不足或所有对齐概率均为零，`possible` 为 `false`，`exact_log_mass` 为 `null`，对齐为空。完整结果含生成种子、WAV 校验和和三个束宽的候选分数。[固定实验](evidence/v3-scores.json)

## 训练与解码边界

训练器以均衡类别先验和共享收缩协方差拟合高斯判别模型。输入为基频和二次谐波的十个谱带及一维能量，监督来自合成器逐帧记录的音名。默认 48 句、每句 8 音，逐音扰动音高 ±35 音分，白噪声标准差为 0.045。模型文件包括特征定义、字表、训练配置、类中心、精度矩阵和距离阈值。前缀束搜索与约束对齐独立实现，前缀分别累积空白和非空白结束的路径。训练使用已知帧标签。对指定谱面，在相邻音之间插入空白状态，逐帧累加停留、推进一格及合法跨格路径的对数质量。相邻同音必须经过空白，回溯对齐时改取最大分数。项目没有训练端到端语音识别器，没有语料、预训练权重、联网推理或调用费用。

## 独立种子实验

```sh
python probe.py
python probe_scores.py
python -m unittest -v
python evaluate.py > my-evaluation.json
```

相同的 40 句、264 个参考音在三种条件下各测一次；模板种子 490012，录音种子 1914000–1914039，训练种子 18371。所有测试输入均经与 WAV 相同的 16 位量化。表中“放行错句”按 `decoded` 子集计数。三个条件共享谱面和相位等随机抽样，改变设定中的噪声量或失谐范围。实验的可反驳问题是，同源新乐句能否复原、加噪或偏移音高后又从哪里开始失效。

|条件|贪心整句正确|束搜索整句正确|前三命中|音符编辑率|放行错句 / 放行句|
|---|---:|---:|---:|---:|---:|
|±25 音分，噪声 0.045|40/40|40/40|40/40|0%|0/40|
|±165 音分，噪声 0.045|5/40|5/40|7/40|45.1%|7/8|
|±25 音分，噪声 0.20|31/40|31/40|36/40|4.9%|0/0|

本次相同模型与束宽下，贪心与束搜索的整句正确数相同。候选的用途可见于高噪条件，有五句的正确谱面在第二或第三位。失谐种子 1914000 的参考为 DGGCGD，第一候选 CGGCAC 有三个错音，系统提示复听。高噪种子 1914005 的 ACADAGC 被插入 G 与 C，变成 AGCADCAGC。高噪条件共 13 次插入，零删音和替换。正常条件在整句正确的 528 个边界上平均绝对误差为 0 ms，本实验使用与帧网格对齐的合成边界。完整逐句候选、错分矩阵、编辑和边界统计见[原始评估](evidence/held-out.json)。

## 参照、权利与维护

查阅日期为 2026-12-01 UTC。以下资料用于核对方法与教学中的操作流程。

|参照与具体位置|读者可以借鉴的操作|本项目实现与差距|
|---|---|---|
|Awni Hannun《Sequence Modeling With CTC》的 Alignment、Inference 和 Implementation Tips。 [Distill](https://distill.pub/2017/ctc/)|学习者手动折叠路径、比较贪心和合并后的路径质量，再用独立算法核查解码分数。|可听同音乐句、查看帧表，对照剪枝质量与完整前向求和值。短矩阵用独立枚举逐项核查。|
|Moto Hira 的 Forced Alignment with Wav2Vec2 教程中 Overview 与逐帧概率、回溯步骤。 [TorchAudio](https://docs.pytorch.org/audio/stable/tutorials/forced_alignment_tutorial.html)|从波形获得逐帧分布，沿网格回溯时间段，对照原录音。|导出 CSV 和时间段，小乐器给出可对照的真值时刻。未覆盖自然语音和字词对齐。|
|Kensho 的 pyctcdecode README 中 Main Features、Quick Start 与 Why pyctcdecode。 [GitHub](https://github.com/kensho-technologies/pyctcdecode)|用字表解码后验、提取帧位置、比较束宽和错误率。|提供本地可调束宽、候选和时间位置；词典、语言模型和实时流式解码超出五音任务。|
|Caroline Chen 的 ASR Inference with CTC Decoder，Overview 与解码器设置。 [TorchAudio 2.8](https://docs.pytorch.org/audio/2.8.0/tutorials/asr_inference_with_ctc_decoder_tutorial.html)|给定发射分数，检查束的逐步剪枝和词典、语言模型对输出的影响。|五音符号表固定，可在相同模型上比较贪心与束搜索。|

源代码、测试、合成器、模型、样本 WAV、CSV、JSON 和中文说明均为本项目原创，无外部音频或权重。项目内原创文件按 [MIT 许可](LICENSE) 提供，NumPy 独立使用其上游 BSD 许可证，发行目录不包含 NumPy。实现使用 Python 标准库及 NumPy，查询原始资料使用联网检索。登记负责人为 P15，目录为 `projects/ledger-ctc--3eeb--p15`。阶段记录见[验证日志](evidence/stages.md)。
