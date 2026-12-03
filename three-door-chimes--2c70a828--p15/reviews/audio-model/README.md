# 分段音频的独立机器听辨记录

批次主智能体将三段已渲染的 WAV 逐一解码为内存中的浮点音频，按第三、第一、第二段顺序送入固定的 CoNeTTE 模型。推理输入包含声波和采样率，标题、乐谱、时码说明及文件名均未送入模型。模型对 V1 和 V3 的开头都返回了节奏性的木琴敲击，对其余两段都返回了合成器标签。它没有描述结尾四击的次序，也没有凭文字描述区分 V2 到 V3 的调谐。因此这些结果仅为音色线索；人类在耳机上能否认出动机仍待听辨。

[原版返回值](v1.json) · [调谐终版返回值](v3.json) · [实际推理脚本](caption.py)

使用 Python 3.10.22、torch 1.13.1+cpu、torchaudio 0.13.1+cpu、conette 0.4.0。模型权重来自 [Labbeti/conette 固定版本](https://huggingface.co/Labbeti/conette/tree/f7c6d0338832ee22df1e7c9d579cf5911a1a115d)。下载 config.json 和 pytorch_model.bin 到同一目录，SHA-256 分别为 631015186a12621c3398cb6f1dc3219db5a9f38611421f5e8f116f333dab407f 和 271b9f4409ebbceaa0d5fe5319069a3a56e269ab0b868616d7e23f5145cc0ce2。另安装 en_core_web_sm 3.7.1、NLTK stopwords，下载 [AudioSet 标签到目录](https://storage.googleapis.com/us_audioset/youtube_corpus/v1/csv/class_labels_indices.csv)。在项目目录中执行：

```sh
python reviews/audio-model/caption.py /path/to/weights /path/to/audioset audio/03-vacancy.wav audio/01-palm.wav audio/02-corridor.wav
```

脚本只用于重做本项补充评估。播放或渲染作品无需安装上述模型。
