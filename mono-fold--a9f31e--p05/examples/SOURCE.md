## 实录

Bird Whistling, Robin, Single, 13.wav，InspectorJ 于 2018-05-09 以 Zoom H6 XY 立体声录制。素材和本目录内音频改编按 CC BY 3.0 再分发。感谢原作者。[原始发布页](https://freesound.org/people/InspectorJ/sounds/456440/) · [许可证](https://creativecommons.org/licenses/by/3.0/) · [Librosa 样本说明原文](RECORDING-LICENSE.txt)

本批通过 Librosa 下载其双声道高质量 Ogg 副本，原 SHA-256 为 a3b3ecf749befde43bdf35f839fdcb8d399a4deb5666de6f399c35ce12936baa，与 [Librosa registry](https://github.com/librosa/librosa/blob/main/librosa/util/example_data/registry.txt) 一致。FFmpeg 7.1.5 将 44.1 kHz 源转换为 16 kHz 双声道 PCM16。可在新目录重建。

```sh
curl -fL https://librosa.org/data/audio/456440__inspectorj__bird-whistling-robin-single-13.hq.ogg -o bird.ogg
ffmpeg -i bird.ogg -ar 16000 -c:a pcm_s16le -map_metadata -1 -fflags +bitexact -flags:a +bitexact robin.wav
```

## 受控样例

`python3 examples/make_session.py my-session.wav` 从 robin.wav 的 0.5 至 1.5 秒取同一段录音，构造 4 个连续的一秒场景。2–3 秒制造等电平反相，其他各秒保留原声场或居中。原始实录全长 43,178 帧；受控场景 64,000 帧。试听 WAV 保留 1.75–3.25 秒，以实际 L/R 平均合成。
