# 可复查的阶段记录

## V0 · 互补假设的小试验

目标是查明不同形态能否给同一前后半组提供多于直接逆行的配法。先编写并运行可独立执行的 `python3 -B evidence/v0/probe.py`，再开发 V1。原创音列得到 4 个候选，随机对照行仅得 R7。实际结果与两条输入保存在 [原始 JSONL](evidence/v0/results.jsonl)，脚本和输出的 SHA-256 见 [冻结清单](evidence/v0/SHA256SUMS)。本阶段只核对音级，声音、节奏及乐稿回读留到 V1。

## V1 · 可听、可回读的两段练习

增加独立的形态选择、另存锁定、按六音组配时、跨段接续音域、MIDI/WAV 写出及证书。完成两段原创乐稿和一份调整配法及节奏的回声稿。第一次原稿渲染命令为 `python3 -B duet.py render examples/bridge.json examples/performance`，得到 48 个音，时长 6.964281 秒。

运行 `python3 -B verify.py`，13 行 × 48 个上声部形态 × 48 个下声部形态独立枚举成功。真实 MIDI 重解析并核对四个聚合，另存改稿与重新打开导出的四个文件均经过比较。[原始验证](evidence/v1/verification.txt)

运行 `SDL_AUDIODRIVER=dummy ffplay -hide_banner -nostats -nodisp -autoexit examples/performance/duet.wav` 完整走过播放器，另用 ffprobe 回读格式。运行 `python3 -B evidence/v1/acoustic.py`，从渲染 PCM 测量 48 个基频；最大绝对误差 0.003 音分，峰值 −12.31 dBFS。[播放日志](evidence/v1/playback.txt) · [逐音测量](evidence/v1/fundamentals.txt)

V1 的可审材料摘要在 [SHA-256 清单](evidence/v1/SHA256SUMS)。实际扬声器、耳机、硬件 MIDI 和课堂节时尚未测试。外部独立审查与基于其发现的修订待进行。
