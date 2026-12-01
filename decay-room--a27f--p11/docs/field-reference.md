# 用真实楼梯间录音复现

OpenAIR 的 Spring Lane Building 数据包含建物内多个声源和接收点。这里使用 `stairwell_ir_stereo_trimmed.wav`。资料记载声源位于二楼平台，接收点位于一楼平台。Genelec 8030 播放 20 秒对数扫频，Soundfield ST350 接收。已解卷积的双声道响应为 44.1 kHz、24 位整数 PCM，时长 5 秒。记录由 OpenAIR / Audiolab, University of York 提供，仓库仅附数值和衍生曲线。[原始数据目录](https://webfiles.york.ac.uk/OPENAIR/IRs/spring-lane-building-university-york/) · [现场与设备说明](https://webfiles.york.ac.uk/OPENAIR/IRs/spring-lane-building-university-york/Read%20Me.txt)

从项目目录运行以下命令，使用下载到本地的原始文件，不作重采样、滤波或声道混合。程序从文件首帧起算。在不同的录音中，应依据该录音的直达声选择起点。

```sh
curl -fL -o spring-lane.wav https://webfiles.york.ac.uk/OPENAIR/IRs/spring-lane-building-university-york/stereo/stairwell_ir_stereo_trimmed.wav
echo '14216b711e12c56ab95c47ef463db19a173d5d2525e320a93ecee3ae8846a2a9  spring-lane.wav' | sha256sum -c -
python decay.py spring-lane.wav --channel 1 --curve york.csv > york.json
python decay.py spring-lane.wav --channel 2 > york-right.json
python plot_report.py york.json york.csv york.png --title 'Spring Lane stairwell · left channel'
```

SciPy 与 NumPy 可用于另行解码、积分和线性回归。运行 `python reference_check.py spring-lane.wav` 及 `python reference_check.py spring-lane.wav --channel 2`。该对照只核验通过筛选的斜率；噪声筛选策略通过合成录音检验。SciPy 读此文件时会跳过一个非音频元数据块并提示。六个结果的最大绝对差小于 0.000001 秒。[左声道计算](../evidence/york-scipy-left.txt) · [右声道计算](../evidence/york-scipy-right.txt)

| 通道 | EDT / s | T20 / s | T30 / s |
| --- | ---: | ---: | ---: |
| 1 | 2.275770 | 2.208295 | 2.230507 |
| 2 | 2.292839 | 2.175504 | 2.282748 |

此处比较相同输入、相同拟合窗口的两个数值实现。声源/接收点和频谱都会影响混响测量，单一录音无法给出整座建筑的真值。[完整左声道报告](../evidence/york-left.json) · [完整右声道报告](../evidence/york-right.json)
