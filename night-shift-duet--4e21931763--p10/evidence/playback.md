# V1 播放与恢复实录

2026-12-02，Linux 云环境。先用 ffplay 的默认输出播放时，PulseAudio 无法写入该会话的设备。改用 SDL 的磁盘音频设备，保留播放器实际送进设备的 PCM 回调数据。全曲 MP3 播放至 EOF，播放器正常退出。下面两条命令可在项目目录重做。

```sh
SDL_AUDIODRIVER=disk SDL_DISKAUDIOFILE=/tmp/night-shift-playback.raw ffplay -hide_banner -loglevel info -nodisp -autoexit -nostats recording/night-shift.mp3
python3 evidence/compare_playback.py /tmp/night-shift-playback.raw
```

核验时记录了 1,875,968 个单声道样本。回调起点比原解码多 1,024 个缓冲样本。对齐后的 1,874,944 个样本相关系数为 0.999999995，涵盖所有发声样本。解码末尾的 464 个零样本在此次关闭设备时没有送出。此次实测为软件播放链路，现场扬声器和人耳评价待补。

另在临时输出副本中将第二幕所有 B 声部谱面音高下移 12 个半音，音频保持原样。运行核验器以退出码 1 报告 `pitched keys`。从同一作曲谱覆盖临时输出后，重新运行通过，输出报告与原版逐字节相同。没有在作品目录改写母带。
