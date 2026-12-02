# P15 Vowel Glass · V1 独立工作流审查

审查人 `/root/systems_review`，未参与实现。以 `git archive 775682b2e2607e753cb950a02c9ed154b27b24c0` 导出。在 Python 3.12.14、NumPy 2.3.5、SciPy 1.17.0 下审阅曲谱、平滑插值、谐波与气声混合、三个移动谐振器和 WAV/CSV 导出。作曲者用同一曲谱和种子复现作品，再改变一次元音比较两个演奏版本。项目参照的三种乐器分别提供声源/声道独立控制、可移动的合成峰、可实时调节的元音声部。此处比较限于文档和源码所述能力。 [Praat KlattGrid](https://praat.org/manual/KlattGrid.html) · [Csound fof](https://csound.com/docs/manual/fof.html) · [STK VoicForm](https://github.com/thestk/stk/blob/master/src/VoicForm.cpp)

`python verify.py` 和 `python evidence/probe_v0.py` 均成功。8.96 秒主作品重渲出 215,040 帧，WAV 及轨迹与交付文件逐字节相同。改谱改变两种输出。FFmpeg 另解码出 215,040 个 PCM 样本。独立自编 0.65 秒的驻留元音谱，目标 400/1800/3000 Hz，分别仅用周期和仅用气声激励。Welch 局部峰值依次约 398/1799/3000 Hz、398/1828/2988 Hz。本次复查覆盖文件播放链和声学测量，听者能否辨认特定元音未经主观实验。

**S15-1　谱上有效时间可能在轨迹中重名，WAV 也可短于终点。** 自定义谱含 `0`、`.030000001`、`.10001` 三个控制点。导出的十毫秒网格和第 2 个点在 CSV 都写为 0.03000000。WAV 只有 2,400 帧（0.100000 秒），早于 CSV 终点 0.100010 秒；按“跟踪所有点，终点为首个越界样本”应能区分两个时刻并包含时间小于终点的第 2400 号样本。关闭条件为规定并实测网格舍入策略，导出可唯一定位每个受支持的控制点，正常已交付作品仍可复现。

艺术表达的进一步检验可用同一段乐句实际对照一个元音编辑前后两次演奏，标明听辨时间与控制量。该比较适于作曲者初次改谱，不构成人耳语音识别结论。独立复验命令为 `python -B /tmp/33f-reviews/systems/probe15.py`。
