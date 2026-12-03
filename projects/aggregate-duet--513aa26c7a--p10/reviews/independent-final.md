# 十二音双签 · 独立终审

20261202-513aa26c7a / P10，评审者 creativeqa，冻结提交 `01e33427b9c1a3a925f22a83cfb4b7cdd197c657` 的 git archive 副本。**终审通过**，范围为编稿、配对、MIDI/PCM 导出、分段 A/B 对读及无法可靠辨音的诊断。环境为 Linux、CPython 3.12.14、FFmpeg 7.1.5。

- **V2 关闭首音静音。** 原样重跑 `python -B reviews/probe-v1.py`。MIDI 音高 0、6 且相邻起点只隔 3 tick 的相同配置，前 50 帧双声道峰值由 0 变为 9491，整段峰值 9496。普通改稿仍为 222857 帧、峰值 7942，四个六音分界及重复音级错误诊断保持。另运行 `python -B evidence/v2/extreme.py`，短音提示能定位到段、声部、音高和时长，例如 1.03125 ms、0.008431 个周期。此类片段只可确认起音。
- **V3 对比双稿。** `python -B reviews/probe-final.py` 取第二段，在 B 稿把 BPM 从 112 改到 151，同时改半句长度和低声部节奏。独立整曲导出 A、B，再按 MIDI 的 tick/帧换算提取各自第二段。compare 产生的合奏 A、B 两段与原曲样值逐字节相等，起点/长度分别为 (0,120000)、(136000,89007) 帧。低声部独奏和合奏内容不同且等长，两文件中间精确静音 16000 帧。全部 48 个 TSV 帧位置自行复算吻合。将 B 原列反转后退出 2，无残留比较目录。另跑 `python -B evidence/v3/test_ab.py` 跨声部和速度回归。
- **试听验证范围。** 实际渲染并用 ffplay 的 SDL dummy 后端播放普通稿，另由 FFmpeg 完整解码新 A/B 两份 WAV，并直接抽查 PCM。当前会话音频接口不支持主观聆听，未评价音色偏好、真实设备或课堂成效。

相邻文件 independent-final-legacy.txt、independent-final-v3.txt 为独立结果，probe-final.py 可从项目目录复跑。
