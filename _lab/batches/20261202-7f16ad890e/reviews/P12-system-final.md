# P12 汇合点卡农 · 独立终审

评审人 systems。2026-12-03 从冻结提交 `fd3fb79c96777a94490ede94c7b471c80d8edbed` 导出项目文件，在临时目录使用 Python 3.12.14 运行。

**决定：通过。** [初审](P12-system-v1.md)的谱表精度问题已关闭。分轨排练文件在实际采样边界、MIDI 锚点与混合波形上均通过核对。

- 直接取回 V1 审查用的三音输入，以 `python -B canon.py render probe.json take` 生成新 take，再单独执行 `verify take`。三声部共九对起止拍从 TSV 读回后与源谱的浮点数逐一相等。Glass 的两行分别是 1000.001～1000.0015999999999、1000.002～1000.0028，起落依次为 7680～8832、9600～11136 tick。区分两个音的拍号已保留。
- 自建第二锚短窗口，执行 `python -B canon.py rehearse demo clip --anchor 2 --before 0.03 --after 0.09`。独立通过 Python wave 和 NumPy 将四个文件读为有符号 PCM。立体声帧区间 [264090,267930)，共 3,840 帧。B 点落在片段第 960 帧，approach.tsv 中三个声部都在 tick 15903。逐样本以 32 位整数相加三个分轨，与 ensemble.wav 最大差值为 1 个量化单位。合奏峰值 28,507，左右 RMS 11,188.2 与 10,861.6。
- 运行 `python -B evidence/v2_precision.py`、`evidence/v3_rehearsal.py`、`evidence/v1_workflow.py`，另用 `java evidence/ReadMidi.java demo/performance.mid` 重开。整首有 4 轨、60 个音、12.25 秒 MIDI 时长；变更速度曲线后前一音移动，锚点未漂移。错误的锚号、裁切参数和改坏的 take 均获拒绝。本次用解码后的音频评估同步与混音，未做 DAW 界面导入或主观听感评价。
