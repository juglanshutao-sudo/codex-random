# Comb Score · 上水

用三个音色写一首拨弦小品。左侧木弦先落下 D、A、F，右侧亮弦从第一章最后一拍接入；中段在低音的空隙间交错，末章留出最后一个 D 的衰减。整曲 8 小节、65 次拨弦、18.257 秒。可以直接播放[成曲](examples/take/master.wav)，或分别听[石阶](examples/take/01.wav)、[两股水](examples/take/02.wav)、[涟漪](examples/take/03.wav)。

## 从一行谱到一次录音

适合喜欢文本编曲、想比较两种拨弦参数的创作者。复制[原谱](examples/upstream.comb)，用文本编辑器调整音符、拨点或声像，保存后重新录制。以新目录保存每次录音，便于 A/B。Python 3.10+，NumPy 1.23+；开发实测 Python 3.12 和 NumPy 2.3.5。

```sh
python3 -m pip install numpy
cp examples/upstream.comb my.comb
python3 comb_score.py check my.comb
python3 comb_score.py render my.comb -o take-02
ffplay -nodisp -autoexit take-02/master.wav
./verify.sh
```

用已有音频播放器试听时可随时暂停。编谱工具为离线 CLI。WAV、分章帧范围及每 100 ms 两声道 RMS 一起保存在新目录中。章节从完整混音直接切取，第二章开头可能带着第一章的余响；末章保留全曲尾音。

```text
title 试弦
tempo 112
seed 7
voice wire .16 .45 1.4 .65 .30
@ 第一章
|
wire: D4! . A4? . D5+F5 . . .
```

- 每条 `voice` 依序定义名称、拨点（弦长的 .03–.97）、阻尼（0–1）、反馈目标 T60（.1–6 秒）、等功率声像（左 −1 至右 1）、线性电平（.01–1），最后可另写拾音点（.03–.97）。拾音点在半弦位置时偶次谐波较弱，移到四分之一处可恢复第二谐波。省略此参数使用直接输出。高频在阻尼作用下更早衰减。
- `|` 新开一个 4/4 小节，每行为同一声部的八个八分音符。已声明的声部可省略整行。`.` 休止，`+` 同时发音，`!` 重奏、`?` 轻触。支持 C2–C7，自然音、#、b、最多六音和弦。每次拨弦独立自然衰减。
- 首部必填 title，tempo 默认 108（35–240 四分音符每分钟），seed 默认 7。以 `//` 注释，`@ 名称` 开章，最多 256 个小节。错误显示行号，CLI 退出码为 2。
- 反馈环采用一阶全通分数延时，按基频精确补偿阻尼滤波的相位延迟。输出经 18 Hz 阻直。初始位移由非对称三角形和拨点差分噪声构成。每音依据种子、格号、音名、声部独立激励。左右峰值超出上限时应用统一增益，保留声部电平比例。
- 输出固定 22,050 Hz、16-bit 双声道 PCM。目标是听清小编制的呼应、拨点与动势；这里模拟的是合成弦，未建模琴体、共鸣板和真实演奏者。

## 参照与差距

| 实际查阅材料 | 在此作品中的对应与仍有的差距 |
|---|---|
| J. O. Smith 对 Karplus–Strong 初态的分析，阅读噪声延时线与低通激励段。[章节](https://www.dsprelated.com/freebooks/pasp/Karplus_Strong_Algorithm.html) | 在噪声上叠加带拨点的三角初态，使短句的基音清楚。书中更广的波导边界与传播建模超出此声部。 |
| Csound wgpluck2 手册，阅读拨点、拾音点和反射系数以及乐谱例子。[手册](https://csound.com/docs/manual/wgpluck2.html) | 参照其音色可编程工作流，按声部保存拨点与衰减；V3 可独立调节拾音位置，听拨点与拾音节点的区别；这里每音的拾音位置固定。 |
| STK Plucked.cpp，实际查阅 setFrequency 与 pluck 的延迟补偿和噪声滤波。[源码](https://github.com/thestk/stk/blob/master/src/Plucked.cpp) | 本实现按音高换算回路损耗，按目标基频进行相位补偿。STK 支持在已有弦振动上再次激励。 |

这些参照是文献及源码查阅，未安装或宣称试听这些程序。乐谱、Python 实现及展示录音均为本项目原创，未引入外部采样。源码、乐谱和音频采用 [MIT 许可](LICENSE)。测试使用 unittest、NumPy FFT、Python wave、FFprobe 与 FFplay。编曲价值来自声音探索，未做用户访谈或市场验证。负责人 /root/p10；研发记录见 [STAGES](STAGES.md)。

独立评审用一个零阻尼 C7 发现高音尾部的直流偏置。修正后该窗口中 40 Hz 以下功率占比从 99.998% 降到 0.0093%。在最终总带上可另运行 `python3 evidence/check_playback.py`，把播放器送给虚拟音频设备的 PCM 与总带逐帧比对。此环境无法验证扬声器听感。[独立复验](reviews/p12.md)
