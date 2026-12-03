# 阶段记录

## V0 · 一圈到底多久重复

目标是先判断同样 24 个孔能否产生不同的最小重复时间，避免直接把每秒过孔数作为音高标签。批次主代理提供独立的 720 格解析探针；P14 负责人接手后执行下列命令，对比退出码为 0。原始数据见 [v0-periods.json](v0-periods.json)。

```sh
python evidence/period_probe.py | diff -u evidence/v0-periods.json -
```

每秒十转时，四种格局依次得 240、360、80、10 Hz 的几何重复率，谱峰依次为 240、360、560、560 Hz。V0 采用单圈理想压力样本，尚未处理实际音频、变速、乐句、解码或听者判断。

## V1 · 把盘写成音乐

目标是让创作者能从一张谱生成一部三段曲，编辑孔距或气门后重听，并让另一名听者先记录感知再揭晓。这一版录入三个原创乐段，加入全曲连续相位、七轨独立吹奏、四种包络和四倍过采样，也生成两张可打印图版及匿名试听包。

- 成品导出后以 FFprobe 7.1.5 与独立的 SciPy WAV 解码路径复核。PCM16 双声道、48 kHz、1,748,571 帧，全长 36.4285625 秒。三段均双声道有声，峰值 −1.50 dBFS，全体收气区间核实有连续 1.46 秒精确数字零。[解码识别](ffprobe.json) · [逐段电平与帧数](v1-checks.json)
- 解码匿名 WAV 的稳态片段后，把波形重采样到 144 kHz，逐格平移以找最早重复。0.25–1.25 秒的非直流 FFT 与 V0 结论吻合。错孔相距 12.5 ms 的相对波形误差为 0.24970，整圈移位误差为零。四音的稳态 RMS 差不足 0.001 dB。[实测时域/频域图](periods.png)
- 窄孔压力测试按 [预设口径](criteria.md) 完成。相对 32 倍过采样参考，直接取样的 RMS 误差为 0.01111；四倍过采样与 FIR 为 0.00003889。相位结点、跨结点积分及首尾都与独立积分比较。
- 经命令行把 `home` 轨从等距改为八组三连、另一轨孔宽调至五格、首个回答拉至 0.85 拍；导出的盘图、吹奏谱、曲子均改变。改后该轨仍 24 孔，声波实测峰由 240 升为 560 Hz。原谱重新导出则八项文件逐一哈希相符。另验六种坏谱、失败后同路径重试、保护已有听记、播放索引越界。
- 两张 SVG 经 Inkscape 实际栅格化并目检；盘片的 180° 标记曾碰到页尾分隔线，已上移并重查。[盘图实绘](disc-preview.png) · [谱面实绘](valves-preview.png)

主要实跑命令包括以下各项。

```sh
python aperture.py render examples/triptych.json my-edition
python evidence/verify.py --report my-checks.json --chart my-periods.png
ffprobe -v error -show_entries stream=sample_rate,codec_name,duration,channels -of json demo/triptych.wav
ffmpeg -v error -i demo/triptych.wav -f null -
ffmpeg -v error -i demo/blind.wav -f null -
SDL_AUDIODRIVER=dummy python aperture.py listen demo --movement 2
SDL_AUDIODRIVER=dummy python aperture.py listen demo --blind
```

当前环境没有物理音频端点。完整母带和盲听包已经解码，FFplay 的分段播放与盲听路径在 SDL 虚拟输出上实时走通。另从三段抽取了共 12 秒试听片段，当前模型通道无法接收音频输入；没有写入人工听后结论。听记卡留空，供实际听者据自身体验填写。相位与谱峰验证限于本版数字模型。
