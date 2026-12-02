# 播放检查

在成品上调用 FFplay，实际走过解码、播放器时钟与 SDL 音频输出流程。36 秒主轨定位至 13 秒播放 2 秒，对照带从头播放 5 秒，两次正常退出。另检查电影中第二章 13.60 秒处的实帧，游标进入上滑音的第一个缺口，目标行变空，遮蔽行出现短脉冲。

```sh
SDL_AUDIODRIVER=dummy ffplay -v error -autoexit -nodisp -ss 13 -t 2 release/01-missing-strand.wav
SDL_AUDIODRIVER=dummy ffplay -v error -autoexit -nodisp -t 5 release/quick-comparison.wav
```

此环境没有实体音频设备。将第一章片段送到模型的音频通道时，运行时明确返回“不支持音频输入”。这些记录能证实播放链路、帧和信号，未覆盖实体耳机试听或听众感受。成品 WAV 和 MP4 保留供实际听者判断。
