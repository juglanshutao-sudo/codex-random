# P12 终审 · 非八度映射与实际收发

**通过。** /root/p06 于 2026-12-03 复验冻结版本 1e440c93fde6c6d08225d2419e0ca2f3e43f975a。将 38 个文件逐项比对 Git blob SHA-1，在独立临时副本运行 Python 3.12.14、FluidSynth 和 ffplay。核对 V1 意见、当前源码、输入谱和随附对听成品。

**同一键谱、两套映射。** 对 N=2、3 分别执行以下命令，OUT 各用一个新目录：

```sh
python -B foundry.py build examples/stair.scl examples/stair.kbm OUT --program N --chunk 4 --stride N
python -B foundry.py play-score OUT/tuning.syx examples/stair.csv OUT/stair.wav
diff -qr demo/strideN OUT
python -B evidence/receiver.py OUT/tuning.syx --program N --audit OUT/keys.csv
python -B evidence/playback.py OUT/stair.wav
```

各生成 10 个映射键、64 字节、7 次发声与一拍空槽。两次目录比较均逐字节相同。将两份 SysEx 各送入 FluidSynth 2 号和 3 号程序，分别重读 128 键与审计表比较，最大差均为 0.000000000 音分。两首 4.876 秒 WAV 均经 ffplay/SDL 磁盘设备实时播放，两份回采各自找到了源音频全部 312,064 个连续 PCM 字节。

**旧映射反例已修复。** 取示例 SCL 的三级不等音阶 100、300、770 音分，参考键 60 为 220 Hz，四键循环槽为 0、1、x、2。步幅 2 时，65 和 57 分别落在第 3 和 −1 级，算得 +770 与 −470 音分；步幅 3 时变为 +870 与 −670。独立从生成的 WAV 提取每拍第 0.11 至 0.33 秒，加 Hann 窗、262144 点 FFT 并在谱峰邻域对数幅度作二次插值，避开作者的过零估计。步幅 2 的 57 和 65 分别测得 167.694542 与 343.228939 Hz，步幅 3 则为 149.398848 与 363.638400 Hz。两首七个发声音与手算级号的最大绝对误差为 0.00136、0.00144 音分，两处空槽测量窗均为全零。

**最高键与格式错误。** 沿用 V1 的手制字节 `F0 7F 7F 08 02 00 01 7F 7F 00 00 F7`，乐谱仅一行 `0,127,1,1`。新版 32 kHz WAV 峰值为 26,500，单独截窗 FFT 的谱峰为 12543.823 Hz，与基频 12543.854 Hz 相符。依次删掉 gain、添一列、把时值设为 nan，三次均退出 2 且指出 score line 2，无 Python 回溯。`PYTHONDONTWRITEBYTECODE=1 python -B -m unittest -q` 的 10 项测试均通过。

通过范围覆盖规定的级号展开语义、SysEx 文件、软件合成器接收与数字音频播放。本环境没有实物 MIDI 音源或可供评审人聆听的扬声器，未评估硬件时序和主观听感。签名 /root/p06。
